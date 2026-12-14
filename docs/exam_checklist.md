# Соответствие заданию

| Пункт | Реализация / свидетельство |
|---|---|
| 1.1 Требования | docs/project_plan.md: пользователи, метрики, ограничения |
| 1.2 Архитектура | docs/architecture.md, docs/architecture.png |
| 1.3 Гипотезы и A/B | src/train.py, metrics.json, план пилота |
| 2.1 Сбор, EDA, очистка | src/prepare.py, notebooks, artifacts/data_quality.json |
| 2.2 PostgreSQL слои | src/db.py, sql/schema.sql, sql/validation.sql, database_validation.json |
| 3.1 Baseline | LogisticRegression в pipeline со StandardScaler |
| 3.2 Три дополнительных алгоритма | DecisionTree, RandomForest, HistGradientBoosting; GridSearchCV |
| 3.3 Оценка и сохранение | classification_report, confusion matrix, joblib reload check |
| 4.1 Feature Store | PostgreSQL history, SQL backfill, 58 признаков, Redis online store, web scraping UCI |
| 4.2 Kafka/Pulsar | Producer/consumer, 3 partitions, consumer group, manual commit, inbox дедупликация |
| 5.1 REST API | FastAPI, /health, /predict, тесты |
| 5.2 Docker | Dockerfile, Compose с PostgreSQL/Redis/Kafka/API/consumer; результаты в services_validation.json |
| 6.1 Тестирование | Unit и сквозные тесты, PostgreSQL integration, coverage.json |
| 6.2 Документация и Git | README, отдельные локальные коммиты, отчёт и презентация |

## Что ещё необходимо перед сдачей

- Согласовать оригинальную тему с наставником.
- Свести дополнение о Kafka и Feature Store с основным отчётом и презентацией.
- Опубликовать локальный репозиторий в выбранном GitHub-аккаунте.
- Просмотреть отчёт и презентацию, отрепетировать защиту до 7 минут.

Баллы не назначаются автоматически: окончательную оценку выставляет наставник.
Подробности дополнительного блока: streaming_and_feature_store.md.
Связность сервисов и повторная доставка проверяются scripts/verify_services.py;
машиночитаемые результаты — artifacts/services_validation.json.
