FROM python:3.12-slim

WORKDIR /app

COPY README.md pyproject.toml ./
COPY src/ src/

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libpq-dev \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir -e ".[dev]"
COPY alembic/ alembic/
COPY alembic.ini .

ENV PYTHONPATH=/app/src
EXPOSE 8000

CMD ["uvicorn", "parsel_diagnostics.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
