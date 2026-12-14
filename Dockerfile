# syntax=docker/dockerfile:1
FROM python:3.14-slim
WORKDIR /app
COPY requirements.txt requirements.lock.txt ./
# Необязательный локальный wheelhouse позволяет сборку без доступа к PyPI.
RUN --mount=type=bind,source=.,target=/build \
    if [ -d /build/.wheelhouse ]; then \
      pip install --no-cache-dir --no-index --find-links=/build/.wheelhouse -r requirements.lock.txt; \
    else pip install --no-cache-dir -r requirements.lock.txt; fi
COPY src ./src
COPY api ./api
COPY sql ./sql
COPY scripts ./scripts
COPY tests ./tests
COPY data ./data
COPY artifacts ./artifacts
CMD ["uvicorn","api.main:app","--host","0.0.0.0","--port","8000"]
