#!/bin/sh
set -eu

cd "$(dirname "$0")"
lab_id=$(python3 -c 'from uuid import uuid4; print(uuid4().hex[:12])')
project="freight-demo-$lab_id"
compose() { docker compose -p "$project" -f compose.yaml "$@"; }
trap 'compose down --volumes' EXIT

compose up -d --build --wait --wait-timeout 30
edge=$(compose port edge 8080)
submit() {
    curl -fsS --max-time 8 -X POST -H 'Idempotency-Key: arrival-17' "http://$edge/jobs/$1"
}
first=$(submit F-1042)
conflict=$(curl -sS -o /dev/null -w '%{http_code}' --max-time 8 -X POST \
    -H 'Idempotency-Key: arrival-17' "http://$edge/jobs/F-2048")
test "$conflict" = 409
test "$(compose exec -T api id -u)" = 10001
compose exec -T api test ! -e /wheels

compose stop api
sleep 3
unavailable=$(curl -sS -o /dev/null -w '%{http_code}' --max-time 8 "http://$edge/ready")
case "$unavailable" in
    502|504) ;;
    *) printf 'Expected an upstream failure, got %s\n' "$unavailable" >&2; exit 1 ;;
esac

compose up -d --force-recreate --wait --wait-timeout 30 api
sleep 3
second=$(submit F-1042)
test "$first" = "$second"
printf 'Conflict 409, upstream %s, runtime UID 10001, same job ID after replacement.\n' "$unavailable"
