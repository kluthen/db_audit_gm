"""The order of imports in tools/gm/ (v1.4.1 capture W1 §2.3): every call goes
one way. A new module takes its place by a line in the tables below."""

import ast
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools.tests import REPO_ROOT

GM = REPO_ROOT / "tools" / "gm"
SECTION = "v1.4.1 capture W1 §2.3"

# module -> (what it may import of tools/gm, what more inside a function only).
# A module in neither table is not judged.
MAY_IMPORT = {
    "base": ((), ()),
    "engines": (("base",), ()),
    "model": (("base", "engines", "fogbank"), ("panelspec", "panelpage", "mapping")),
    "monitoring": (("base", "model", "execnode"), ()),
    "sources": (("base",), ()),
    "runner": (("base",), ()),
    "gitrepo": (("base",), ()),
    "images": (("base", "docker", "fit", "localimpl", "model"), ()),
    "engineadd": (("base", "catalogue", "engines", "gitrepo", "images", "model", "runner",
                   "sources"), ()),
}
# module -> the only modules that may import it.
IMPORTED_ONLY_BY = {
    "sources": ("engineadd",),
    "runner": ("engineadd",),
    "gitrepo": ("engineadd",),
    "images": ("engineadd",),
    "engineadd": ("__init__",),
    "monitoring": ("aging",),
}


def _targets(node, modules):
    """The modules of tools/gm an import statement names; the package itself
    is `__init__`."""
    if isinstance(node, ast.Import):
        names = [alias.name.split(".") for alias in node.names]
    else:
        base = node.module.split(".") if node.module else []
        if node.level:      # tools/gm has no subfolder: `.` is tools.gm
            base = ["tools", "gm"][:3 - node.level] + base
        names = [base + [alias.name] for alias in node.names]
    for parts in names:
        if parts[:2] == ["tools", "gm"]:
            yield parts[2] if len(parts) > 2 and parts[2] in modules else "__init__"


def _imports(tree, modules):
    """`(line, module of tools/gm, inside a function)` for every import."""
    def walk(node, late):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for target in _targets(node, modules):
                yield node.lineno, target, late
        late = late or isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        for child in ast.iter_child_nodes(node):
            yield from walk(child, late)
    return walk(tree, False)


def violations(folder, may_import=MAY_IMPORT, imported_only_by=IMPORTED_ONLY_BY):
    """Every import in `folder` (a copy of tools/gm) that goes against the
    two tables."""
    paths = sorted(Path(folder).glob("*.py"))
    modules = {path.stem for path in paths}
    out = []
    for path in paths:
        name = path.stem
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for line, target, late in _imports(tree, modules):
            where = f"tools/gm/{path.name}:{line}: imports {target}"
            if name in may_import:
                top, inside = may_import[name]
                if target not in top and not (late and target in inside):
                    allowed = f"{', '.join(top)} only" if top else "no module of tools/gm"
                    if inside:
                        allowed += f" (inside a function, also {', '.join(inside)})"
                    out.append(f"{where}; {name} may import {allowed} ({SECTION})")
            if target in imported_only_by and name not in imported_only_by[target]:
                out.append(f"{where}; only {', '.join(imported_only_by[target])} may import "
                           f"it ({SECTION})")
    return out


class ImportOrderTest(unittest.TestCase):
    def planted(self, module, code, **tables):
        """The violations of a copy of tools/gm with `code` appended to
        `module`, and the line `code` starts at."""
        with tempfile.TemporaryDirectory(prefix="gm-structure-") as tmp:
            folder = Path(tmp) / "gm"
            shutil.copytree(GM, folder, ignore=shutil.ignore_patterns("__pycache__"))
            path = folder / f"{module}.py"
            text = path.read_text(encoding="utf-8")
            path.write_text(text + code, encoding="utf-8")
            return violations(folder, **tables), text.count("\n") + 1

    def test_the_tree_keeps_the_order(self):
        for module in MAY_IMPORT:
            self.assertTrue((GM / f"{module}.py").is_file(), module)
        self.assertEqual(violations(GM), [])

    def test_an_upward_import_is_reported(self):
        found, line = self.planted("engines", "from tools.gm import model\n")
        self.assertEqual(found, [f"tools/gm/engines.py:{line}: imports model; engines may "
                                 "import base only (v1.4.1 capture W1 §2.3)"])

    def test_every_form_of_import_is_seen(self):
        for code in ("from . import model\n",
                     "from .model import GmError\n",
                     "from tools.gm import model\n",
                     "from tools.gm.model import GmError\n",
                     "import tools.gm.model\n",
                     "import tools.gm.model as loader\n",
                     "from ..gm import model\n",
                     "def late():\n    from . import model\n",
                     "class Late:\n    def f(self):\n        import tools.gm.model\n"):
            with self.subTest(code=code):
                found, _ = self.planted("engines", code)
                self.assertEqual(len(found), 1, found)
                self.assertIn("imports model", found[0])

    def test_the_package_itself_is_upward(self):
        for code in ("from tools import gm\n", "import tools.gm\n", "from . import main\n"):
            with self.subTest(code=code):
                found, _ = self.planted("base", code)
                self.assertEqual(len(found), 1, found)
                self.assertIn("imports __init__; base may import no module of tools/gm",
                              found[0])

    def test_the_loader_imports_the_panel_late_only(self):
        self.assertEqual(self.planted("model", "def f():\n    from . import panelspec\n")[0], [])
        found, _ = self.planted("model", "from . import panelspec\n")
        self.assertEqual(len(found), 1, found)
        self.assertIn("imports panelspec", found[0])

    def test_a_module_imported_by_others_than_its_own_is_reported(self):
        for module, owner in (("sources", "engineadd"), ("runner", "engineadd"),
                              ("gitrepo", "engineadd"), ("images", "engineadd"),
                              ("engineadd", "__init__")):
            found, line = self.planted("fit", f"from . import {module}\n")
            self.assertEqual(found, [f"tools/gm/fit.py:{line}: imports {module}; only {owner} may "
                                     "import it (v1.4.1 capture W1 §2.3)"])

    def test_the_commands_modules_keep_their_rows(self):
        for module, target, allowed in (
                ("runner", "model", "base only"),
                ("gitrepo", "model", "base only"),
                ("images", "engines", "base, docker, fit, localimpl, model only"),
                ("engineadd", "docker", "base, catalogue, engines, gitrepo, images, model, "
                                        "runner, sources only")):
            with self.subTest(module=module):
                found, line = self.planted(module, f"from tools.gm import {target}\n")
                self.assertEqual(found, [f"tools/gm/{module}.py:{line}: imports {target}; "
                                         f"{module} may import {allowed} "
                                         "(v1.4.1 capture W1 §2.3)"])

    def test_the_engine_code_loads_without_the_loader(self):
        code = ("import sys, tools.gm.engines; "
                "print(sorted(m for m in sys.modules if m.startswith('tools.gm.')))")
        done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                              cwd=str(REPO_ROOT), check=True)
        self.assertEqual(done.stdout.strip(), "['tools.gm.base', 'tools.gm.engines']")


if __name__ == "__main__":
    unittest.main()
