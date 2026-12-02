"""Per-font TOML configuration."""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

from .subset import compact_unicode_range, parse_unicode_range

_REPOSITORY = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_STYLES = {"normal", "italic"}


class ConfigError(ValueError):
    """Raised when font.toml is missing or inconsistent."""


@dataclass(frozen=True)
class Face:
    role: str
    source: str
    output: str
    weight: int
    style: str


@dataclass(frozen=True)
class FontConfig:
    directory: Path
    family: str
    upstream_family: str
    copyright: str
    repository: str
    source_path: str
    licence: str
    stylesheet: str
    specimen: str
    template: str
    max_face_bytes: int
    fixed_pitch: bool
    samples: tuple[str, ...]
    core: frozenset[int]
    margin: frozenset[int]
    features: tuple[str, ...]
    required_features: tuple[str, ...]
    faces: tuple[Face, ...]

    @property
    def codepoints(self) -> frozenset[int]:
        return self.core | self.margin

    @property
    def unicode_range(self) -> str:
        return compact_unicode_range(self.codepoints)

    @property
    def raw_dir(self) -> Path:
        return self.directory / "raw-fonts"

    @property
    def dist_dir(self) -> Path:
        return self.directory / "dist"

    @property
    def preview_dir(self) -> Path:
        return self.directory / "preview"

    @property
    def source_files(self) -> tuple[str, ...]:
        return tuple(face.source for face in self.faces) + (self.licence,)

    def __post_init__(self) -> None:
        for name in ("family", "upstream_family", "copyright"):
            if not getattr(self, name).strip():
                raise ConfigError(f"{name} must not be empty")
        if not _REPOSITORY.match(self.repository):
            raise ConfigError(f"repository must be owner/name: {self.repository!r}")
        if not self.source_path or self.source_path.startswith("/"):
            raise ConfigError(f"source.path must be relative: {self.source_path!r}")
        if ".." in Path(self.source_path).parts:
            raise ConfigError(f"source.path must stay inside the repository: {self.source_path!r}")
        for name in (
            "licence",
            "stylesheet",
            "specimen",
            "template",
            *(face.source for face in self.faces),
            *(face.output for face in self.faces),
        ):
            if Path(name).name != name:
                raise ConfigError(f"expected a bare filename, got {name!r}")
        if not self.faces:
            raise ConfigError("at least one face is required")
        if not self.core:
            raise ConfigError("subset.core must not be empty")
        if not self.samples:
            raise ConfigError("font.samples must not be empty")
        if self.max_face_bytes <= 0:
            raise ConfigError("max_face_bytes must be positive")
        if not self.features:
            raise ConfigError("subset.features must not be empty")
        if len(set(self.features)) != len(self.features):
            raise ConfigError("subset.features contains duplicates")
        if not self.required_features:
            raise ConfigError("subset.required_features must not be empty")
        if len(set(self.required_features)) != len(self.required_features):
            raise ConfigError("subset.required_features contains duplicates")
        missing = set(self.required_features) - set(self.features)
        if missing:
            raise ConfigError(
                f"required_features not listed in features: {', '.join(sorted(missing))}"
            )
        if len({face.role for face in self.faces}) != len(self.faces):
            raise ConfigError("face roles must be unique")
        if len({face.output for face in self.faces}) != len(self.faces):
            raise ConfigError("face outputs must be unique")
        for face in self.faces:
            if not 1 <= face.weight <= 1000:
                raise ConfigError(f"invalid weight for {face.role}: {face.weight}")
            if face.style not in _STYLES:
                raise ConfigError(f"invalid style for {face.role}: {face.style!r}")
            if Path(face.output).suffix != ".woff2":
                raise ConfigError(f"output must end in .woff2: {face.output!r}")


def load_config(directory: Path | str) -> FontConfig:
    """Read ``font.toml`` from a font directory and validate its invariants."""
    directory = Path(directory).resolve()
    config_path = directory / "font.toml"
    try:
        with config_path.open("rb") as stream:
            data = tomllib.load(stream)
    except FileNotFoundError as error:
        raise ConfigError(f"missing {config_path}") from error
    except tomllib.TOMLDecodeError as error:
        raise ConfigError(f"invalid TOML in {config_path}: {error}") from error

    font = _section(data, "font", config_path)
    source = _section(data, "source", config_path)
    subset = _section(data, "subset", config_path)
    raw_faces = data.get("faces", [])
    if not isinstance(raw_faces, list) or not raw_faces:
        raise ConfigError(f"{config_path}: [[faces]] must contain at least one face")

    faces = tuple(
        Face(
            role=_string(row, "role", config_path),
            source=_string(row, "source", config_path),
            output=_string(row, "output", config_path),
            weight=_integer(row, "weight", config_path),
            style=_string(row, "style", config_path),
        )
        for row in raw_faces
    )

    config = FontConfig(
        directory=directory,
        family=_string(font, "family", config_path),
        upstream_family=_string(font, "upstream_family", config_path),
        copyright=_string(font, "copyright", config_path),
        repository=_string(source, "repository", config_path),
        source_path=_string(source, "path", config_path),
        licence=_string(font, "licence", config_path),
        stylesheet=_string(font, "stylesheet", config_path),
        specimen=_string(font, "specimen", config_path),
        template=_string(font, "template", config_path),
        max_face_bytes=_integer(font, "max_face_bytes", config_path),
        fixed_pitch=_boolean(font, "fixed_pitch", config_path),
        samples=tuple(_strings(font, "samples", config_path)),
        core=_codepoints(subset, "core", config_path),
        margin=_codepoints(subset, "margin", config_path),
        features=tuple(_strings(subset, "features", config_path)),
        required_features=tuple(_strings(subset, "required_features", config_path)),
        faces=faces,
    )
    if not (directory / config.template).is_file():
        raise ConfigError(f"{config_path}: template not found: {config.template}")
    return config


def _section(data: dict, key: str, path: Path) -> dict:
    value = data.get(key)
    if not isinstance(value, dict):
        raise ConfigError(f"{path}: missing [{key}] section")
    return value


def _string(row: dict, key: str, path: Path) -> str:
    value = row.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{path}: {key} must be a non-empty string")
    return value.strip()


def _strings(row: dict, key: str, path: Path) -> list[str]:
    value = row.get(key)
    if not isinstance(value, list) or not value or not all(
        isinstance(item, str) and item for item in value
    ):
        raise ConfigError(f"{path}: {key} must be a non-empty list of strings")
    return value


def _integer(row: dict, key: str, path: Path) -> int:
    value = row.get(key)
    if not isinstance(value, int) or isinstance(value, bool):
        raise ConfigError(f"{path}: {key} must be an integer")
    return value


def _boolean(row: dict, key: str, path: Path) -> bool:
    value = row.get(key)
    if not isinstance(value, bool):
        raise ConfigError(f"{path}: {key} must be true or false")
    return value


def _codepoints(row: dict, key: str, path: Path) -> frozenset[int]:
    value = row.get(key)
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list) or not value or not all(
        isinstance(item, str) for item in value
    ):
        raise ConfigError(f"{path}: {key} must be a string or list of strings")
    try:
        return parse_unicode_range(",".join(value))
    except ValueError as error:
        raise ConfigError(f"{path}: invalid {key}: {error}") from error
