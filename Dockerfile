FROM python:3.12-slim

RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid 10001 --create-home --home-dir /home/app app

WORKDIR /app

COPY README.md pyproject.toml ./
COPY src/ src/

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libpq-dev libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Runtime includes model-inference dependencies, not dev/test tools.
RUN pip install --no-cache-dir -e ".[training]"

COPY alembic/ alembic/
COPY alembic.ini .

RUN mkdir -p /data && chown -R 10001:10001 /app /data

ENV PYTHONPATH=/app/src
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

USER 10001:10001

CMD ["uvicorn", "parsel_diagnostics.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
