#!/bin/sh
set -eu

cd "$(dirname "$0")"
pg=''
rabbit=''
cleanup() {
    if [ -n "$rabbit" ]; then docker rm -f "$rabbit" >/dev/null; fi
    if [ -n "$pg" ]; then docker rm -f "$pg" >/dev/null; fi
}
trap cleanup EXIT

pg=$(docker run -d --rm -p 127.0.0.1::5432 -e POSTGRES_USER=freight \
    -e POSTGRES_PASSWORD=freight-demo postgres:17)
rabbit=$(docker run -d --rm -p 127.0.0.1::5672 -e RABBITMQ_DEFAULT_USER=freight \
    -e RABBITMQ_DEFAULT_PASS=freight-demo rabbitmq:4.4-management)
attempt=0
until docker exec "$pg" pg_isready -q -h 127.0.0.1 -U freight &&
      docker exec "$rabbit" rabbitmq-diagnostics -q check_port_connectivity >/dev/null 2>&1
do
    attempt=$((attempt + 1))
    if [ "$attempt" -ge 20 ]; then
        printf '%s\n' 'Local database or broker did not become ready' >&2
        exit 1
    fi
    sleep 1
done

pg_address=$(docker port "$pg" 5432)
rabbit_address=$(docker port "$rabbit" 5672)
export FREIGHT_TEST_DSN="postgresql://freight:freight-demo@$pg_address/freight"
export FREIGHT_TEST_AMQP="amqp://freight:freight-demo@$rabbit_address/%2F"
docker exec "$pg" postgres --version
docker exec "$rabbit" rabbitmq-diagnostics -q server_version
"${FREIGHT_PYTHON:-python3}" -B test_freight_lab.py "$@"
