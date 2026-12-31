import multiprocessing
import threading

sold = []


def sell():
    sold.append("A1")


if __name__ == "__main__":
    thread = threading.Thread(target=sell)
    thread.start()
    thread.join()
    print("after a thread: ", sold)

    sold.clear()
    process = multiprocessing.Process(target=sell)
    process.start()
    process.join()
    print("after a process:", sold)
