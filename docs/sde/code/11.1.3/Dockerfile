ARG PYTHON_IMAGE=python:3.13-slim@sha256:70729b46c69b4f1e97c4822c1af3df53a1476cf5ddc6c087c0c10bc3a5678c2f
FROM ${PYTHON_IMAGE} AS builder
WORKDIR /build
COPY requirements.txt .
RUN python -m pip wheel --no-cache-dir --only-binary=:all: -r requirements.txt -w /wheels

FROM ${PYTHON_IMAGE}
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 ACME_DB=/data/jobs.sqlite
WORKDIR /app
RUN --mount=type=bind,from=builder,source=/wheels,target=/wheels \
    python -m pip install --no-cache-dir --no-index --no-deps /wheels/*.whl
RUN mkdir /data && chown 10001:10001 /data
COPY freight_app.py .
USER 10001:10001
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "1", "freight_app:application"]
