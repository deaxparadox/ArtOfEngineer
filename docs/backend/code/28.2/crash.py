import multiprocessing
import os


def corrupt_and_die():
    os.abort()                       # a crash in native code


if __name__ == "__main__":
    child = multiprocessing.Process(target=corrupt_and_die)
    child.start()
    child.join()
    print("child exit code", child.exitcode)
    print("parent still here")
