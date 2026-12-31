"""Bisect probe. Run with the fixture repository as the working directory."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path.cwd()))
try:
    from freight.api import create_app
    from freight.store import seed
    from test_orders import fixture, request

    with TemporaryDirectory() as folder:
        path = Path(folder) / "orders.db"
        seed(path)
        with fixture(create_app(path)) as base:
            control = request(base, "/orders/ord-1")
            observed = request(base, "/orders/ord-1?include=")
except Exception as exc:
    # A broken or untestable revision does not prove this specific regression.
    print(f"Could not evaluate the compatibility probe: {type(exc).__name__}: {exc}",
          file=sys.stderr)
    sys.exit(125)

expected = (200, {"order_id": "ord-1", "invoice": "F-1042"})
print(f"omitted include: {control}; blank include: {observed}")
if control != expected:
    sys.exit(125)
if observed == expected:
    sys.exit(0)
sys.exit(1 if observed == (400, {"error": "Unsupported include"}) else 125)
