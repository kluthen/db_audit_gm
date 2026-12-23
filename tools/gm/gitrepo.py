"""The repository `gmctl engine` commits a version in (v1.4.1 capture W2 §1.1).
It is handed the shell its git commands run through."""

from pathlib import Path

from tools.gm.base import GmError

UNDER_WAY = {"MERGE_HEAD": "a merge", "rebase-merge": "a rebase", "rebase-apply": "a rebase",
             "CHERRY_PICK_HEAD": "a cherry-pick", "REVERT_HEAD": "a revert"}


class Git:
    """The repository the version is committed in. No hook of the user's runs:
    one could stop a command half-way, or touch other files (spec D957)."""

    def __init__(self, shell, root):
        self._shell, self._root = shell, root

    def _try(self, *args):
        return self._shell("git", "-c", "core.hooksPath=/dev/null", *args)

    def __call__(self, *args):
        done = self._try(*args)
        if done.code:
            raise GmError(f"git {args[0]}: {done.stderr.strip() or done.said}")
        return done.stdout

    def refuse_unless_ready(self):
        """A work tree on a branch, nothing under way, and an author."""
        top = self._try("rev-parse", "--show-toplevel")
        if top.code or Path(top.stdout.rstrip("\n")).resolve() != self._root.resolve():
            raise GmError(f"{self._root} is not a git work tree: the version is committed there")
        for name, what in UNDER_WAY.items():
            if (self._root / self("rev-parse", "--git-path", name).rstrip("\n")).exists():
                raise GmError(f"{what} is under way in this checkout: end it first (git status)")
        if self.branch() is None or self._try("rev-parse", "--verify", "-q", "HEAD").code:
            raise GmError("no branch with a commit is checked out: git switch <branch> first")
        for who in ("AUTHOR", "COMMITTER"):
            if self._try("-c", "user.useConfigOnly=true", "var", f"GIT_{who}_IDENT").code:
                raise GmError("git has no author name: git config --global user.name \"<name>\" "
                              "&& git config --global user.email \"<address>\"")

    def branch(self):
        """The branch checked out, or None."""
        done = self._try("symbolic-ref", "--short", "-q", "HEAD")
        return done.stdout.strip() if done.code == 0 else None

    def has_branch(self, name):
        return self._try("show-ref", "--verify", "-q", f"refs/heads/{name}").code == 0

    def lacks(self, branch, other):
        """How many commits of `other` `branch` does not contain."""
        return int(self("rev-list", "--count", f"refs/heads/{branch}..refs/heads/{other}"))

    def changes(self, folder):
        """The folder's files that are not as committed, untracked ones too."""
        listed = self("status", "--porcelain=v1", "-z", "--no-renames", "--untracked-files=all",
                      "--", folder)
        return [item[3:] for item in listed.split("\0") if item]

    def committed(self, path):
        """The bytes a checkout of the last commit gives this file, or None."""
        if not self("ls-tree", "--name-only", "HEAD", "--", path).strip():
            return None
        return self("cat-file", "--filters", f"HEAD:{path}").encode("utf-8", "surrogateescape")

    def folder_id(self, folder):
        """The id of the folder as the last commit has it."""
        return self("rev-parse", f"HEAD:{folder}").strip()

    def is_tracked(self, path):
        return self._try("ls-files", "--error-unmatch", "--", path).code == 0

    def commit(self, path, message):
        """Commit this one file, whatever else is modified or staged."""
        self("commit", "--only", "--no-verify", "-q", "-m", message, "--", path)
