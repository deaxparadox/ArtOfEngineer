from fs import Directory, FileSystem


def find(fs, ending):
    """Paths of all files whose name ends with `ending`, sorted."""
    found, stack = [], [("", fs.root)]
    while stack:
        path, node = stack.pop()
        if isinstance(node, Directory):
            stack.extend((f"{path}/{n}", c)
                         for n, c in node.children.items())
        elif path.endswith(ending):
            found.append(path)
    return sorted(found)


if __name__ == "__main__":
    fs = FileSystem()
    fs.mkdir("/a/b")
    fs.write("/a/notes.txt", "")
    fs.write("/a/b/cast.txt", "")
    fs.write("/a/b/plan.pdf", "")
    print(find(fs, ".txt"))
