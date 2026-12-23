"""The publishers `gmctl engine` asks for a version's releases (v1.4.1 capture
W2 §1.2): an APT repository, GitHub releases, and the end-of-life publisher.

It receives plain values, never a recipe or a range: the source, the entry of
`packages` that applies to each build argument, both with `{engine}` already
replaced, and the engine. What a request needs is `fetch(url)`, its bytes or
GmError, which the tests replace."""

import datetime
import gzip
import http.client
import json
import re
import urllib.error
import urllib.request
import zlib
from dataclasses import dataclass

from tools.gm.base import GmError

TIMEOUT = 30                        # seconds for one request
TRIES = 2
PAGE = 100                          # releases a page, the most GitHub gives
PAGES = 10
RELEASE_RE = re.compile(r"^\d+(\.\d+)*$")
SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")
RELEASE_TOKEN = "{release}"


class ReleaseNotThere(GmError):
    """The release asked for is not, or no longer, at the publisher."""


@dataclass(frozen=True)
class Resolved:
    """A version's exact release and the value of each build argument, "" for
    one it lacks."""
    release: str
    packages: dict


def fetch(url, open_url=urllib.request.urlopen):
    """The content of `url`; GmError when there is no answer, or a refusal."""
    request = urllib.request.Request(url, headers={"User-Agent": "gmctl"})
    problem = None
    for _ in range(TRIES):
        try:
            with open_url(request, timeout=TIMEOUT) as answer:
                return answer.read()
        except urllib.error.HTTPError as exc:
            if _too_many(exc):
                raise GmError(f"{url}: too many requests: the publisher refuses more for now "
                              "(GitHub allows 60 an hour); again later") from None
            problem = f"HTTP {exc.code}"
            if exc.code < 500:      # an answer: asking again gives the same
                break
        except (OSError, http.client.HTTPException) as exc:
            problem = f"no answer: {getattr(exc, 'reason', None) or exc or type(exc).__name__}"
    raise GmError(f"{url}: {problem}")


def _too_many(error):
    limited = error.headers is not None and (
        error.headers.get("X-RateLimit-Remaining") == "0" or error.headers.get("Retry-After"))
    return error.code == 429 or (error.code == 403 and bool(limited))


def release_key(release):
    """A dotted number, to compare: "8.4.9" < "8.4.13"."""
    return tuple(int(part) for part in release.split("."))


def _of_line(release, engine):
    """Whether a publisher's version is a release of `engine`: a dotted number,
    so no pre-release (`19~beta1`)."""
    return bool(RELEASE_RE.match(release)) and release.startswith(f"{engine}.")


# --- An APT repository -------------------------------------------------------

def upstream_version(version):
    """A Debian package version without its epoch and its Debian revision."""
    version = version.split(":", 1)[-1]
    return version.rpartition("-")[0] if "-" in version else version


def _debian_part_key(text):
    """One part of a version in Debian's order: letters and signs, then a
    number, in turn; `~` before everything, the end included, and letters
    before signs."""
    def order(char):
        return -1 if char == "~" else ord(char) if char.isalpha() else ord(char) + 256
    key = [(tuple(map(order, signs)) + (0,), int(digits or 0))
           for signs, digits in re.findall(r"(\D*)(\d*)", text)]
    while key and key[-1] == ((0,), 0):
        key.pop()
    return key + [((0,), 0)]


def debian_key(version):
    """A package version, to compare as `dpkg --compare-versions` does."""
    epoch, _, rest = version.rpartition(":")
    upstream = upstream_version(rest)
    return (int(epoch or 0), _debian_part_key(upstream),
            _debian_part_key(rest[len(upstream) + 1:]))


class _Apt:
    """One component of an APT repository, by its index of packages."""

    def __init__(self, source, fetch):
        self.url = (f"{source['url'].rstrip('/')}/dists/{source['suite']}/{source['component']}"
                    "/binary-amd64/Packages.gz")
        self.fetch = fetch
        self.index = None           # package -> its versions, once read

    def _versions(self, arg, entry):
        if self.index is None:
            self.index = self._read()
        found = self.index.get(entry["name"])
        if found and "version" in entry:
            found = [v for v in found if upstream_version(v) == entry["version"]]
        if not found:
            wanted = f"{entry['name']} {entry['version']}" if "version" in entry else entry["name"]
            raise GmError(f"{arg}: no package {wanted} in {self.url}")
        return found

    def _read(self):
        try:
            text = gzip.decompress(self.fetch(self.url)).decode("utf-8")
        except (OSError, EOFError, zlib.error, UnicodeDecodeError) as exc:
            raise GmError(f"{self.url}: not an index of packages: {exc}") from None
        index, name = {}, None
        for line in text.splitlines():
            key, _, value = line.partition(":")
            if key == "Package":
                name = value.strip()
            elif key == "Version" and name:
                index.setdefault(name, []).append(value.strip())
        return index

    def releases(self, arg, entry, engine):
        """The releases of `engine` this package has."""
        return {r for r in map(upstream_version, self._versions(arg, entry))
                if _of_line(r, engine)}

    def value(self, arg, entry, release, is_release):
        """The package version `arg` takes: the newest build of the release
        for the release's own argument, the newest one for another."""
        versions = self._versions(arg, entry)
        if is_release:
            versions = [v for v in versions if upstream_version(v) == release]
        return max(versions, key=debian_key)


# --- GitHub releases ---------------------------------------------------------

class _GitHub:
    """The releases of one repository, drafts and pre-releases left out."""

    def __init__(self, source, fetch):
        self.repo = source["repo"]
        self.url = f"https://api.github.com/repos/{self.repo}/releases?per_page={PAGE}"
        self.fetch = fetch
        self.found = None           # release -> its assets by name, once read

    def _read(self):
        found = {}
        for page in range(1, PAGES + 1):
            url = f"{self.url}&page={page}"
            try:
                listed = json.loads(self.fetch(url))
                for item in listed:
                    if not (item["draft"] or item["prerelease"]):
                        found.setdefault(item["tag_name"].removeprefix("v"),
                                         {asset["name"]: asset for asset in item["assets"]})
            except (ValueError, KeyError, TypeError, AttributeError) as exc:
                raise GmError(f"{url}: not a list of releases: {exc!r}") from None
            if len(listed) < PAGE:
                break
        return found

    def releases(self, arg, entry, engine):
        """The releases of `engine` this repository has."""
        if self.found is None:
            self.found = self._read()
        return {release for release in self.found if _of_line(release, engine)}

    def value(self, arg, entry, release, is_release):
        """What `arg` takes: the release, or a file's checksum."""
        if entry["take"] == "version":
            return release
        return self._checksum(arg, entry["asset"].replace(RELEASE_TOKEN, release), release)

    def _checksum(self, arg, name, release):
        """The SHA-256 of asset `name`: the release's checksum file and the
        digest GitHub gives, which must agree; one alone when the other is
        missing."""
        assets = self.found[release]
        where = f"release {release} of {self.repo}"
        if name not in assets:
            raise GmError(f"{arg}: no asset {name} in {where}")
        kind, _, digest = str(assets[name].get("digest") or "").partition(":")
        digest = digest.lower() if kind == "sha256" else ""
        files = [n for n in assets if n == f"{name}.sha256"
                 or re.search("sha256sums|checksums", n, re.IGNORECASE)]
        listed = {self._listed(assets[n], name) for n in files} - {None}
        if files and not listed:
            raise GmError(f"{arg}: {', '.join(files)} of {where} gives no SHA-256 for {name}")
        sums = listed | ({digest} if digest else set())
        if not sums:
            raise GmError(f"{arg}: {where} gives no SHA-256 for {name}")
        if len(sums) > 1:
            raise GmError(f"{arg}: {where} gives different SHA-256 for {name}: "
                          f"{', '.join(sorted(sums))}")
        return sums.pop()

    def _listed(self, asset, name):
        """The SHA-256 a checksum file gives for asset `name`, or None: a line
        `<sum>  <name>`, or the sum alone in the file named after it."""
        text = self.fetch(asset["browser_download_url"]).decode("utf-8", errors="replace")
        for line in text.splitlines():
            words = line.split()
            if words and SHA256_RE.match(words[0]) and (
                    words[1:] and words[1].lstrip("*").removeprefix("./") == name
                    or not words[1:] and asset["name"] == f"{name}.sha256"):
                return words[0].lower()
        return None


KINDS = {"apt": _Apt, "github": _GitHub}    # a source's `type` -> how it is asked


# --- What the command asks ---------------------------------------------------

def _releases(kind, arg, entry, engine):
    if entry is None:
        raise GmError(f"{arg}: no entry for {engine}, and it gives the release")
    found = sorted(kind.releases(arg, entry, engine), key=release_key, reverse=True)
    if not found:
        raise GmError(f"{arg}: no release of {engine} at {kind.url}")
    return found


def resolve(source, entries, engine, release_arg, wanted=None, fetch=fetch):
    """The newest release of `engine` at `source`, or the one `wanted`, and
    each argument's value: `entries`, build argument to its entry of
    `packages`, None for one this version lacks; `release_arg`, the one whose
    version is the release."""
    kind = KINDS[source["type"]](source, fetch)
    found = _releases(kind, release_arg, entries[release_arg], engine)
    if wanted is not None and wanted not in found:
        raise ReleaseNotThere(f"release {wanted} is not at {kind.url}; of {engine}, it has "
                              f"{', '.join(found)}")
    release = wanted or found[0]
    return Resolved(release, {
        arg: "" if entry is None else kind.value(arg, entry, release, arg == release_arg)
        for arg, entry in entries.items()})


def newest(source, entry, engine, release_arg, fetch=fetch):
    """The newest release of `engine` at `source`, `entry` the one of its
    argument `release_arg`."""
    return _releases(KINDS[source["type"]](source, fetch), release_arg, entry, engine)[0]


def end_of_life(product, engine, fetch=fetch):
    """`(date, None)`, or `(None, why it is unknown)`: never a failure."""
    if product is None:
        return None, "the recipe names no end-of-life publisher's product"
    url = f"https://endoflife.date/api/{product}/{engine}.json"
    try:
        stated = json.loads(fetch(url))["eol"]
        return datetime.date.fromisoformat(stated), None
    except GmError as exc:
        return None, str(exc)
    except (ValueError, KeyError, TypeError):
        return None, f"{url} gives no date"
