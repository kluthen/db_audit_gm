"""The local Docker engine for `gmctl engine` (v1.4.1 capture W2 §1.1): whether
it is free, and the images a run builds and takes back. It is handed the shell
its docker commands run through."""

import shlex

from tools.gm import docker, fit, localimpl, model
from tools.gm.base import GmError


class Images:
    """The local Docker engine: is it free, and the images this run builds."""

    def __init__(self, shell, root):
        self._shell, self._root = shell, root
        self._before = {}           # tag this run moves -> the image that had it, or None

    def refuse_unless_free(self):
        """An engine that answers, a swarm manager, no game on it."""
        info = self._shell("docker", "info", "--format", "{{.Swarm.ControlAvailable}}")
        if info.code:
            raise GmError(f"no Docker engine answers: {info.said}")
        if info.stdout.strip() != "true":
            raise GmError("this Docker engine is no swarm manager, and the test needs one: "
                          "docker swarm init")
        games = self._games()
        if games:
            raise GmError(f"a game is deployed on this Docker engine: {', '.join(sorted(games))}; "
                          "the test would disturb it: add the version once it is torn down")

    def _games(self):
        """The games on the engine. gmctl deploy labels a game's configs and
        secrets, and its helper containers; never its services."""
        key, shown = localimpl.LABEL_GAME, f'{{{{.Label "{localimpl.LABEL_GAME}"}}}}'
        found = "".join(self._ask(*kind, "--filter", f"label={key}", "--format", shown)
                        for kind in (("ps", "-a"), ("config", "ls"), ("secret", "ls")))
        services = self._ask("service", "ls", "-q", "--filter", f"label={key}").split()
        if services:
            found += self._ask("service", "inspect", "--format",
                               f'{{{{index .Spec.Labels "{key}"}}}}', *services)
        return set(found.split())

    def _ask(self, *args):
        done = self._shell("docker", *args)
        if done.code:
            raise GmError(f"docker {' '.join(args[:2])}: {done.said}")
        return done.stdout

    def _id(self, image):
        done = self._shell("docker", "image", "inspect", "--format", "{{.Id}}", image)
        return done.stdout.strip() if done.code == 0 else None

    def build(self, brick):
        """Build the image of a brick Definition's version."""
        image = model.image_key(brick)
        command = fit.build_command(docker.Docker(), image, brick, self._root)
        done = self._shell(*shlex.split(command))
        if done.code:
            raise GmError(f"image {image}: {done.said}")

    def build_missing(self, brick):
        """Build it only when it is not there; it stays, whatever follows."""
        if self._id(model.image_key(brick)) is None:
            self.build(brick)

    def build_tried(self, brick):
        """Build the version under test, always; undo() takes it away."""
        self._before = {tag: self._id(tag) for tag in model.image_tags(brick)}
        self.build(brick)

    def keep(self):
        """The image build_tried made stays: undo() has nothing to do."""
        self._before = {}

    def undo(self):
        """Remove the image build_tried made, its names given back."""
        built = {}
        for tag, before in self._before.items():
            now = self._id(tag)
            if now is None or now == before:
                continue
            built[now] = tag
            if before is None:
                self._ask("image", "rm", tag)
            else:
                self._ask("image", "tag", before, tag)
        for image in built:         # untagged, it may still be there
            if self._id(image) is not None:
                self._shell("docker", "image", "rm", image)
