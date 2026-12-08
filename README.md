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
pytest --cov=src --cov=api --cov-report=term-missing
uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Swagger: http://127.0.0.1:8000/docs. Запрос /predict содержит поле `features`
с 54 именованными исходными признаками. Их порядок задаётся в src/data.py.
Модель и метрики: artifacts/model.joblib, artifacts/metrics.json.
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

## Статус сдачи
Реализация не равнозначна проверенному развёртыванию. Фактические результаты
экспериментов и доступность Docker/БД фиксируются отдельно. Финальные PDF-отчёт,
презентация, проверка покрытия >60%, публикация GitHub и дополнительные
Redis/Kafka-компоненты требуют отдельного завершения.

Тему следует согласовать с наставником. Источник данных и ограничения описаны
в docs/project_plan.md. Сохранены исходные notices владельцев данных.
