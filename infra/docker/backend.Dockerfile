FROM python:3.12-slim AS builder

WORKDIR /app
COPY backend/ .
RUN pip install --no-cache-dir -e "."

FROM python:3.12-slim

RUN groupadd -r himaya && useradd -r -g himaya -d /app -s /usr/sbin/nologin himaya

WORKDIR /app
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin
COPY backend/ .

USER himaya

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
