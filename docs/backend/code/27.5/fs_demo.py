from fs import FileSystem, FSError

fs = FileSystem()
fs.mkdir("/shows/hamlet")
fs.write("/shows/hamlet/cast.txt", "asha")
fs.write("/shows/hamlet/set.txt", "oak")
fs.write("/shows/hamlet-old.txt", "x")
print(fs.ls("/shows"), fs.size("/shows"))
for action, args in [(fs.rm, ["/shows/hamlet"]),
                     (fs.mv, ["/shows", "/shows/hamlet/back"]),
                     (fs.read, ["/shows/macbeth"])]:
    try:
        action(*args)
    except FSError as error:
        print(error)
fs.mv("/shows/hamlet", "/archive")
print(fs.ls("/"), fs.ls("/archive"))
