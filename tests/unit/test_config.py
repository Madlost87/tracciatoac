import json

import pytest

from ac_track_exporter.core.config import ConfigError, ProjectConfig


def test_load_minimal(tmp_path):
    p = tmp_path / "ac_track.json"
    p.write_text(json.dumps({"schema_version": 1, "track": {"slug": "x", "name": "X", "tags": ["a"]}}))
    cfg = ProjectConfig.load(p)
    assert cfg.track.slug == "x" and cfg.track.tags == ("a",)


def test_custom_surface():
    cfg = ProjectConfig.from_dict(
        {"track": {"slug": "x", "name": "X"}, "surfaces": {"PINKTARMAC": {"friction": 0.9}}}
    )
    assert cfg.surfaces["PINKTARMAC"].friction == 0.9


@pytest.mark.parametrize(
    "data",
    [
        {"track": {"slug": "x"}},
        {"track": {"slug": "x", "name": "X", "lenght_m": 3}},
        {"track": {"slug": "x", "name": "X"}, "extra": 1},
        {"track": {"slug": "x", "name": "X"}, "surfaces": {"A": {"frction": 1}}},
        {"schema_version": 99, "track": {"slug": "x", "name": "X"}},
    ],
)
def test_invalid_configs_rejected(data):
    with pytest.raises(ConfigError):
        ProjectConfig.from_dict(data)


def test_fixture_file_loads():
    from pathlib import Path

    cfg = ProjectConfig.load(Path(__file__).parents[1] / "fixtures" / "ac_track.valid.json")
    assert cfg.track.slug == "fixture_ring"
    assert cfg.surfaces["GRVALID"].is_valid_track is True
    assert cfg.materials["mat_road"]["properties"]["ksDiffuse"] == 0.5
