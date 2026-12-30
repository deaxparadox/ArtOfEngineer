import socket
import ssl
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory


def serve(listener, context):
    with listener.accept()[0] as connection:
        try:
            with context.wrap_socket(connection, server_side=True) as peer:
                peer.sendall(b"ready")
        except ssl.SSLError:
            # The wrong-hostname test causes the client to abort its handshake.
            return


def request(port, name, trust):
    with socket.create_connection(("127.0.0.1", port), timeout=5) as connection:
        with trust.wrap_socket(connection, server_hostname=name) as peer:
            return peer.recv(32)


def main():
    with TemporaryDirectory() as folder:
        cert = Path(folder) / "local.pem"
        key = Path(folder) / "local.key"
        subprocess.run([
            "openssl", "req", "-x509", "-newkey", "rsa:2048", "-noenc", "-days", "1",
            "-subj", "/CN=freight.test", "-addext", "subjectAltName=DNS:freight.test",
            "-keyout", str(key), "-out", str(cert),
        ], check=True, capture_output=True, timeout=15)
        server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        server.load_cert_chain(cert, key)
        trust = ssl.create_default_context(cafile=str(cert))
        with socket.socket() as listener, ThreadPoolExecutor(1) as worker:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            listener.settimeout(5)
            port = listener.getsockname()[1]
            task = worker.submit(serve, listener, server)
            assert request(port, "freight.test", trust) == b"ready"
            task.result(timeout=5)

            task = worker.submit(serve, listener, server)
            try:
                request(port, "other.test", trust)
            except ssl.SSLCertVerificationError as error:
                assert "hostname mismatch" in error.verify_message.lower()
            else:
                raise AssertionError("expected hostname verification to fail")
            task.result(timeout=5)
        print("Trusted certificate and matching DNS name succeeded. Other name was rejected.")


if __name__ == "__main__":
    main()
