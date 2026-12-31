#!/bin/sh
set -eu

cd "$(dirname "$0")"
pg_image='postgres@sha256:3b0cda93be7c8dba2ed484d19393d93845dc3dafb88973e248ba8e6d99d784e1'
rabbit_image='rabbitmq@sha256:73dca939cbad888a3111f3db20800f1d30d6c66cae55339423bbfa4e7a425fb7'
pg=''
restore=''
rabbit=''
cleanup() {
    for container in "$rabbit" "$restore" "$pg"; do
        if [ -n "$container" ]; then docker rm -f "$container" >/dev/null || true; fi
    done
}
trap cleanup EXIT
start_database() {
    docker run -d --rm -p 127.0.0.1::5432 -e POSTGRES_USER=freight \
        -e POSTGRES_PASSWORD=freight-demo "$pg_image"
}
pg=$(start_database)
restore=$(start_database)
rabbit=$(docker run -d --rm -p 127.0.0.1::5672 -e RABBITMQ_DEFAULT_USER=freight \
    -e RABBITMQ_DEFAULT_PASS=freight-demo "$rabbit_image")
attempt=0
until docker exec "$pg" pg_isready -q -h 127.0.0.1 -U freight &&
      docker exec "$restore" pg_isready -q -h 127.0.0.1 -U freight &&
      docker exec "$rabbit" rabbitmq-diagnostics -q check_port_connectivity >/dev/null 2>&1
do
    attempt=$((attempt + 1))
    if [ "$attempt" -ge 25 ]; then
        printf '%s\n' 'Disposable services did not become ready' >&2
        exit 1
    fi
    sleep 1
done

pg_address=$(docker port "$pg" 5432)
restore_address=$(docker port "$restore" 5432)
rabbit_address=$(docker port "$rabbit" 5672)
export FREIGHT_TEST_DSN="postgresql://freight:freight-demo@$pg_address/freight"
export FREIGHT_RESTORE_DSN="postgresql://freight:freight-demo@$restore_address/freight"
export FREIGHT_TEST_AMQP="amqp://freight:freight-demo@$rabbit_address/%2F"
export FREIGHT_SOURCE_CONTAINER="$pg" FREIGHT_RESTORE_CONTAINER="$restore"
docker exec "$pg" postgres --version
docker exec "$rabbit" rabbitmq-diagnostics -q server_version
"${FREIGHT_PYTHON:-python3}" -B test_recovery.py "$@"
if [ "$#" -eq 0 ]; then
    "${FREIGHT_PYTHON:-python3}" -B ../14.2.1/test_freight_lab.py
fi
