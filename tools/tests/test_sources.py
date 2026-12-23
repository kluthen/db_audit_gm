"""The publishers `gmctl engine` asks (v1.4.1 capture W2 §1.2), on recorded
answers (fixtures/publisher-indexes/): no request leaves the machine."""

import copy
import datetime
import email.message
import gzip
import io
import itertools
import json
import unittest
import urllib.error

from tools.gm import sources
from tools.gm.base import GmError
from tools.tests import FIXTURES

INDEXES = FIXTURES / "publisher-indexes"
PG_URL = "https://apt.postgresql.org/pub/repos/apt"
PG = {"type": "apt", "url": PG_URL, "suite": "trixie-pgdg", "component": "main"}
PG_INDEX = f"{PG_URL}/dists/trixie-pgdg/main/binary-amd64/Packages.gz"
MYSQL = {"type": "apt", "url": "https://repo.mysql.com/apt/debian/", "suite": "trixie",
         "component": "mysql-8.4-lts"}
MYSQL_INDEX = ("https://repo.mysql.com/apt/debian/dists/trixie/mysql-8.4-lts/binary-amd64/"
               "Packages.gz")
REPO = "prometheus-community/postgres_exporter"
EXPORTER = {"type": "github", "repo": REPO}
RELEASES = f"https://api.github.com/repos/{REPO}/releases?per_page=100&page=1"
DOWNLOAD = f"https://github.com/{REPO}/releases/download"
ASSET = "postgres_exporter-{release}.linux-amd64.tar.gz"
EXPORTER_ENTRIES = {"VERSION": {"take": "version"}, "SHA256": {"take": "sha256", "asset": ASSET}}
SUM_0211 = "02f316da4e9e409749d6f3b25102d3561cb408023110f3653f6514548926ff0c"


def index(name):
    return gzip.compress((INDEXES / f"{name}.Packages").read_bytes())


def publishers(**changed):
    """`fetch` on the recorded answers; an unknown address has no answer."""
    answers = {
        PG_INDEX: index("postgresql"), MYSQL_INDEX: index("mysql-8.4"),
        RELEASES: (INDEXES / "exporter-releases.json").read_bytes(),
        **{f"{DOWNLOAD}/v{release}/sha256sums.txt":
           (INDEXES / f"exporter-{release}-sha256sums.txt").read_bytes()
           for release in ("0.21.1", "0.20.1")},
        "https://endoflife.date/api/postgresql/15.json": b'{"eol": "2027-11-11"}',
        "https://endoflife.date/api/postgresql/13.json": b'{"eol": "2025-11-13"}',
        **changed.get("answers", {})}

    def fetch(url):
        if url not in answers:
            raise GmError(f"{url}: HTTP 404")
        return answers[url]
    return fetch


class DebianOrderTest(unittest.TestCase):

    def test_the_order_of_dpkg(self):
        ordered = ["1.0~beta1~svn1-1", "1.0~beta1-1", "1.0-1", "1.0-1.1", "1.0-2", "1.0-10",
                   "1.0a-1", "1.0+b-1", "1.0.1-1", "1.9-1", "1.10-1", "1:0.1-1"]
        for low, high in itertools.combinations(ordered, 2):
            with self.subTest(low=low, high=high):
                self.assertLess(sources.debian_key(low), sources.debian_key(high))

    def test_equal_versions(self):
        for a, b in (("1.0", "1.0-0"), ("0:1.0-1", "1.0-1"), ("1.00-1", "1.0-1")):
            self.assertEqual(sources.debian_key(a), sources.debian_key(b))

    def test_the_upstream_version(self):
        for version, upstream in (("15.20-1.pgdg13+1", "15.20"), ("1:8.4.13-1debian13", "8.4.13"),
                                  ("2.1-rc1-3", "2.1-rc1"), ("7.0", "7.0")):
            self.assertEqual(sources.upstream_version(version), upstream)


class AptTest(unittest.TestCase):
    ENTRIES = {"SERVER": {"name": "postgresql-15"}, "CLUU": {"name": "pgcluu", "version": "4.0"},
               "NONE": None}

    def resolve(self, entries=None, engine="15", wanted=None, source=PG, **changed):
        return sources.resolve(source, entries or self.ENTRIES, engine,
                               next(iter(entries or self.ENTRIES)), wanted, publishers(**changed))

    def test_the_newest_release(self):
        found = self.resolve()
        self.assertEqual(found.release, "15.20")
        self.assertEqual(found.packages, {"SERVER": "15.20-1.pgdg13+1",
                                          "CLUU": "4.0-2.pgdg130+1", "NONE": ""})
        self.assertEqual(self.resolve({"S": {"name": "postgresql-15"}, "C": {"name": "pgcluu"}})
                         .packages["C"], "5.0-1.pgdg13+1")

    def test_the_newest_build_of_a_release(self):
        found = self.resolve({"S": {"name": "postgresql-13"}}, "13")
        self.assertEqual((found.release, found.packages["S"]), ("13.23", "13.23-2.pgdg13+2"))

    def test_mysql_needs_no_code(self):
        found = self.resolve({"S": {"name": "mysql-community-server"}}, "8.4", source=MYSQL)
        self.assertEqual((found.release, found.packages["S"]),
                         ("8.4.13.1", "8.4.13.1-1debian13"))

    def test_the_release_asked_for(self):
        found = self.resolve(wanted="15.19")
        self.assertEqual((found.release, found.packages["SERVER"]),
                         ("15.19", "15.19-1.pgdg13+2"))
        with self.assertRaisesRegex(sources.ReleaseNotThere,
                                    r"^release 15\.17 is not at .*Packages\.gz; of 15, it has "
                                    r"15\.20, 15\.19, 15\.18$"):
            self.resolve(wanted="15.17")

    def test_a_missing_package_is_named_with_its_argument(self):
        for entry, text in (({"name": "nope"}, "CLUU: no package nope in"),
                            ({"name": "pgcluu", "version": "3.9"},
                             "CLUU: no package pgcluu 3.9 in")):
            with self.assertRaisesRegex(GmError, text):
                self.resolve({"SERVER": {"name": "postgresql-15"}, "CLUU": entry})

    def test_a_pre_release_is_no_release(self):
        text = "Package: postgresql-20\nVersion: 20~beta1-1.pgdg13+1\n"
        answers = {PG_INDEX: gzip.compress(text.encode())}
        with self.assertRaisesRegex(GmError, "S: no release of 20 at"):
            self.resolve({"S": {"name": "postgresql-20"}}, "20", answers=answers)
        answers = {PG_INDEX: gzip.compress(f"{text}\n{text.replace('20~beta1', '20.0')}".encode())}
        self.assertEqual(self.resolve({"S": {"name": "postgresql-20"}}, "20", answers=answers)
                         .release, "20.0")

    def test_releases_are_compared_as_numbers(self):
        text = "\n\n".join(f"Package: db\nVersion: 8.4.{n}-1" for n in (9, 13, 10))
        self.assertEqual(self.resolve({"S": {"name": "db"}}, "8.4",
                                      answers={PG_INDEX: gzip.compress(text.encode())}).release,
                         "8.4.13")

    def test_an_index_that_is_none(self):
        for content in (b"<html>", gzip.compress(b"x" * 99)[:20]):
            with self.assertRaisesRegex(GmError, "Packages.gz: not an index of packages"):
                self.resolve(answers={PG_INDEX: content})


class GitHubTest(unittest.TestCase):

    def setUp(self):
        self.releases = json.loads((INDEXES / "exporter-releases.json").read_text())

    def resolve(self, engine="0.21", wanted=None, answers=None):
        answers = {RELEASES: json.dumps(self.releases).encode(), **(answers or {})}
        return sources.resolve(EXPORTER, EXPORTER_ENTRIES, engine, "VERSION", wanted,
                               publishers(answers=answers))

    def test_the_newest_release_and_its_checksum(self):
        found = self.resolve()
        self.assertEqual((found.release, found.packages),
                         ("0.21.1", {"VERSION": "0.21.1", "SHA256": SUM_0211}))
        self.assertEqual(self.resolve("0.20").release, "0.20.1")

    def test_the_highest_number_not_the_latest_published(self):
        self.releases.reverse()
        self.assertEqual(self.resolve().release, "0.21.1")

    def test_drafts_and_pre_releases_are_left_out(self):
        self.releases[0]["draft"] = True
        self.assertEqual(self.resolve(answers=self.digest_only(1)).release, "0.21.0")
        self.releases[1]["prerelease"] = True
        with self.assertRaisesRegex(GmError, "VERSION: no release of 0.21 at"):
            self.resolve()

    def digest_only(self, i):
        self.releases[i]["assets"] = self.releases[i]["assets"][:1]
        return {}

    def test_the_digest_serves_alone(self):
        self.digest_only(0)
        self.assertEqual(self.resolve().packages["SHA256"], SUM_0211)

    def test_the_checksum_file_serves_alone(self):
        for asset in self.releases[0]["assets"]:
            asset["digest"] = None
        self.assertEqual(self.resolve().packages["SHA256"], SUM_0211)

    def test_a_file_named_after_the_asset(self):
        asset, sums = self.releases[0]["assets"]
        asset["digest"] = None
        url = sums["browser_download_url"] = f"{DOWNLOAD}/one"
        sums["name"] = asset["name"] + ".sha256"
        self.assertEqual(self.resolve(answers={url: b"A" * 64 + b"\n"}).packages["SHA256"],
                         "a" * 64)

    def test_two_that_differ(self):
        self.releases[0]["assets"][0]["digest"] = "sha256:" + "0" * 64
        with self.assertRaisesRegex(GmError, "SHA256: release 0.21.1 of .* gives different"):
            self.resolve()

    def test_none_at_all(self):
        self.digest_only(0)
        self.releases[0]["assets"][0]["digest"] = None
        with self.assertRaisesRegex(GmError, "SHA256: release 0.21.1 of .* gives no SHA-256"):
            self.resolve()

    def test_a_checksum_file_that_does_not_name_the_asset(self):
        url = self.releases[0]["assets"][1]["browser_download_url"]
        with self.assertRaisesRegex(GmError, "sha256sums.txt of .* gives no SHA-256 for"):
            self.resolve(answers={url: b"0" * 64 + b"  other.tar.gz\n"})

    def test_a_missing_asset(self):
        self.releases[0]["assets"].pop(0)
        with self.assertRaisesRegex(GmError, r"SHA256: no asset postgres_exporter-0\.21\.1\."
                                             r"linux-amd64\.tar\.gz in release 0\.21\.1"):
            self.resolve()

    def test_a_release_asked_for(self):
        self.digest_only(1)
        self.assertEqual(self.resolve(wanted="0.21.0").release, "0.21.0")
        with self.assertRaisesRegex(sources.ReleaseNotThere, "it has 0.21.1, 0.21.0"):
            self.resolve(wanted="0.21.7")

    def test_pages_until_one_is_not_full(self):
        def release(n):
            return {**copy.deepcopy(self.releases[-1]), "tag_name": f"v0.1.{n}"}
        first = [release(n) for n in range(100)]
        answers = {RELEASES: json.dumps(first).encode(),
                   RELEASES[:-1] + "2": json.dumps(self.releases).encode()}
        self.assertEqual(self.resolve(answers=answers).release, "0.21.1")

    def test_an_answer_that_is_no_list_of_releases(self):
        for content in (b'{"message": "no"}', b"<html>", b"[{}]"):
            with self.assertRaisesRegex(GmError, "page=1: not a list of releases"):
                self.resolve(answers={RELEASES: content})


class EndOfLifeTest(unittest.TestCase):

    def test_a_date(self):
        self.assertEqual(sources.end_of_life("postgresql", "15", publishers()),
                         (datetime.date(2027, 11, 11), None))

    def test_unknown_is_never_a_failure(self):
        url = "https://endoflife.date/api/tool/1.json"
        for product, content in ((None, b""), ("other", b""), ("tool", b'{"eol": false}'),
                                 ("tool", b'{"eol": true}'), ("tool", b"{}"), ("tool", b"[]"),
                                 ("tool", b"<html>"), ("tool", b'{"eol": "soon"}')):
            with self.subTest(product=product, content=content):
                date, why = sources.end_of_life(product, "1",
                                                publishers(answers={url: content}))
                self.assertIsNone(date)
                self.assertTrue(why)


class FetchTest(unittest.TestCase):

    def fetch(self, *outcomes):
        """What fetch gives on these outcomes, one a request, and how many it
        asked."""
        asked = []

        def open_url(request, timeout):
            asked.append((request.full_url, timeout))
            outcome = outcomes[len(asked) - 1]
            if isinstance(outcome, Exception):
                raise outcome
            return io.BytesIO(outcome)
        try:
            return sources.fetch("https://example.invalid/x", open_url), len(asked)
        except GmError as exc:
            return str(exc), len(asked)

    def error(self, code, **headers):
        message = email.message.Message()
        for name, value in headers.items():
            message[name.replace("_", "-")] = value
        return urllib.error.HTTPError("https://example.invalid/x", code, "no", message, None)

    def test_tried_twice(self):
        down = urllib.error.URLError("refused")
        self.assertEqual(self.fetch(b"a"), (b"a", 1))
        self.assertEqual(self.fetch(down, b"a"), (b"a", 2))
        self.assertEqual(self.fetch(self.error(503), b"a"), (b"a", 2))
        self.assertEqual(self.fetch(down, down),
                         ("https://example.invalid/x: no answer: refused", 2))
        self.assertEqual(self.fetch(TimeoutError("timed out"), TimeoutError("timed out"))[0],
                         "https://example.invalid/x: no answer: timed out")

    def test_an_answer_is_not_asked_again(self):
        self.assertEqual(self.fetch(self.error(404)), ("https://example.invalid/x: HTTP 404", 1))
        self.assertEqual(self.fetch(self.error(403)), ("https://example.invalid/x: HTTP 403", 1))

    def test_too_many_requests_are_said_as_such(self):
        for error in (self.error(403, X_RateLimit_Remaining="0"), self.error(429),
                      self.error(403, Retry_After="60")):
            text, asked = self.fetch(error)
            self.assertIn("too many requests", text)
            self.assertEqual(asked, 1)


if __name__ == "__main__":
    unittest.main()
