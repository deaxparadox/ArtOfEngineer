import os
from pathlib import Path
from tempfile import TemporaryDirectory

with TemporaryDirectory() as directory:
    path = Path(directory) / "acceptance.log"
    with path.open("wb", buffering=8192) as writer:
        message = b"accepted F-1042\n"
        writer.write(message)
        assert path.read_bytes() == b""
        writer.flush()
        assert path.read_bytes() == message
        os.fsync(writer.fileno())
print("The independent read saw the record after flush; fsync completed.")
