#!/bin/sh
set -eu

if [ "$#" -ne 1 ]; then
    printf '%s\n' 'Usage: sh create_repo.sh NEW_DIRECTORY' >&2
    exit 2
fi
seed_dir=$(cd "$(dirname "$0")/seed" && pwd)
freight_python=${FREIGHT_PYTHON:-$(python -c 'import sys; print(sys.executable)')}
mkdir -- "$1"
cp -R "$seed_dir/." "$1/"
cd -- "$1"

# Restrict the fixture's Git commands to this disposable repository.
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_COMMON_DIR
unset GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
git init -q -b main
git config user.name 'Freight Exercise'
git config user.email 'freight-exercise@example.invalid'
git config commit.gpgsign false
git config core.hooksPath /dev/null

git add .
git commit -qm 'Set up freight order read fixture'
git tag compatible

"$freight_python" - <<'PY'
from pathlib import Path
p = Path("freight/api.py")
text = p.read_text()
before = 'if fields not in ([], [""]):'
assert text.count(before) == 1
p.write_text(text.replace(before, "if fields:"))
PY
git add freight/api.py
git commit -qm 'Simplify include validation'

printf '\nInvoice F-1042 belongs to Acme in the demo data.\n' >> README.md
git add README.md
git commit -qm 'Document the demo invoice'
git tag before-feature
git log --oneline -3
