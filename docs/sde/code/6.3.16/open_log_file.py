"""Show why an unlinked log can remain open on Linux."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory


def main() -> None:
    with TemporaryDirectory() as directory:
        path = Path(directory) / "worker.log"
        with path.open("w+b") as old_writer:
            old_writer.write(b"before rotation\n")
            old_writer.flush()
            old_inode = os.fstat(old_writer.fileno()).st_ino

            path.unlink()
            assert not path.exists()
            assert os.fstat(old_writer.fileno()).st_nlink == 0

            path.write_bytes(b"new active log\n")
            assert path.stat().st_ino != old_inode
            old_writer.write(b"after unlink\n")
            old_writer.flush()
            old_writer.seek(0)
            assert old_writer.read() == b"before rotation\nafter unlink\n"
            assert path.read_bytes() == b"new active log\n"

        assert old_writer.closed
        print("Old descriptor and replacement path referred to different files.")


if __name__ == "__main__":
    main()
