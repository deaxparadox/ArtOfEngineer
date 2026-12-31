from fs import FileSystem

fs = FileSystem()
fs.mkdir("/shows/hamlet")
fs.write("/shows/hamlet/cast.txt", "asha")

shows = fs.root.children["shows"]
hamlet = shows.children["hamlet"]
# move /shows/hamlet to /shows/hamlet/inside, with no check
hamlet.children["inside"] = hamlet
del shows.children["hamlet"]
print(fs.ls("/shows"), hamlet.children["inside"] is hamlet)
