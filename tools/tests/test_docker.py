"""tools/gm/docker.py: the Engine API exchange that sets a server's swap
(v1.1 interfaces §11.2, spec D724) and the versions the engine floor reads
(§11.3), over a stubbed `Docker.run`: the stub reads the request
`docker.dial` feeds `docker system dial-stdio` and answers it as the
engine would, chunked or not."""

import json
import select
import subprocess
import unittest

from tools.gm import docker as dockermod
from tools.gm.docker import Docker, DockerError
from tools.gm.model import GmError
from tools.tests import api_answer, read_api_request

SERVICE = "g1_archive"
SPEC = {"Name": SERVICE,
        "Labels": {"com.docker.stack.namespace": "g1", "fogbank.type": "std.s"},
        "TaskTemplate": {"ContainerSpec": {"Image": "dbagm/vm:1", "Env": ["VARIABLE=value"] * 200},
                         "Resources": {"Limits": {"NanoCPUs": 250000000,
                                                  "MemoryBytes": 268435456}}},
        "Mode": {"Replicated": {"Replicas": 0}}}


class StubDocker(Docker):
    """A Docker whose `run` answers `dial-stdio` from `answer(method, path,
    query, body) -> bytes` and `version` from `versions`; `requests` records
    each exchange: (method, path, query, body, head, input still open)."""

    def __init__(self, answer, versions="29.10.0|1.57|29.9.1|1.57"):
        super().__init__("ssh://gm@h1")
        self.answer = answer
        self.versions = versions
        self.requests = []
        self.runs = []

    def run(self, args, input=None, stdin=None, check=True, binary=False, **kwargs):
        args = [str(a) for a in args]
        self.runs.append((args, binary))
        if args[0] == "version":
            return subprocess.CompletedProcess(args, 0, self.versions + "\n", "")
        assert args == ["system", "dial-stdio"], args
        head = []
        method, path, query, body = read_api_request(_Recorder(stdin, head))
        at_eof = bool(select.select([stdin], [], [], 0)[0])
        self.requests.append((method, path, query, body, b"".join(head), not at_eof))
        return subprocess.CompletedProcess(args, 0, self.answer(method, path, query, body), b"")


class _Recorder:
    """The descriptor read as a file, every byte kept."""

    def __init__(self, fd, kept):
        self.fd, self.kept = fd, kept

    def read(self, n):
        import os
        data = os.read(self.fd, n)
        self.kept.append(data)
        return data


def engine(spec=SPEC, keeps_swap=True, chunked=True):
    """An engine holding one service, as `answer`."""
    state = {"ID": "svc123", "Version": {"Index": 41}, "Spec": json.loads(json.dumps(spec))}

    def answer(method, path, query, body):
        if method == "GET" and path == f"/services/{SERVICE}":
            return api_answer(200, state, chunked=chunked)
        if method == "POST" and path == "/services/svc123/update":
            if int(query["version"]) != state["Version"]["Index"]:
                return api_answer(500, {"message": "update out of sequence"})
            if not keeps_swap:
                body["TaskTemplate"]["Resources"].pop("SwapBytes", None)
            state["Spec"] = body
            state["Version"]["Index"] += 1
            return api_answer(200, {"Warnings": None}, chunked=False)
        return api_answer(404, {"message": f"service {path.split('/')[-1]} not found"})
    return answer, state


class TestSetServiceSwap(unittest.TestCase):

    def test_read_update_on_the_unversioned_path_with_the_inspected_index_then_read_back(self):
        answer, state = engine()
        docker = StubDocker(answer)
        dockermod.set_service_swap(docker, SERVICE, 0, 1)
        exchanges = [(m, p, q) for m, p, q, *_ in docker.requests]
        self.assertEqual(exchanges, [("GET", f"/services/{SERVICE}", {}),
                                     ("POST", "/services/svc123/update", {"version": "41"}),
                                     ("GET", f"/services/{SERVICE}", {})])
        sent = docker.requests[1][3]
        expected = json.loads(json.dumps(SPEC))
        expected["TaskTemplate"]["Resources"]["SwapBytes"] = 0
        expected["Mode"]["Replicated"]["Replicas"] = 1
        self.assertEqual(sent, expected)                        # nothing else changed
        self.assertEqual(state["Spec"]["TaskTemplate"]["Resources"]["SwapBytes"], 0)

    def test_the_request_is_one_http_1_1_exchange_with_connection_close(self):
        docker = StubDocker(engine()[0])
        dockermod.set_service_swap(docker, SERVICE, 0, 0)
        for method, path, query, body, head, still_open in docker.requests:
            text = head.decode(errors="replace")
            self.assertTrue(text.startswith(f"{method} {path}"), text[:40])
            self.assertIn("HTTP/1.1\r\n", text)
            self.assertIn("\r\nConnection: close\r\n", text)
            self.assertNotIn("X-Registry-Auth", text)
            self.assertNotRegex(path, r"^/v\d")                 # unversioned
            # the engine cancels a request whose client's input ends first (499)
            self.assertTrue(still_open, "dial-stdio's input closed before the answer")
        self.assertTrue(all(binary for args, binary in docker.runs))
        self.assertEqual(docker.requests[1][3]["Mode"]["Replicated"]["Replicas"], 0)

    def test_a_chunked_answer_over_2_kib_is_read_whole(self):
        answer, _ = engine(chunked=True)
        self.assertGreater(len(answer("GET", f"/services/{SERVICE}", {}, None)), 2048)
        self.assertIn(b"Transfer-Encoding: chunked", answer("GET", f"/services/{SERVICE}", {},
                                                            None))
        got = dockermod.engine_api(StubDocker(answer), "GET", f"/services/{SERVICE}")
        self.assertEqual(got["Spec"], SPEC)

    def test_an_error_answer_raises_docker_error_with_the_daemons_message(self):
        docker = StubDocker(engine()[0])
        with self.assertRaises(DockerError) as caught:
            dockermod.set_service_swap(docker, "g1_nowhere", 0, 1)
        self.assertEqual(caught.exception.returncode, 404)
        self.assertIn("service g1_nowhere not found", str(caught.exception))
        self.assertEqual(len(docker.requests), 1)               # nothing sent after

    def test_an_update_out_of_sequence_is_not_retried(self):
        answer, state = engine()

        def racing(method, path, query, body):
            if method == "POST":
                state["Version"]["Index"] += 1                  # another writer in between
            return answer(method, path, query, body)
        docker = StubDocker(racing)
        with self.assertRaisesRegex(DockerError, r"\(500\): update out of sequence"):
            dockermod.set_service_swap(docker, SERVICE, 0, 1)
        self.assertEqual([m for m, *_ in docker.requests], ["GET", "POST"])

    def test_a_read_back_without_swap_bytes_names_the_service_and_the_engine(self):
        docker = StubDocker(engine(keeps_swap=False)[0])
        with self.assertRaises(GmError) as caught:
            dockermod.set_service_swap(docker, SERVICE, 0, 1)
        self.assertNotIsInstance(caught.exception, DockerError)
        self.assertEqual(str(caught.exception),
                         f"service {SERVICE}: the engine ssh://gm@h1 (Docker Engine 29.9.1, "
                         "API 1.57) did not keep its swap at 0 (SwapBytes reads unset)")
        self.assertEqual([m for m, *_ in docker.requests], ["GET", "POST", "GET"])

    def test_no_answer_raises_docker_error(self):
        docker = StubDocker(lambda *a: b"")
        with self.assertRaisesRegex(DockerError, "docker system dial-stdio"):
            dockermod.engine_api(docker, "GET", "/services/x")

    def test_an_answer_that_is_not_http_is_a_gm_error(self):
        docker = StubDocker(lambda *a: b"ssh: connect to host h1 port 22: refused\n")
        with self.assertRaisesRegex(GmError, "does not read as HTTP"):
            dockermod.engine_api(docker, "GET", "/services/x")


class TestApiVersions(unittest.TestCase):

    def test_client_and_server_read_apart(self):
        docker = StubDocker(None, versions="29.10.0|1.57|28.5.2|1.51")
        self.assertEqual(dockermod.api_versions(docker),
                         {"client": ("29.10.0", "1.57"), "server": ("28.5.2", "1.51")})
        args, _ = docker.runs[0]
        self.assertEqual(args, ["version", "--format", dockermod.VERSIONS_FORMAT])

    def test_aligned_fields_are_trimmed(self):
        docker = StubDocker(None, versions="29.10.0   |1.57 |29.10.0|1.57")
        self.assertEqual(dockermod.api_versions(docker)["client"], ("29.10.0", "1.57"))

    def test_version_tuples_compare_numerically(self):
        t = dockermod.api_version_tuple
        self.assertLess(t("1.9"), t("1.52"))
        self.assertGreaterEqual(t("1.57"), t("1.52"))
        self.assertLess(t(""), t("1.52"))


if __name__ == "__main__":
    unittest.main()
