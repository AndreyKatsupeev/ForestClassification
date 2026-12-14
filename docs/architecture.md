# Архитектура

```mermaid
flowchart LR
    U[UCI gzip + описание] --> R[PostgreSQL raw]
    U --> Q[Валидация + EDA + дедупликация]
    Q --> C[PostgreSQL cleaned]
    C --> F[Инженерия признаков / features]
    F --> CV[Train CV: 4 алгоритма]
    WEB[HTML UCI / BeautifulSoup] --> E[PostgreSQL enrichment]
    E --> BF[SQL backfill]
    F --> BF
    BF --> H[PostgreSQL feature_store.history]
    H --> P[Kafka producer]
    P --> K[Kafka / 3 partitions]
    K --> CO[Consumer group / manual commit]
    CO --> H
    CO --> RE[Redis / TTL / Lua]
    H --> RE
    RE --> API
    CV --> M[Выбор по CV + финальное обучение]
    M --> T[Один test + анализ ошибок]
    M --> A[Версионированный joblib]
    A --> API[FastAPI]
    API --> O[Прогноз + вероятности]
    API --> MON[План: задержки / ошибки / drift]
```

Файловый pipeline работает без БД для локальных экспериментов. src.db загружает
те же исходные данные и результаты преобразований в три PostgreSQL-схемы одной
транзакцией. Отказ любой загрузки откатывает транзакцию. PostgreSQL-часть необходимо
проверить отдельно: файловый запуск не заменяет выполнение требований БД.
История feature_store отделена от обучающих таблиц и не содержит target/split.
Kafka consumer подтверждает offset после commit PostgreSQL и обновления Redis;
при повторе inbox устраняет дубли. Это at-least-once, а не общая exactly-once транзакция.
Детали времени доступности, scraping и восстановления — в streaming_and_feature_store.md.
Статическая architecture.png в первоначальном отчёте отражает базовый ML-конвейер;
актуальная расширенная схема приведена выше.
