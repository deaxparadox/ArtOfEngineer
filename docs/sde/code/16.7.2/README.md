# Freight feature-delivery lab

Add an opt-in result availability field to a small unfamiliar repository. This lab uses Python 3.13 and its standard library, Git, and IPv4 loopback. The verified run used Python 3.13.11, SQLite 3.45.1, and Git 2.43.0. The fixture uses synthetic credentials and data. It does not contact an external service.

## Inspect the starting revision

Run from `docs/sde` in a shell and keep the variables for the remaining steps. The launcher seeds only the new temporary repository. Resolving the interpreter before changing directories helps when your Python version is selected by the current repository.

```sh
freight_lab=$(cd code/16.7.2 && pwd)
freight_python=$(python -c 'import sys; print(sys.executable)')
freight_workspace=$(mktemp -d)
"$freight_python" -c 'import sqlite3; print(sqlite3.sqlite_version)'
FREIGHT_PYTHON="$freight_python" sh "$freight_lab/create_repo.sh" "$freight_workspace/repo"
cd "$freight_workspace/repo"
"$freight_python" -B -m unittest -v
git log --oneline
```

The three baseline tests pass. Inspect `README.md`, `freight/api.py`, `freight/store.py` and `test_orders.py`. The baseline's documented blank query fails. Compare it with a working summary using the probe below. Here exit 1 means the known mismatch and exit 125 means the check could not classify the outcome.

```sh
"$freight_python" -B "$freight_lab/probe_legacy.py"
git bisect start before-feature compatible
git bisect run "$freight_python" -B "$freight_lab/probe_legacy.py"
git bisect reset
```

The failing observation is HTTP 200 for the omitted include and HTTP 400 for the blank one. In the verified run, bisect isolated the commit titled `Simplify include validation`. Commit IDs are local to each generated history.

## Develop and review the changes

Try the repair and feature yourself using the stem and [design note](DESIGN.md). For a worked solution, start from the clean fixture branch and apply the two reviewed changes in order.

```sh
git switch -c result-state
git apply --check "$freight_lab/01-restore-empty-include.patch"
git apply "$freight_lab/01-restore-empty-include.patch"
"$freight_python" -B -m unittest -v
git add freight/api.py test_orders.py
git commit -m 'Restore the documented blank include'
git tag legacy-fixed

git apply --check "$freight_lab/02-add-result-state.patch"
git apply "$freight_lab/02-add-result-state.patch"
git diff --check
git diff --stat
"$freight_python" -B -m unittest -v
git add README.md freight/api.py freight/store.py serve.py test_orders.py
git commit -m 'Expose opt-in result availability'
git tag feature-ready
git log --oneline before-feature..feature-ready
git diff --check before-feature..feature-ready
```

The fixes produce four passing tests, then eight. The [compatibility and recovery rehearsal](RUNBOOK.md) checks both revisions against one file created by the old application and rehearses returning to the repaired summary.

## Rehearse a merge conflict

After the two checkpoints above, create two branches from `legacy-fixed`. These commands deliberately edit the same README sentence.

```sh
git switch -c copy-ready legacy-fixed
sed -i 's/^The order summary is the default response\.$/The order summary remains the default for existing clients./' README.md
git commit -am 'Describe the summary as the legacy default'

git switch -c copy-ops legacy-fixed
sed -i 's/^The order summary is the default response\.$/Only request optional fields when the rollout enables them./' README.md
git commit -am 'Describe the rollout guard'
git merge copy-ready
```

Git reports a conflict in README.md. Replace the entire marked conflict block with these two sentences, retaining the rest of the file.

> The order summary remains the default for existing clients. Request optional fields only when the rollout enables them.

```sh
git add README.md
git diff --cached --check
GIT_EDITOR=true git merge --continue
"$freight_python" -B -m unittest -v
git switch result-state
```

The merged documentation preserves both decisions, and the four legacy-fixed tests pass. The feature branch is separate from these practice branches.
