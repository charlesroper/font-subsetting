"""Pinned upstream downloads and SOURCE.json provenance."""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

import httpx

from .subset import atomic_write_bytes

MANIFEST_NAME = "SOURCE.json"
_FONT_SIGNATURES = {b"\x00\x01\x00\x00", b"OTTO", b"true", b"typ1"}


class SourceError(RuntimeError):
    """Raised when upstream provenance cannot be resolved or downloaded."""


def latest_commit(
    repository: str, source_path: str, client: httpx.Client
) -> tuple[str, str | None]:
    """Return the newest commit that touched ``source_path``."""
    response = client.get(
        f"https://api.github.com/repos/{repository}/commits",
        params={"path": source_path, "per_page": 1},
        headers=_api_headers(),
    )
    try:
        response.raise_for_status()
    except httpx.HTTPError as error:
        raise SourceError(f"could not query {repository}: {error}") from error
    try:
        commits = response.json()
    except ValueError as error:
        raise SourceError(f"{repository} returned invalid JSON") from error
    if not isinstance(commits, list) or not commits:
        raise SourceError(f"no commits found for {repository}/{source_path}")
    commit = commits[0]
    return commit["sha"], commit.get("commit", {}).get("committer", {}).get("date")


def ensure_sources(
    *,
    repository: str,
    source_path: str,
    filenames: tuple[str, ...],
    raw_dir: Path,
    update: bool,
    client: httpx.Client,
) -> dict:
    """Return a manifest whose files exist and match their recorded hashes.

    ``update=True`` checks the newest commit touching ``source_path`` and
    downloads it. ``update=False`` stays on the manifest commit and only
    restores missing or corrupt files.
    """
    raw_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = raw_dir / MANIFEST_NAME
    cached = load_manifest(manifest_path)
    if not _matches_source(cached, repository, source_path):
        cached = {}

    pinned = cached.get("commit")
    if update:
        try:
            commit, commit_date = latest_commit(repository, source_path, client)
        except (SourceError, httpx.HTTPError) as error:
            if pinned and _cache_is_valid(cached, filenames, raw_dir):
                print(f"warning: could not check upstream ({error}); using cache")
                return cached
            raise SourceError(
                f"could not check upstream and no complete cache exists: {error}"
            ) from error

        if pinned == commit and _cache_is_valid(cached, filenames, raw_dir):
            print(f"Using cached {repository} @ {commit[:7]}")
            return cached
        print(f"Downloading {repository} @ {commit[:7]} from {source_path}")
        return _download_all(
            repository,
            source_path,
            commit,
            commit_date,
            filenames,
            raw_dir,
            manifest_path,
            client,
        )

    if not pinned:
        try:
            commit, commit_date = latest_commit(repository, source_path, client)
        except (SourceError, httpx.HTTPError) as error:
            raise SourceError(f"no pinned commit and could not resolve one: {error}") from error
        print(f"No pin recorded; downloading {repository} @ {commit[:7]}")
        return _download_all(
            repository,
            source_path,
            commit,
            commit_date,
            filenames,
            raw_dir,
            manifest_path,
            client,
        )

    if _cache_is_valid(cached, filenames, raw_dir):
        print(f"Using pinned {repository} @ {pinned[:7]}")
        return cached
    print(f"Restoring pinned {repository} @ {pinned[:7]}")
    return _download_all(
        repository,
        source_path,
        pinned,
        cached.get("commit_date"),
        filenames,
        raw_dir,
        manifest_path,
        client,
    )


def check_for_update(
    *, repository: str, source_path: str, raw_dir: Path, client: httpx.Client
) -> tuple[dict, str, str | None]:
    """Return the cached manifest and the newest upstream commit."""
    cached = load_manifest(raw_dir / MANIFEST_NAME)
    if not _matches_source(cached, repository, source_path):
        cached = {}
    commit, commit_date = latest_commit(repository, source_path, client)
    return cached, commit, commit_date


def load_manifest(path: Path) -> dict:
    """Read the provenance file, tolerating a missing or corrupt one."""
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


def _matches_source(cached: dict, repository: str, source_path: str) -> bool:
    return (
        cached.get("repository") == repository
        and cached.get("path") == source_path
    )


def _cache_is_valid(cached: dict, filenames: tuple[str, ...], raw_dir: Path) -> bool:
    files = cached.get("files")
    if not isinstance(files, dict) or not cached.get("commit"):
        return False
    for name in filenames:
        metadata = files.get(name)
        path = raw_dir / name
        if not isinstance(metadata, dict) or not path.is_file():
            return False
        if metadata.get("sha256") != _sha256(path):
            return False
        if metadata.get("bytes") != path.stat().st_size:
            return False
    return True


def _download_all(
    repository: str,
    source_path: str,
    commit: str,
    commit_date: str | None,
    filenames: tuple[str, ...],
    raw_dir: Path,
    manifest_path: Path,
    client: httpx.Client,
) -> dict:
    files: dict[str, dict] = {}
    for name in filenames:
        url = _raw_url(repository, commit, source_path, name)
        response = client.get(url)
        try:
            response.raise_for_status()
        except httpx.HTTPError as error:
            raise SourceError(f"could not download {url}: {error}") from error
        data = response.content
        if name.lower().endswith(".ttf"):
            if len(data) < 1024 or data[:4] not in _FONT_SIGNATURES:
                raise SourceError(f"downloaded file is not a TrueType/OpenType font: {url}")
        if not data:
            raise SourceError(f"downloaded an empty file: {url}")
        destination = raw_dir / name
        atomic_write_bytes(destination, data)
        files[name] = {"sha256": _sha256(destination), "bytes": len(data)}
        print(f"  fetched {name} ({len(data):,} bytes)")

    manifest = {
        "repository": repository,
        "path": source_path,
        "commit": commit,
        "commit_date": commit_date,
        "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "files": files,
    }
    atomic_write_bytes(
        manifest_path,
        (json.dumps(manifest, indent=2) + "\n").encode("utf-8"),
    )
    return manifest


def _raw_url(repository: str, commit: str, source_path: str, filename: str) -> str:
    path = "/".join(quote(part) for part in source_path.split("/"))
    return f"https://raw.githubusercontent.com/{repository}/{commit}/{path}/{quote(filename)}"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _api_headers() -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "font-subset/0.1",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers
