"""Run old and new API code against one file initialized by the old version."""
import json
from pathlib import Path
from subprocess import check_output
import sys
from tempfile import TemporaryDirectory


SEED = "from freight.store import seed; import sys; seed(sys.argv[1])"
PROBE = """
import json
import sys
from freight.api import create_app
from test_orders import fixture, request

path, mode, route = sys.argv[1:]
app = create_app(path, result_state_enabled=True) if mode == "enabled" else create_app(path)
with fixture(app) as base:
    print(json.dumps(request(base, route)))
"""


def run(worktree, program, *args):
    return check_output([sys.executable, "-B", "-c", program, *args],
                        cwd=worktree, text=True, timeout=10)


def main(old, new):
    summary = {"order_id": "ord-1", "invoice": "F-1042"}
    with TemporaryDirectory() as folder:
        path = str(Path(folder) / "orders.db")
        run(old, SEED, path)

        def ask(tree, mode, suffix):
            return json.loads(run(tree, PROBE, path, mode, "/orders/ord-1" + suffix))

        assert ask(old, "original", "?include=") == [200, summary]
        assert ask(new, "enabled", "?include=") == [200, summary]
        assert ask(new, "enabled", "?include=result_state") == [
            200, dict(summary, result_state="ready"),
        ]
        unsupported = [400, {"error": "Unsupported include"}]
        assert ask(old, "original", "?include=result_state") == unsupported
        assert ask(new, "default", "?include=result_state") == unsupported
        assert ask(old, "original", "") == [200, summary]
    print("One old SQLite file served both revisions; disabling opt-in restored old behavior.")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: check_mixed_versions.py OLD_WORKTREE NEW_WORKTREE")
    main(*sys.argv[1:])
