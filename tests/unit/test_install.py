import json

import pytest

from ac_track_exporter.track.install import InstallError, check_tracks_dir, install
from ac_track_exporter.track.package import MANIFEST_NAME


def make_package(root, slug="my_track"):
    pkg = root / "build" / slug
    pkg.mkdir(parents=True)
    (pkg / MANIFEST_NAME).write_text(json.dumps({"slug": slug}))
    (pkg / f"{slug}.kn5").write_bytes(b"sc6969")
    return pkg


@pytest.fixture
def ac(tmp_path):
    tracks = tmp_path / "AC" / "content" / "tracks"
    tracks.mkdir(parents=True)
    return tracks


def test_rejects_non_tracks_dir(tmp_path):
    with pytest.raises(InstallError, match="content/tracks"):
        check_tracks_dir(tmp_path)


def test_dry_run_changes_nothing(tmp_path, ac):
    pkg = make_package(tmp_path)
    plan = install(pkg, ac, tmp_path / "backups")
    assert not plan.executed and not (ac / "my_track").exists()
    assert plan.actions == [f"copy {pkg} -> {ac / 'my_track'}"]


def test_apply_installs(tmp_path, ac):
    pkg = make_package(tmp_path)
    plan = install(pkg, ac, tmp_path / "backups", dry_run=False)
    assert plan.executed and (ac / "my_track" / "my_track.kn5").read_bytes() == b"sc6969"
    assert not any(p.name.startswith(".") for p in ac.iterdir())


def test_refuses_foreign_existing_track(tmp_path, ac):
    pkg = make_package(tmp_path)
    (ac / "my_track").mkdir()
    (ac / "my_track" / "someone_else.kn5").write_bytes(b"x")
    with pytest.raises(InstallError, match="not installed by this tool"):
        install(pkg, ac, tmp_path / "backups", overwrite=True, dry_run=False)
    assert (ac / "my_track" / "someone_else.kn5").exists()


def test_overwrite_requires_confirmation_and_backs_up(tmp_path, ac):
    pkg = make_package(tmp_path)
    install(pkg, ac, tmp_path / "backups", dry_run=False)
    with pytest.raises(InstallError, match="overwrite"):
        install(pkg, ac, tmp_path / "backups", dry_run=False)
    plan = install(pkg, ac, tmp_path / "backups", overwrite=True, dry_run=False)
    assert plan.backup is not None and (plan.backup / MANIFEST_NAME).exists()
    assert (ac / "my_track" / MANIFEST_NAME).exists()


def test_backup_inside_tracks_refused(tmp_path, ac):
    pkg = make_package(tmp_path)
    with pytest.raises(InstallError, match="outside"):
        install(pkg, ac, ac / "bk")


def test_package_without_manifest_refused(tmp_path, ac):
    pkg = tmp_path / "x"
    pkg.mkdir()
    with pytest.raises(InstallError, match="no ac_track_exporter.json"):
        install(pkg, ac, tmp_path / "b")


def test_invalid_slug_refused(tmp_path, ac):
    pkg = make_package(tmp_path, slug="Bad Slug")
    with pytest.raises(InstallError, match="slug"):
        install(pkg, ac, tmp_path / "b")
