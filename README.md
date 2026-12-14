# ForestClassification

Классификация лесного покрова по рельефу и почве. Итоговый проект курса
«Инженер-архитектор в сфере искусственного интеллекта».

## Быстрый запуск
Команды выполнять из этого каталога. Проверенное окружение: Python 3.14.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.lock.txt
python -m src.prepare
OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 python -m src.train --sample 30000 --jobs 2
python -m pytest --cov=src --cov=api --cov-report=term-missing
uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Swagger: http://127.0.0.1:8000/docs. Запрос /predict содержит поле `features`
с 54 именованными исходными признаками. Их порядок задаётся в src/data.py.
Модель и метрики: artifacts/model.joblib, artifacts/metrics.json.
Пример запроса:

```bash
curl -X POST http://127.0.0.1:8000/predict -H 'Content-Type: application/json' --data-binary @data/samples/request.json
```

При прерывании после завершённого CV: повторить train с `--resume` и теми же
`--sample` и версией окружения. Кэш проверяет хэш обработанных данных, признаки,
seed и sklearn. Финальная модель сохраняется до расчёта важности признаков.
Перестановочная важность работает без копирования модели между процессами.
Не изменять реализацию engineer при использовании старого кэша.

Подбор на 30 000 train-строк ограничивает стоимость; финальная модель обучается
на полной train. `--sample 0` включает полный поиск, который значительно дороже.

## PostgreSQL и Docker

```bash
cp .env.example .env
# Изменить пароль в .env.
docker compose up -d --build
docker compose exec app python -m src.prepare
docker compose exec app python -m src.db
docker compose exec app python -m src.train --sample 30000 --jobs 2
docker compose restart app
```

Порядок db/train допустим: признаки вычисляются общей функцией.
Для локальной БД: экспортировать DATABASE_URL и выполнить `python -m src.db`.
Пароль для локального запуска должен совпадать с .env.
Исходный gzip должен находиться в data/raw/covertype/covtype.data.gz.
Данные и модель не коммитятся; метрики и документация сохраняются в репозитории.

## Содержание
- src/data.py: схема, проверки, общая инженерия признаков.
- src/prepare.py: EDA, дубликаты, train/test, контрольная сумма.
- src/train.py: CV, tuning, финальная оценка, гипотезы, сериализация.
- src/db.py: транзакционная загрузка трёх PostgreSQL-слоёв.
- api/: HTTP-интерфейс с валидацией.
- tests/: проверки данных и API.
- docs/: паспорт, ограничения, архитектура и план A/B.

## Отчёт и презентация

`docs/report.pdf` формируется из фактических метрик и графиков.
Для повторной сборки: установить `requirements-docs.txt`, выполнить
`python -m src.plots`, затем `python tools/build_report.py`.
Презентация `docs/presentation.pptx` использует исходный шаблон из родительского
каталога. `docs/presentation.pdf` - версия для просмотра, заметки к выступлению
находятся в PPTX и в `docs/defense_notes.md`.

## Интеграционный тест PostgreSQL

```bash
TEST_DATABASE_URL=postgresql://user:password@localhost:5432/forest_test python -m pytest tests/test_db.py -q
```

Использовать отдельную тестовую базу: тест заменяет содержимое таблиц
raw.observations, cleaned.observations и features.observations.
Без TEST_DATABASE_URL этот тест пропускается. Остальные тесты используют
временные каталоги и не перезаписывают рабочую модель.

## Фактический результат

Random Forest: test macro-F1 **0.9414**, balanced accuracy **0.9297**.
Baseline test macro-F1: **0.5373**. Подтверждена практическим CV-критерием
гипотеза о пользе признаков почвы. Две другие гипотезы критерия не достигли.
18 тестов прошли, включая интеграцию PostgreSQL. Покрытие **84.3%**
после модульных, интеграционных и реальных CLI-проверок; все модули src/api
входят в расчёт, включая графический модуль. Детали — `artifacts/coverage.json`.
Локальный predict p95: **23.1 ms**. HTTP smoke p95: **54.5 ms**, 20 запросов,
без имитации параллельной нагрузки.

В docs находятся отчёт на 9 страниц, презентация по предоставленному шаблону,
архитектурная диаграмма, заметки к защите и таблица соответствия экзамену.
В репозитории есть отдельные коммиты по этапам работы.

## Kafka и Feature Store

Реализация: `src/feature_store.py`, `sql/feature_store.sql`, `src/streaming.py`,
`src/enrich.py`. PostgreSQL хранит историю 58 признаков, Redis — online-версии,
Kafka передаёт события через три partitions. Consumer делает manual commit после
записи в оба хранилища; inbox и Lua обеспечивают безопасный повтор.
BeautifulSoup извлекает справочные названия четырёх природных территорий из UCI.

Команды backfill, producer, масштабирования consumers и сквозной проверки:
[инструкция](docs/streaming_and_feature_store.md).
API дополнен `GET /features/{record_id}` и `POST /predict/stored/{record_id}`.
Docker-стенд реально проверен: по 581 012 строк в трёх PostgreSQL-слоях,
1000 объектов в истории и Redis, три Kafka partitions. Два consumers обработали
200 сообщений для 100 уникальных событий; отказ Redis не подтвердил offset.
В основном топике обработано 2100 сообщений с повторами для 1000 объектов;
committed offsets совпали с концом журнала. Результаты:
`artifacts/services_validation.json`, `artifacts/runtime_validation.json`.
Основной `docs/report.docx` сохранён для пользовательских правок; новое содержание
вынесено в отдельное `docs/streaming_addendum.docx`.

## Перед сдачей

GitHub-публикация пока не выполнена. Тему следует согласовать с наставником.
Пользовательский A/B описан как будущий пилот. Основной отчёт и презентацию нужно
согласовать с дополнением о новой инфраструктуре перед финальной сдачей.

Случайное разбиение не исключает пространственную близость участков. Полученные
метрики не доказывают качество в других лесах. Источник данных и ограничения
подробно описаны в docs/project_plan.md. Исходные notices владельцев сохранены.
