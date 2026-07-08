FROM python:3.12-slim AS builder

WORKDIR /app
COPY pyproject.toml .
COPY src/ src/
RUN pip install --no-cache-dir .

FROM python:3.12-slim AS runtime

RUN useradd --no-create-home --shell /bin/false himaya \
    && mkdir -p /var/lib/himaya \
    && chown himaya:himaya /var/lib/himaya

WORKDIR /app
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin
COPY src/ src/

USER himaya

ENV AGENT_MODE=daemon \
    OFFLINE_CACHE_PATH=/var/lib/himaya/offline-cache.db

HEALTHCHECK --interval=60s --timeout=5s --retries=3 CMD python -c "print('ok')"

ENTRYPOINT ["python", "-m", "src.main"]
