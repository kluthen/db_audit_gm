"""What a published copy must hold (v1.4.1 master spec 13): `main`'s tree,
built from this checkout as publish-main builds it, and no brick's test or
tool in it calling a file it lacks.

What counts as a call, comments and docstrings aside: in a shell script, a
path under a variable set from the script's own folder (`$HERE/...`,
`$REPO/...`), a path written from the repository's root (`tools/...`) and a
`tools.` import or `-m` module; in a Python tool, a `tools` import, a path
joined to the repository's root and a string that is such a path. A name
made at run time is followed as far as its fixed folder."""

import ast
import importlib.util
import os
import posixpath
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from tools.tests import REPO_ROOT

_spec = importlib.util.spec_from_file_location("publish", REPO_ROOT / "game-mode" / "publish.py")
publish = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(publish)

TOP = r"(?:tools|bricks|game-mode|specs|issues|faults|scenarios)"
AT_ROOT = "@ROOT"
ASSIGN = re.compile(r"^\s*(\w+)=")
ASSIGN_CD = re.compile(r'^\s*(\w+)=\$\(cd "((?:\$\(dirname "\$0"\)|[^"])+)" && pwd\)')
ASSIGN_PATH = re.compile(r'^\s*(\w+)="?(\$\{?\w+\}?(?:/[\w.-]+)*)"?\s*$')
VARIABLE = re.compile(r"\$\{(\w+)\}|\$(\w+)")
ROOTED = re.compile(AT_ROOT + r"((?:/[\w.-]+)+)(/?[$*])?")
BARE = re.compile(r"(?<![\w/.$}@-])(" + TOP + r"/[\w./-]*)([$*])?")
FROM_IMPORT = re.compile(r"\bfrom (tools(?:\.\w+)*) import (\w+(?:, *\w+)*)")
MODULE = re.compile(r"(?:\bimport |-m )(tools(?:\.\w+)+)")
PATH_STRING = re.compile(TOP + r"/[\w./-]+")
# Read where present, by code that says what it does without: (file, path)
OPTIONAL = {
    ("tools/gm/panelpage.py", "game-mode/spoiler-words"),   # [] in a game clone
}


def build_published_tree(work):
    """main's tree from this checkout as it stands, under work/tree."""
    index = work / "checkout.index"
    env = {"GIT_INDEX_FILE": str(index)}
    publish.git(REPO_ROOT, "read-tree", "HEAD", env=env)
    publish.git(REPO_ROOT, "add", "-A", env=env)
    rev = publish.git_text(REPO_ROOT, "write-tree", env=env)
    dev_only = publish.DevOnly(publish.list_lines(
        (REPO_ROOT / publish.PATHS_FILE).read_text()))
    findings = []
    publish.build_tree(REPO_ROOT, rev, dev_only, work / "main.index", findings)
    if findings:
        raise AssertionError("\n".join(map(str, findings)))
    publish.checkout_tree(REPO_ROOT, work / "main.index", work / "tree")
    return work / "tree"


def module_path(root, module):
    base = root.joinpath(*module.split("."))
    return base if base.is_dir() else base.with_suffix(".py")


def imported(root, module, names=()):
    """The modules among `module` and `module.name` that `root` lacks; a name
    that is no module in this checkout is an attribute, not a file."""
    wanted = [module] + [f"{module}.{n}" for n in names
                         if module_path(REPO_ROOT, f"{module}.{n}").exists()]
    return [m.replace(".", "/") for m in wanted if not module_path(root, m).exists()]


def missing_path(root, path, dynamic=False):
    """`path` when `root` lacks it; a name cut short at `$` or `*` asks only
    for its folder."""
    if dynamic and not path.endswith("/"):
        path = posixpath.dirname(path) or "."
    path = posixpath.normpath(path)
    if path.startswith("..") or (root / path).exists():
        return []
    return [path]


def shell_calls(root, rel, text):
    here = posixpath.dirname(rel)
    known = {"REPO": AT_ROOT, "KIT_REPO": AT_ROOT}

    def normal(m):
        path = posixpath.normpath(m.group(1).lstrip("/"))
        return AT_ROOT if path == "." else f"{AT_ROOT}/{path}"

    def expand(value):
        value = value.replace('$(dirname "$0")', f"{AT_ROOT}/{here}")
        value = VARIABLE.sub(lambda m: known.get(m.group(1) or m.group(2), m.group(0)), value)
        return re.sub(AT_ROOT + r"((?:/[\w.-]+)+)", normal, value)

    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("#"):
            continue
        line = re.sub(r"\s#\s[^\"']*$", "", line)
        assigned = ASSIGN.match(line)
        if assigned:
            # a variable set to anything else (a path in a container) is dropped
            found = ASSIGN_CD.match(line) or ASSIGN_PATH.match(line)
            value = expand(found.group(2)) if found else ""
            if value.startswith(AT_ROOT):
                known[assigned.group(1)] = value
            else:
                known.pop(assigned.group(1), None)
        missing = []
        for m in ROOTED.finditer(expand(line)):
            missing += missing_path(root, m.group(1)[1:], bool(m.group(2)))
        for m in BARE.finditer(line):
            missing += missing_path(root, m.group(1).rstrip("."), bool(m.group(2)))
        for m in FROM_IMPORT.finditer(line):
            missing += imported(root, m.group(1), re.split(r", *", m.group(2)))
        for m in MODULE.finditer(line):
            missing += imported(root, m.group(1))
        for path in missing:
            yield number, path


def joined(node):
    """The constant tail of `<root> / "a" / "b"`, or None when `node` is not
    a path joined to the repository's root."""
    parts = []
    while isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        right = node.right
        if not (isinstance(right, ast.Constant) and isinstance(right.value, str)):
            parts = []
        else:
            parts.insert(0, right.value)
        node = node.left
    name = node.attr if isinstance(node, ast.Attribute) else getattr(node, "id", "")
    return "/".join(parts) if parts and ("REPO" in name or name == "catalog_root") else None


def python_calls(root, rel, text):
    package = rel.split("/")[:-1]
    inner = set()
    for node in ast.walk(ast.parse(text, rel)):
        missing = []
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] == "tools":
                    missing += imported(root, alias.name)
        elif isinstance(node, ast.ImportFrom):
            base = package[:len(package) - node.level + 1] if node.level else []
            module = ".".join(base + ([node.module] if node.module else []))
            if module.split(".")[0] == "tools":
                missing += imported(root, module, [a.name for a in node.names])
        elif isinstance(node, ast.BinOp) and id(node) not in inner:
            path = joined(node)
            if path is not None:
                # ast.walk is breadth first: the outermost join comes first
                inner.update(id(n) for n in ast.walk(node))
                if re.match(TOP + r"(/|$)", path):
                    missing += missing_path(root, path)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) \
                and PATH_STRING.fullmatch(node.value):
            missing += missing_path(root, node.value)
        for path in missing:
            yield node.lineno, path


def missing_calls(root):
    """`<file>:<line>: calls <path>` for each call of a brick's test or a tool
    of the tree at `root` to a file the tree lacks."""
    scripts = sorted(set(root.glob("bricks/*/tests/**/*")) | set(root.glob("tools/**/*")))
    found = []
    for path in scripts:
        if not path.is_file() or "__pycache__" in path.parts:
            continue
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8", errors="replace")
        shebang = text.split("\n", 1)[0] if text.startswith("#!") else ""
        if path.suffix == ".py" or "python" in shebang:
            calls = python_calls(root, rel, text)
        elif path.suffix == ".sh" or shebang.endswith("sh"):
            calls = shell_calls(root, rel, text)
        else:
            continue
        found += [f"{rel}:{number}: calls {target}" for number, target in calls
                  if (rel, target) not in OPTIONAL]
    return found


class PublishedTreeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory(prefix="published-tree-")
        cls.addClassCleanup(tmp.cleanup)
        cls.work = Path(tmp.name)
        cls.tree = build_published_tree(cls.work)

    def test_the_tree_holds_the_bricks_tests_and_their_kit_alone(self):
        for rel in ("tools/brick-test/lib.sh", "tools/brick-test/check-base.sh",
                    "bricks/postgres/tests/run-stack-test.sh"):
            self.assertTrue((self.tree / rel).is_file(), rel)
        self.assertFalse((self.tree / "tools" / "tests").exists())

    def test_no_brick_test_or_tool_calls_a_missing_file(self):
        self.assertEqual(missing_calls(self.tree), [])

    def test_a_planted_missing_call_fails(self):
        planted = self.work / "planted"
        shutil.copytree(self.tree, planted, symlinks=True)
        script = "bricks/api/tests/run-stack-test.sh"
        with open(planted / script, "a") as f:
            f.write('sh "$HERE/../../../tools/tests/check-base.sh" "$HERE/.." image\n'
                    '. "$BRICK/../../tools/brick-test/gone.sh"\n'
                    'sh tools/go-sbom\n'
                    '(cd "$REPO" && python3 -m tools.fake_aging.run)\n'
                    '# a comment naming tools/tests/smoke.sh is no call\n')
        (planted / "tools" / "planted.py").write_text(
            '"""Its docstring may name tools/tests/smoke.sh."""\n'
            "from tools.gm import model, gone\n"
            "from tools.tests import REPO_ROOT\n"
            'SMOKE = REPO_ROOT / "tools" / "tests" / "smoke.sh"\n')
        found = missing_calls(planted)
        self.assertEqual(
            sorted({line.split(": calls ")[1] for line in found}),
            ["tools/brick-test/gone.sh", "tools/fake_aging/run", "tools/go-sbom",
             "tools/tests", "tools/tests/check-base.sh", "tools/tests/smoke.sh"], found)
        self.assertEqual({line.split(":")[0] for line in found}, {script, "tools/planted.py"})


if __name__ == "__main__":
    unittest.main()
