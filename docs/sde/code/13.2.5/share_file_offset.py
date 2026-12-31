import os
from tempfile import TemporaryFile


with TemporaryFile() as spool:
    spool.write(b"F-1042")
    spool.flush()
    spool.seek(0)
    duplicate = os.dup(spool.fileno())
    try:
        assert os.read(duplicate, 2) == b"F-"
        assert os.read(spool.fileno(), 4) == b"1042"
    finally:
        os.close(duplicate)
    assert os.lseek(spool.fileno(), 0, os.SEEK_CUR) == 6
print("The two descriptors shared one offset; closing the duplicate left the original open.")
