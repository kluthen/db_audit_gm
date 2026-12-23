"""Unit tests of gmctl (tools/gm), and the helpers they share."""

import contextlib
import hashlib
import http.client
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.parse
from pathlib import Path
from unittest import mock

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
FIXTURE_SCENARIO = FIXTURES / "fixture-audit"
GMCTL = REPO_ROOT / "tools" / "gmctl"
# A `docker` stand-in answering as FakeDocker does, put first on PATH of gmctl
# run by run_gmctl, so `fit` never reaches a real engine there.
FAKE_BIN = Path(__file__).resolve().parent / "fakebin"

SUFFICIENT = {"cpu": "2", "memory": "4G", "disk": "20G"}
INSUFFICIENT = {"cpu": "0.5", "memory": "4G", "disk": "20G"}


class ScenarioCopyTest(unittest.TestCase):
    """Each test works on a fresh copy of the fixture scenario."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="gmctl-test-")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.scenario = self.tmp / "fixture-audit"
        shutil.copytree(FIXTURE_SCENARIO, self.scenario)
        # `fit` called in-process reads the images from a FakeDocker (shaped by fake_engine)
        engine = mock.patch("tools.gm.fit.Docker",
                            lambda endpoint=None: FakeDocker.from_environment(endpoint))
        engine.start()
        self.addCleanup(engine.stop)
        # gmctl called in-process without a `systemd` (deploy, teardown,
        # restart...) gets this test's FakeSystemd, never the user's manager:
        # a game with a panel would otherwise install a real
        # dbagm-<game>_panel unit that outlives the test.
        from tools.gm import aging
        from tools.tests.test_aging import FakeSystemd
        default_manager = FakeSystemd(self.tmp / "default-manager")
        manager = mock.patch.object(aging, "Systemd", lambda *a, **kw: default_manager)
        manager.start()
        self.addCleanup(manager.stop)

    def fake_engine(self, missing=(), unreachable=False):
        """The engine `fit` reads, in-process or through run_gmctl, for this test."""
        env = mock.patch.dict(os.environ, {
            FAKE_MISSING_ENV: ",".join(missing),
            FAKE_UNREACHABLE_ENV: "1" if unreachable else ""})
        env.start()
        self.addCleanup(env.stop)

    def edit_yaml(self, relpath, change):
        path = self.scenario / relpath
        data = yaml.safe_load(path.read_text())
        change(data)
        path.write_text(yaml.safe_dump(data, sort_keys=False))

    def node(self, data, name):
        return next(n for n in data["nodes"] if n["name"] == name)


ENGINE_FILES = FIXTURES / "fixture-engine-files"


def engine_files_scenario(folder, **pin):
    """A copy in `folder` of fixture-engines on fixture-engine-files' postgres
    0.10.0, a brick with one file per version; `pin` the db node's brick keys
    beside id and version. Returns the scenario's folder."""
    scenario = Path(folder) / "fixture-engines"
    shutil.copytree(FIXTURES / "fixture-engines", scenario)
    shutil.rmtree(scenario / "bricks" / "postgres")
    shutil.copytree(ENGINE_FILES / "bricks" / "postgres", scenario / "bricks" / "postgres")
    path = scenario / "scenario.yaml"
    data = yaml.safe_load(path.read_text())
    next(n for n in data["nodes"] if n["name"] == "db")["brick"] = {
        "id": "postgres", "version": "0.10.0", **pin}
    path.write_text(yaml.safe_dump(data, sort_keys=False))
    for path in (scenario / "faults").glob("*/fault.yaml"):     # both on every version
        data = yaml.safe_load(path.read_text())
        data["applies_to"]["bricks"] = [{"id": "postgres", "versions": ["0.10.0"]}]
        path.write_text(yaml.safe_dump(data, sort_keys=False))
    return scenario


def run_gmctl(*args):
    env = dict(os.environ)
    env["PATH"] = f"{FAKE_BIN}{os.pathsep}{env.get('PATH', '')}"
    return subprocess.run(
        [sys.executable, str(GMCTL), *map(str, args)],
        capture_output=True, text=True, env=env, cwd=str(REPO_ROOT),
    )


# What FakeDocker.from_environment reads: the images missing (comma-separated),
# and "1" for an engine that does not answer.
FAKE_MISSING_ENV = "DBAGM_FAKE_DOCKER_MISSING"
FAKE_UNREACHABLE_ENV = "DBAGM_FAKE_DOCKER_UNREACHABLE"
UNREACHABLE = ("Cannot connect to the Docker daemon at unix:///var/run/docker.sock. "
               "Is the docker daemon running?")

FAKE_ENGINE_NAME = "gm-host"        # what the fake engine's `docker info` names it

# Every image of the fake engine sits on one shared base layer (as the brick
# images on debian:13-slim) under one layer of its own.
BASE_LAYER = ("sha256:" + "b" * 64, 78 * 1024 ** 2)
OWN_LAYER_SIZE = 100 * 1024 ** 2


def own_layer(image):
    return ("sha256:" + hashlib.sha256(image.encode()).hexdigest(), OWN_LAYER_SIZE)


def image_id(image):
    return "sha256:" + hashlib.sha256(f"id:{image}".encode()).hexdigest()


# --- The Engine API over `docker system dial-stdio` (interfaces §11.2) ----------

API_VERSION = "1.57"            # the fakes' engines' API, above the floor (1.52)


def read_api_request(stdin):
    """The HTTP request docker.dial feeds `docker system dial-stdio`, read
    from its input (a descriptor or a binary file): `(method, path, query,
    body)`, the path unquoted, `body` the JSON sent (None when empty)."""
    def read(n):
        return os.read(stdin, n) if isinstance(stdin, int) else stdin.read(n)
    data = b""
    while b"\r\n\r\n" not in data:
        chunk = read(65536)
        if not chunk:
            break
        data += chunk
    head, _, body = data.partition(b"\r\n\r\n")
    lines = head.decode().split("\r\n")
    method, target, _ = lines[0].split(" ", 2)
    length = next((int(line.split(":", 1)[1]) for line in lines[1:]
                   if line.lower().startswith("content-length:")), 0)
    while len(body) < length:
        chunk = read(length - len(body))
        if not chunk:
            break
        body += chunk
    path, _, query = target.partition("?")
    return (method, urllib.parse.unquote(path), dict(urllib.parse.parse_qsl(query)),
            json.loads(body) if body else None)


def api_answer(status, content, chunked=True):
    """An engine's HTTP/1.1 answer, `content` as its JSON body, chunked (as
    the engine sends any body over 2 KiB) unless `chunked` is false."""
    body = json.dumps(content).encode()
    head = (f"HTTP/1.1 {status} {http.client.responses.get(status, 'Unknown')}\r\n"
            f"Api-Version: {API_VERSION}\r\nContent-Type: application/json\r\n"
            "Connection: close\r\n")
    if not chunked:
        return (head + f"Content-Length: {len(body)}\r\n\r\n").encode() + body
    out = (head + "Transfer-Encoding: chunked\r\n\r\n").encode()
    for i in range(0, len(body), 100):
        piece = body[i:i + 100]
        out += f"{len(piece):x}\r\n".encode() + piece + b"\r\n"
    return out + b"0\r\n\r\n"


def service_swap(service_object):
    """A service's `SwapBytes` as the Engine API reads it, None when unset."""
    return (((service_object.get("Spec") or {}).get("TaskTemplate") or {})
            .get("Resources") or {}).get("SwapBytes")


class FakeDocker:
    """Stands in for tools.gm.docker.Docker: records every call and keeps an
    in-memory engine (services, networks, volumes, configs, secrets, each
    with its labels), so deploy, exec and teardown run without Docker.

    `fail` maps a command prefix (tuple) to the stderr it fails with;
    `health` is what `docker inspect` reports for every container.
    `images`: True, every image is present (BASE_LAYER, then its own
    layer); False, none is; or a dict of the present images, each to its
    layers `[(diff id, size)]` bottom first. `missing` removes images;
    `reachable=False` makes every command fail as an engine that does not
    answer. `name` is the engine's (`docker info`), `nodes` what `docker
    node ls` lists, `{hostname: (status, availability, manager status)}`
    (by default the engine alone, the swarm's leader).

    Several hosts (`FakeDocker.cluster`): the manager's fake reaches each
    other host's behind `.on_host`, as tools.gm.docker.Docker does; a
    service runs, and its volumes live, on the host its stack-file
    constraint names. `unattended=False` fails the probe a host timer's run
    would make (no SSH agent); `ids` gives images other ids; `docker save`
    streams an image and `docker load` adds it. `networks` gives the engine's
    own networks, `{name: [subnet, ...]}`, unlabelled; `docker network
    inspect` reports each network's subnets (a stack's overlay its `ipam`'s).

    The Engine API (v1.1, interfaces §11.2): `docker system dial-stdio`
    answers a service's read and update from `api_services`, each service
    as the API reads it (`ID`, `Version.Index`, `Spec`), made from its
    labels on its first read and dropped by `docker stack deploy` (whose
    stack file has no swap); `api_requests` records `(method, path, query,
    body)`; `keeps_swap=False` makes an update drop `SwapBytes`, as an
    engine below the floor does. `versions` is what `docker version`
    reports, `{"client": (version, API version), "server": (...)}`."""

    KINDS = ("service", "network", "volume", "config", "secret")

    def __init__(self, swarm=("active", True), images=True, health="healthy", fail=None,
                 endpoint=None, missing=(), reachable=True, name=None, nodes=None,
                 unattended=True, ids=None, networks=None, versions=None, keeps_swap=True):
        from tools.gm.docker import Docker
        self._docker = Docker(endpoint)
        self.versions = dict(versions or {"client": ("29.10.0", API_VERSION),
                                          "server": ("29.9.1", API_VERSION)})
        self.keeps_swap = keeps_swap
        self.api_services = {}          # service -> the Engine API's service object
        self.api_requests = []
        self.endpoint = endpoint
        self.name = name or FAKE_ENGINE_NAME
        self.nodes = (dict(nodes) if nodes is not None
                      else {self.name: ("Ready", "Active", "Leader")})
        self.unattended = unattended
        self.ids = dict(ids or {})
        self.loaded = {}                # images `docker load` added: name -> id
        self.contexts = {}              # the client's Docker contexts: name -> endpoint
        self.hosts = {}                 # on the manager's: host name -> FakeDocker
        self.placement = {}             # on the manager's: service -> host name
        self.manager = None             # on another host's: the manager's FakeDocker
        self.service_hosts = {}         # on the manager's: service -> the host it runs on
        self.swarm = swarm
        self.images = images
        self.missing = set(missing)
        self.reachable = reachable
        self.health = health
        self.fail = dict(fail or {})
        self.calls = []
        self.helpers = []               # `docker run` helper containers (snapshot, restore)
        self.objects = {kind: {} for kind in self.KINDS}
        self.subnets = {}               # network name -> its subnets
        for net, subnets in (networks or {}).items():
            self.add("network", net)
            self.subnets[net] = list(subnets)

    @classmethod
    def cluster(cls, manager, workers, availability="Active", **kwargs):
        """The manager's fake engine, each worker's behind `.on_host`; every
        node Ready and the workers `availability`. `workers` maps each
        worker's name to the keyword arguments of its fake."""
        nodes = {manager: ("Ready", "Active", "Leader")}
        nodes.update({w: ("Ready", availability, "") for w in workers})
        mgr = cls(name=manager, nodes=nodes, **kwargs)
        for worker, options in workers.items():
            fake = cls(name=worker, swarm=("active", False),
                       **dict({"images": False}, **(options or {})))
            fake.manager = mgr
            mgr.hosts[worker] = fake
        return mgr

    # Docker's host navigation (tools.gm.docker.Docker), on the fakes
    def on_host(self, host):
        if host is None or host == self.name or not self.hosts:
            return self
        return self.hosts[host]

    def for_service(self, service):
        return self.on_host(self.placement.get(service) or self.service_hosts.get(service))

    def every_host(self):
        return [self] + [self.hosts[name] for name in sorted(self.hosts)]

    @contextlib.contextmanager
    def stream(self, args):
        args = [str(a) for a in args]
        self.calls.append(args)
        assert args[0] == "save", args
        if self.layers(args[1]) is None:
            from tools.gm.docker import DockerError
            raise DockerError(args, 1, f"Error response from daemon: No such image: {args[1]}")
        yield io.BytesIO(f"{args[1]}\n{self._image_id(args[1])}".encode())

    def _image_id(self, name):
        return self.loaded.get(name) or self.ids.get(name) or image_id(name)

    @classmethod
    def from_environment(cls, endpoint=None):
        """The engine set by ScenarioCopyTest.fake_engine (every image present
        by default), as `fit` and the `docker` stand-in on PATH read it."""
        missing = [m for m in os.environ.get(FAKE_MISSING_ENV, "").split(",") if m]
        return cls(missing=missing, reachable=os.environ.get(FAKE_UNREACHABLE_ENV) != "1",
                   endpoint=endpoint)

    def layers(self, image):
        """The image's layers `[(diff id, size)]`, None when it is absent."""
        if image in self.loaded:
            return [BASE_LAYER, own_layer(image)]
        if image in self.missing or self.images is False:
            return None
        if self.images is True:
            return [BASE_LAYER, own_layer(image)]
        return self.images.get(image)

    def _image_by_id(self, ident):
        names = [] if self.images in (True, False) else list(self.images)
        names += [c[-1] for c in self.calls if c[:2] == ["image", "inspect"]]
        return next((n for n in names if image_id(n) == ident or n == ident), None)

    def describe(self):
        return self._docker.describe()

    def command(self, args):
        return self._docker.command(args)

    def add(self, kind, name, labels=None):
        self.objects[kind][name] = dict(labels or {})

    def names(self, kind):
        return sorted(self.objects[kind])

    def called(self, *prefix):
        return [c for c in self.calls if tuple(c[:len(prefix)]) == prefix]

    def swap(self, service):
        """The service's `SwapBytes` as the Engine API last set it."""
        return service_swap(self.api_services.get(service) or {})

    def replicas(self, service):
        spec = (self.api_services.get(service) or {}).get("Spec") or {}
        return ((spec.get("Mode") or {}).get("Replicated") or {}).get("Replicas")

    def _api_service(self, ref):
        for name, obj in self.api_services.items():
            if ref in (name, obj["ID"]):
                return obj
        if ref not in self.objects["service"]:
            return None
        obj = {"ID": f"id-{ref}", "Version": {"Index": 10},
               "Spec": {"Name": ref, "Labels": dict(self.objects["service"][ref]),
                        "TaskTemplate": {"ContainerSpec": {"Image": "image"},
                                         "Resources": {"Limits": {}}},
                        "Mode": {"Replicated": {"Replicas": 0}}}}
        self.api_services[ref] = obj
        return obj

    def _engine_api(self, stdin):
        method, path, query, body = read_api_request(stdin)
        self.api_requests.append((method, path, query, body))
        parts = path.strip("/").split("/")
        obj = self._api_service(parts[1]) if len(parts) > 1 and parts[0] == "services" else None
        if obj is None:
            return api_answer(404, {"message": f"service {parts[-1]} not found"})
        if method == "GET" and len(parts) == 2:
            return api_answer(200, obj)
        if method == "POST" and parts[2:] == ["update"]:
            if int(query.get("version", -1)) != obj["Version"]["Index"]:
                return api_answer(500, {"message": "rpc error: code = Unknown desc = update "
                                                   "out of sequence"})
            spec = json.loads(json.dumps(body))
            if not self.keeps_swap:
                ((spec.get("TaskTemplate") or {}).get("Resources") or {}).pop("SwapBytes", None)
            obj["Spec"] = spec
            obj["Version"]["Index"] += 1
            return api_answer(200, {"Warnings": None}, chunked=False)
        return api_answer(404, {"message": f"page not found: {method} {path}"})

    def run(self, args, input=None, stdin=None, capture=True, check=True, timeout=None,
            env=None, new_session=False, binary=False):
        from tools.gm.docker import DockerError
        args = [str(a) for a in args]
        self.calls.append(args)
        if args == ["system", "dial-stdio"] and self.reachable:
            return subprocess.CompletedProcess(args, 0, self._engine_api(stdin), b"")
        if new_session and env is not None and "SSH_AUTH_SOCK" not in env \
                and not self.unattended:
            stderr = f"{self.name}: Permission denied (publickey)."
            if check:
                raise DockerError(args, 255, stderr)
            return subprocess.CompletedProcess(args, 255, "", stderr)
        for prefix, stderr in self.fail.items():
            if tuple(args[:len(prefix)]) == tuple(prefix):
                if check:
                    raise DockerError(args, 1, stderr)
                return subprocess.CompletedProcess(args, 1, "", stderr)
        out = self._respond(args, input, stdin)
        if isinstance(out, tuple):
            rc, text = out
            if check and rc:
                raise DockerError(args, rc, text)
            return subprocess.CompletedProcess(args, rc, "", text)
        return subprocess.CompletedProcess(args, 0, out, "")

    def lines(self, args):
        return [l.strip() for l in (self.run(args).stdout or "").splitlines() if l.strip()]

    def json(self, args):
        import json
        return json.loads(self.run(args).stdout or "null")

    @staticmethod
    def _filters(args):
        return [args[i + 1] for i, a in enumerate(args) if a == "--filter"]

    def _matching(self, kind, args):
        names = []
        for name, labels in self.objects[kind].items():
            ok = True
            for flt in self._filters(args):
                if flt.startswith("label="):
                    key, _, value = flt[len("label="):].partition("=")
                    ok = ok and labels.get(key) == value
            if ok:
                names.append(name)
        return sorted(names)

    def _labels(self, args):
        labels = {}
        for i, a in enumerate(args):
            if a == "--label":
                key, _, value = args[i + 1].partition("=")
                labels[key] = value
        return labels

    def _respond(self, args, input, stdin):
        cmd = args[0]
        if not self.reachable:
            return (1, UNREACHABLE)
        if cmd == "version":
            fmt = args[args.index("--format") + 1] if "--format" in args else ""
            if "APIVersion" not in fmt:
                return self.versions["server"][0] + "\n"
            for side in ("Client", "Server"):
                version, api = self.versions[side.lower()]
                fmt = fmt.replace(f"{{{{.{side}.Version}}}}", version)
                fmt = fmt.replace(f"{{{{.{side}.APIVersion}}}}", api)
            return fmt + "\n"
        if cmd == "info" and "{{.Name}}" in args:
            return self.name + "\n"
        if args[:2] == ["node", "ls"]:
            if not self.swarm[1]:
                return (1, "Error response from daemon: This node is not a swarm manager.")
            return "".join(f"{host}\t{status}\t{avail}\t{mgr}\n"
                           for host, (status, avail, mgr) in self.nodes.items())
        if cmd == "info":
            return json.dumps({"LocalNodeState": self.swarm[0], "ControlAvailable": self.swarm[1]})
        if cmd == "swarm" and args[1] == "init":
            self.swarm = ("active", True)
            return ""
        if args[:2] == ["image", "inspect"]:
            name = args[-1]
            layers = self.layers(name)
            if layers is None:
                return (1, f"Error response from daemon: No such image: {name}")
            if "{{json .}}" not in args:
                return self._image_id(name) + "\n"
            return json.dumps({"Id": self._image_id(name), "RepoTags": [name],
                               "Size": sum(size for _, size in layers),
                               "RootFS": {"Type": "layers",
                                          "Layers": [diff for diff, _ in layers]}})
        if cmd == "history":
            name = self._image_by_id(args[-1])
            if name is None and self.images is True:
                name = args[-1]         # every default image has the same layer sizes
            layers = self.layers(name) if name else None
            if layers is None:
                return (1, f"Error response from daemon: No such image: {args[-1]}")
            # newest first, with rows that add no layer (ENTRYPOINT, ARG) at 0
            return "0\n" + "".join(f"{size}\n0\n" for _, size in reversed(layers))
        if cmd in ("config", "secret") and args[1] == "create":
            name = args[-2]
            if name in self.objects[cmd]:
                return (1, f"{cmd} {name} already exists")
            self.add(cmd, name, self._labels(args))
            return name
        if args[:2] == ["stack", "deploy"]:
            stack_file, gid = args[args.index("-c") + 1], args[-1]
            stack = yaml.safe_load(Path(stack_file).read_text())
            ns = {"com.docker.stack.namespace": gid}
            where = {}
            for svc, spec in stack["services"].items():
                self.add("service", f"{gid}_{svc}", ns)
                self.api_services.pop(f"{gid}_{svc}", None)     # the stack file has no swap
                for constraint in ((spec.get("deploy") or {}).get("placement") or {}) \
                        .get("constraints") or []:
                    if constraint.startswith("node.hostname == "):
                        self.service_hosts[f"{gid}_{svc}"] = constraint.split("== ", 1)[1]
                for vol in spec.get("volumes") or []:
                    where[vol["source"]] = self.on_host(self.service_hosts.get(f"{gid}_{svc}"))
            for net, spec in (stack.get("networks") or {}).items():
                self.add("network", f"{gid}_{net}", ns)
                self.subnets[f"{gid}_{net}"] = [c["subnet"] for c in
                                               ((spec or {}).get("ipam") or {}).get("config") or []]
            for vol in (stack.get("volumes") or {}).values():
                where.get(vol["name"], self).add("volume", vol["name"],
                                                 {**ns, **(vol.get("labels") or {})})
            return ""
        if cmd == "load":
            name, ident = stdin.read().decode().split("\n")
            self.loaded[name] = ident
            return f"Loaded image: {name}\n"
        if args[:2] == ["context", "inspect"]:
            if args[-1] not in self.contexts:
                return (1, f"context \"{args[-1]}\" does not exist")
            return self.contexts[args[-1]] + "\n"
        if args[:2] == ["context", "create"]:
            host = args[args.index("--docker") + 1].split("=", 1)[1]
            self.contexts[args[2]] = host
            return args[2] + "\n"
        if cmd == "ps":
            ids = []
            swarm = self.manager or self
            for svc, labels in sorted(swarm.objects["service"].items()):
                if swarm.hosts and swarm.service_hosts.get(svc, swarm.name) != self.name:
                    continue        # the service's task runs on another host
                ctr = {"com.docker.swarm.service.name": svc, **labels}
                ok = True
                for flt in self._filters(args):
                    if flt.startswith("label="):
                        key, _, value = flt[len("label="):].partition("=")
                        ok = ok and ctr.get(key) == value
                if ok:
                    ids.append(f"{svc}.1.ctr")
            return "".join(f"{i}\n" for i in ids)
        if cmd == "inspect":
            return self.health + "\n"
        if args[:2] == ["service", "ps"]:
            return "Running 5 seconds ago\t\n"
        if args[:2] == ["network", "inspect"]:
            names = [a for a in args[args.index("--format") + 2:]]
            return "".join(f"{n}\t" + "".join(f"{sub} " for sub in self.subnets.get(n, []))
                           + "\n" for n in names)
        if args[:2] == ["volume", "create"]:        # the snapshot's copies, a restart's volumes
            self.add("volume", args[-1], self._labels(args))
            return args[-1] + "\n"
        if args[:2] == ["volume", "inspect"]:
            if args[-1] not in self.objects["volume"]:
                return (1, f"Error response from daemon: get {args[-1]}: no such volume")
            return args[-1] + "\n"
        if cmd == "run":                            # a helper container (--rm)
            self.helpers.append(args)
            return ""
        if cmd in self.KINDS and args[1] == "ls":
            return "".join(f"{n}\n" for n in self._matching(cmd, args))
        if cmd in self.KINDS and args[1] == "rm":
            for name in args[2:]:
                if name.startswith("-"):
                    continue
                if name not in self.objects[cmd]:
                    return (1, f"no such {cmd}: {name}")
                del self.objects[cmd][name]
                if cmd == "service":
                    self.api_services.pop(name, None)
            return ""
        if cmd == "exec":
            if isinstance(input, str) and "json_agg(datname" in input:
                return "[]\n"                      # load-data's survey: no database
            if isinstance(input, str) and "FROM pg_catalog.pg_replication_slots" in input \
                    and input.startswith("SELECT pg_catalog.json_build_object('name'"):
                return ""                          # the snapshot's slots (v0.5): none
            return "exec-output\n"
        if args[:2] == ["service", "logs"]:
            return "log line\n"
        raise AssertionError(f"FakeDocker: unexpected command {args}")
