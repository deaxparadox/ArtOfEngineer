import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from wsgiref.simple_server import make_server

from freight.api import create_app
from freight.store import seed


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=0)
    config = parser.parse_args()
    with TemporaryDirectory() as directory:
        path = Path(directory) / "orders.db"
        seed(path)
        with make_server("127.0.0.1", config.port, create_app(path)) as server:
            print(f"http://127.0.0.1:{server.server_port}", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
