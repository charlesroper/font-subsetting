from pathlib import Path

import pytest

from font_subset.manifest import SourceError, ensure_sources


class _NoNetwork:
    def get(self, *args, **kwargs):
        raise AssertionError("pinned builds must not use the network")


def test_pinned_without_a_manifest_fails_before_network(tmp_path: Path) -> None:
    with pytest.raises(SourceError, match="run a normal build first"):
        ensure_sources(
            repository="google/fonts",
            source_path="ofl/iosevkacharonmono",
            filenames=("IosevkaCharonMono-Regular.ttf",),
            raw_dir=tmp_path,
            update=False,
            client=_NoNetwork(),
        )
