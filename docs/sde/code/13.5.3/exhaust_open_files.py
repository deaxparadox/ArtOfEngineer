import errno
import os
import resource


def main():
    original_soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    limit = 32 if original_soft == resource.RLIM_INFINITY else min(32, original_soft)
    resource.setrlimit(resource.RLIMIT_NOFILE, (limit, hard))
    held = []
    try:
        while True:
            try:
                held.append(os.open(os.devnull, os.O_RDONLY))
            except OSError as error:
                assert error.errno == errno.EMFILE
                break
        assert held
        released = held.pop()
        os.close(released)
        replacement = os.open(os.devnull, os.O_RDONLY)
        held.append(replacement)
        assert replacement == released
        print(f"Soft limit {limit}: observed EMFILE; closing FD {released} allowed one new open.")
    finally:
        for descriptor in held:
            os.close(descriptor)
        resource.setrlimit(resource.RLIMIT_NOFILE, (original_soft, hard))


if __name__ == "__main__":
    main()
