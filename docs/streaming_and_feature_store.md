# Feature Store и потоковая обработка

В проект добавлен дополнительный блок экзамена. PostgreSQL хранит историю,
Redis обслуживает быстрые запросы, Kafka передаёт изменения между ними.
Существующие модель и train/test-разбиение сохранены.

## Состав признаков и время

Версия `v1`: все 54 исходных признака плюс `Aspect_sin`, `Aspect_cos`,
`Distance_To_Hydrology`, `Hillshade_range`. Это существенно больше пяти признаков.
В `feature_store.history` исходные и производные признаки разделены на JSONB,
ключ истории — `(record_id, feature_version, available_at)`.
Пять ключевых признаков дополнительно представлены типизированными SQL-столбцами:
`elevation_m`, `slope_deg`, `aspect_deg`, `water_distance_m`, `road_distance_m`.
Они автоматически вычисляются из исходного JSONB и не могут разойтись с ним.
Целевая переменная `Cover_Type` и `split` в online store не попадают.
Преобразования для обучения, онлайн-прогноза и событий выполняет одна `engineer`.

У Covertype нет временных меток полевых наблюдений и координат. `available_at`
обозначает время доступности набора признаков в системе. Исторический запрос
`read_records(..., as_of=...)` выбирает последнюю доступную версию каждого объекта
не позже указанного момента. Это демонстрация механизма point-in-time retrieval,
а не восстановление исторического состояния леса.

`sql/feature_store.sql` содержит SQL-функцию backfill из слоя `features.observations`.
При повторе с тем же временем строки не дублируются. Для новой загрузки данных
нужно новое время доступности; менять содержание уже опубликованной версии нельзя.
Полная выгрузка возможна через `--limit 581012`, демонстрация использует 1000 строк,
чтобы не занимать Redis всем датасетом. TTL online-записей по умолчанию — 86400 секунд.
Отсутствующие/просроченные ключи API возвращает как 404; `materialize` восстанавливает их.

## Внешний источник

`src.enrich` загружает HTML [UCI Covertype](https://archive.ics.uci.edu/dataset/31/covertype),
BeautifulSoup извлекает четыре названия wilderness areas: Rawah, Neota,
Comanche Peak, Cache la Poudre. Сохраняются URL, время загрузки, SHA-256 и снимок HTML.
Справочник PostgreSQL `enrichment.wilderness_areas` присоединяется по исходному
one-hot wilderness area при backfill, затем передаётся в контексте события.
Если структура страницы изменилась, загрузчик завершится ошибкой вместо выдуманного результата.

Это справочное обогащение: названия помогают интерпретации объекта, но не дают
новой независимой экологической информации. Они не используются моделью и не
служат основанием заявлять рост качества. Внешние погодные данные без координат
и дат наблюдений корректно присоединить нельзя.

## Гарантии доставки и восстановления

Producer воспроизводит поток статического Covertype; живых лесных датчиков в проекте нет.
Топик `forest.features.v1` имеет три partitions. Key равен `record_id`, поэтому
изменения одного объекта маршрутизируются в одну partition при неизменном числе partitions.
Producer включает idempotence и `acks=all`, проверяет delivery callbacks и `flush`.
Повторная публикация формирует тот же UUID по объекту, версии и времени.

Consumer group `forest-online-v1` допускает несколько экземпляров. Порядок обработки:

1. Проверить схему, key, UUID и производные признаки.
2. В одной транзакции PostgreSQL записать историю и `feature_store.inbox`.
3. После commit БД обновить Redis последним состоянием объекта из PostgreSQL.
4. Синхронно подтвердить Kafka offset.

Повторный UUID с другим содержимым — ошибка. Недоступность Redis после commit БД
оставляет offset неподтверждённым. При рестарте PostgreSQL дедуплицирует событие,
Redis восстанавливается, затем подтверждается offset. Атомарный Lua-скрипт не
разрешает старой версии заменить новую; равное время с разным содержимым — ошибка.
Повтор после истечения TTL также берёт последнюю версию из PostgreSQL.

Это доставка **at-least-once с идемпотентной обработкой**. Общей exactly-once
транзакции между Kafka, PostgreSQL и Redis здесь нет. Некорректное сообщение
останавливает consumer без commit: следует исправить источник, а не терять сообщение.
Для промышленной эксплуатации нужны DLQ с контролируемой политикой, наблюдаемость,
ACL/TLS и резервирование. Один broker и replication factor 1 выбраны для учебного стенда.

## Запуск

Команды из корня проекта; исходный архив и готовая модель должны быть на месте.
Если модель отсутствует, сначала выполните обучение по README.

```bash
cp .env.example .env
# Задать собственный пароль PostgreSQL в .env.
docker compose up -d --build
docker compose run --rm pipeline -m src.prepare
docker compose run --rm pipeline -m src.db
docker compose run --rm pipeline -m src.enrich
docker compose run --rm pipeline -m src.feature_store backfill --limit 1000
docker compose run --rm pipeline -m src.streaming produce --limit 1000
curl http://localhost:8000/features/0
curl -X POST http://localhost:8000/predict/stored/0
```

После producer дождаться обработки consumer; до этого возможен 404.
Для загрузки без Kafka: `docker compose run --rm pipeline -m src.feature_store materialize --limit 1000`.
Масштабирование: `docker compose up -d --scale consumer=2` (максимум три активных
consumer на этот топик). Логи: `docker compose logs -f consumer`.
Три отдельных служебных тома сохраняют PostgreSQL, Redis AOF и журнал Kafka.
`docker compose down` останавливает стенд, сохраняя тома.

Локальные утилиты читают `DATABASE_URL`, `REDIS_URL`, `KAFKA_BOOTSTRAP_SERVERS` из
окружения; `.env` автоматически читает Compose, Python сам файл не загружает.
Для паролей в URI применять безопасные URI-символы либо URL-encoding.

## Проверки

```bash
python -m pytest --cov=src --cov=api --cov-report=term
# Только на отдельном стенде с выполненными enrichment и backfill:
DATABASE_URL=postgresql://forest:password@localhost:5432/forest \
REDIS_URL=redis://localhost:6379/0 KAFKA_BOOTSTRAP_SERVERS=127.0.0.1:19092 \
API_URL=http://localhost:8000 python -m scripts.verify_services
```

Скрипт создаёт временный трёхсекционный топик, публикует 100 событий дважды,
проверяет два consumer одной группы, повтор без дублирования, неподтверждение offset
при отказе Redis, защиту кэша от старых данных и совпадение двух способов прогноза.
Тестовый топик удаляется; результат сохраняется в `artifacts/services_validation.json`.
Не запускать скрипт против чужой базы: он записывает feature history/inbox и Redis-ключи проекта.

Основы реализации: [Kafka Docker](https://kafka.apache.org/41/getting-started/docker/),
[Confluent Python client](https://docs.confluent.io/kafka-clients/python/current/overview.html),
[Redis Python](https://redis.io/docs/latest/develop/clients/redis-py/).

При ограниченном доступе контейнеров к PyPI можно заранее выполнить
`pip download -r requirements.lock.txt -d .wheelhouse` на Linux x86_64 с Python 3.14.
Dockerfile автоматически использует локальные wheels; они не попадают в финальный
образ и не коммитятся. Без этого каталога применяется обычная установка из PyPI.


## Фактический результат 14.12.2026

Все 18 тестов прошли, включая полный PostgreSQL integration. Совокупное покрытие
src/api после тестов и CLI-проверок — 84,3%. Реальный стенд Docker подтвердил
581 012 строк в каждом из трёх исходных слоёв, 1000 объектов Feature Store/Redis,
пять типизированных SQL-признаков и три partitions Kafka. Временный топик подтвердил
обработку 200 сообщений двумя consumers без повторных записей для 100 событий.
Основной топик обработал 2100 сообщений с повторами для 1000 объектов; committed
смещения равны конечным смещениям всех partitions. Producer также запускался
непосредственно в контейнере. HTTP-прогноз из Redis совпал с прямым прогнозом.

Проверка выполнялась в изолированном временном Docker daemon на отдельных портах
55432/56379/59092/58000. Тестовые контейнеры после проверки остановлены;
исходные данные, модель и результаты проверки сохранены в проекте.
Для обычного запуска использовать стандартный Docker daemon и команды выше.
