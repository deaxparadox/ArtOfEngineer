files = {"/shows/hamlet/cast.txt": "asha", "/shows/hamlet/set.txt": "oak",
         "/shows/hamlet-old.txt": "x"}


def ls(folder):
    return [p for p in files if p.startswith(folder)]


if __name__ == "__main__":
    print(ls("/shows/hamlet"))
