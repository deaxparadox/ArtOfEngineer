<a id="topic-6-3-16"></a>
# 6.3.16 Disk and log growth

Guide's import worker stops writing progress records when its filesystem fills. An operator removed a large debug log a few minutes earlier, but available space did not rise. The worker is still alive. This is a hypothetical Linux incident. Which observation would distinguish an open deleted log from a different volume filling up?

## 6.3.16.1 Identify the filesystem and the current writer

Compare free blocks and free file entries on the particular mount where writes fail. A filesystem can run out of space for new files even when data blocks remain if it runs out of **inodes**, records describing filesystem objects. When filesystem usage is high but the visible directory tree accounts for fewer bytes, check open unlinked files held by running processes. In this case, the worker has an open descriptor to the deleted log. A **file descriptor** is a process's handle for an open file. A directory name can disappear and the descriptor can still refer to the original file.

## 6.3.16.2 Restore space while keeping the work recoverable

Turn off the excessive debug logging and confirm the rate of new writes falls. Reopen the logs using the process's supported mechanism or drain and restart the responsible worker if reopening is unavailable. Verify that the old descriptor closes, free space actually increases, the replacement path receives new log records, and the import resumes from durable progress. Preserve required audit material and avoid bulk deletion of unknown files. Add size-bounded rotation and retention, monitor growth by filesystem, and test that the process opens the new log after rotation. A copy-and-truncate rotation option can lose some writes between the copy and the truncation.

## 6.3.16.3 Reproduce the descriptor lifetime

Run `python code/6.3.16/open_log_file.py` from `docs/sde` on Linux with Python 3.13. The script writes an initial line through `old_writer`, a file opened for reading and writing bytes. `os.fstat` inspects the underlying file through that still-open descriptor. After `path.unlink()` removes its name, `st_nlink`, the number of directory links to the file, is zero but the descriptor still works. Writing to `path` creates a new file with a different inode. `flush()` sends Python's buffered bytes to the file, and `seek(0)` moves the descriptor back to the start for the final read. The two reads therefore return different log content. The context manager closes the old handle when its block ends. The fixture uses a private temporary directory and checks file identity and writes. It does not measure free-block accounting on a production volume. [open_log_file.py](code/6.3.16/open_log_file.py)

```python file=open_log_file.py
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
```

## 6.3.16.4 Try it with plenty of free blocks

Disk allocation reports free bytes, but imports cannot create a temporary file and the mount reports zero free inodes. Would log compression in place solve this?

**Worked answer.** Reducing the size of a file can free blocks while leaving its inode allocated. Identify the owners of excessive file counts and reclaim eligible files or move creation to a mount with sufficient metadata capacity. Verify that the import can create its temporary files again.

## Sources

- Linux man-pages. An open unlinked file persists until the last descriptor closes. [unlink(2)](https://man7.org/linux/man-pages/man2/unlink.2.html)
- logrotate manual. File handling during rotation and the copy-truncate race. [logrotate(8)](https://man7.org/linux/man-pages/man8/logrotate.8.html)

Verified on: 2026-12-28
