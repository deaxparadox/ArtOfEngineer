#!/bin/sh
set -eu

cd "$(dirname "$0")"
container=$(docker run -d --rm -e POSTGRES_PASSWORD=freight-plan postgres:17)
trap 'docker rm -f "$container" >/dev/null' EXIT
attempt=0
until docker exec "$container" pg_isready -h 127.0.0.1 -q
do
    attempt=$((attempt + 1))
    if [ "$attempt" -ge 20 ]; then
        printf '%s\n' 'Disposable PostgreSQL did not become ready' >&2
        exit 1
    fi
    sleep 1
done
docker exec "$container" postgres --version
docker exec -i "$container" psql -U postgres < inspect_invoice_plan.sql
