FROM python:3.14-slim

WORKDIR /app

COPY app/ ./app/

RUN useradd --create-home --uid 10001 appuser

USER appuser

CMD ["python", "-m", "app.main"]
