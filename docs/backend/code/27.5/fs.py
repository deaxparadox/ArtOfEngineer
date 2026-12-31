class FSError(Exception):
    pass


class File:
    def __init__(self, data=""):
        self.data = data

    def size(self):
        return len(self.data.encode())


class Directory:
    def __init__(self):
        self.children = {}               # name -> File or Directory

    def size(self):
        return sum(child.size() for child in self.children.values())


def parts(path):
    if not path.startswith("/"):
        raise FSError(f"{path}: path must start with /")
    names = [n for n in path.split("/") if n]
    if "." in names or ".." in names:
        raise FSError(f"{path}: . and .. are not supported")
    return names


class FileSystem:
    def __init__(self):
        self.root = Directory()

    def _find(self, names):
        node = self.root
        for name in names:
            if not isinstance(node, Directory) or name not in node.children:
                raise FSError("/" + "/".join(names) + ": not found")
            node = node.children[name]
        return node

    def _parent(self, path):
        """The directory holding `path`, and the last name."""
        names = parts(path)
        if not names:
            raise FSError("/ cannot be changed")
        parent = self._find(names[:-1])
        if not isinstance(parent, Directory):
            raise FSError(f"{path}: parent is a file")
        return parent, names[-1]

    def mkdir(self, path):
        """Create the directory and any missing parents."""
        node = self.root
        for name in parts(path):
            node = node.children.setdefault(name, Directory())
            if not isinstance(node, Directory):
                raise FSError(f"{path}: {name} is a file")

    def write(self, path, data):
        parent, name = self._parent(path)
        if isinstance(parent.children.get(name), Directory):
            raise FSError(f"{path}: is a directory")
        parent.children[name] = File(data)

    def read(self, path):
        node = self._find(parts(path))
        if not isinstance(node, File):
            raise FSError(f"{path}: is a directory")
        return node.data

    def ls(self, path="/"):
        node = self._find(parts(path))
        if isinstance(node, File):
            return [parts(path)[-1]]
        return sorted(node.children)

    def size(self, path="/"):
        return self._find(parts(path)).size()

    def rm(self, path):
        parent, name = self._parent(path)
        node = self._find(parts(path))
        if isinstance(node, Directory) and node.children:
            raise FSError(f"{path}: directory not empty")
        del parent.children[name]

    def mv(self, source, target):
        src, dst = parts(source), parts(target)
        old_parent, old_name = self._parent(source)
        node = self._find(src)
        if dst[:len(src)] == src:
            raise FSError(f"cannot move {source} inside itself")
        new_parent, new_name = self._parent(target)
        if new_name in new_parent.children:
            raise FSError(f"{target}: already exists")
        new_parent.children[new_name] = node
        del old_parent.children[old_name]
