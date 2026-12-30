# Local freight intake lab

The loopback proxy forwards requests to Gunicorn in another container. The API stores request keys and job IDs in SQLite on a Compose volume. Submit one synthetic document twice to observe the original job ID. The fixture has no upload or job processing worker and uses a single shared request-key scope.

## Run the whole drill

Run the drill from the study directory.

```sh
sh code/11.1.3/verify_lab.sh
```

The script needs Docker Engine with BuildKit, the Compose plugin, Python 3 and curl. It creates a uniquely named project and removes its own containers, network and temporary volume at exit. The verified run used Docker 28.4.0 and Compose 2.39.4. Images are pinned by digest for the API base and edge. The build downloads the pinned Python wheels.

## Inspect a running project

Run these commands from this directory. Pick an unused project name so its storage is independent.

```sh
docker compose -p freight-study up -d --build --wait
edge=$(docker compose -p freight-study port edge 8080)
curl -f -X POST -H 'Idempotency-Key: arrival-17' "http://$edge/jobs/F-1042"
docker compose -p freight-study logs api
docker compose -p freight-study down
```

Only the proxy is bound to host loopback. The API and its metrics endpoint are accessible on the project's internal network. The final command preserves the named volume. Remove the disposable volume with `docker compose -p freight-study down --volumes` when you have finished inspecting it.

## Diagnose the two tested failures

- A `409` from the API means the request key was already committed for another document. Inspect the two submissions and keep the original record.
- A `502` or `504` from the edge after stopping the API indicates an upstream failure or timeout in this drill. Check `docker compose ps`, the API readiness request and the API and edge logs. Recreate the API and retry the original submission key to confirm the ledger survived.
