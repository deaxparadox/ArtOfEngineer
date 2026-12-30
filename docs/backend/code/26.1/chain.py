import traceback

from checkout import pay
from errors import PaymentUnknown

if __name__ == "__main__":
    try:
        pay("slow-network", 500)
    except PaymentUnknown as error:
        cause = error.__cause__
        print(f"caught: {type(error).__name__}: {error}")
        print(f"cause:  {type(cause).__name__}: {cause}")
        names = [f.name for f in
                 traceback.extract_tb(cause.__traceback__)]
        print("raised through:", " -> ".join(names))
