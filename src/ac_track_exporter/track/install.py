"""Safe installation of a built package into ``<AC>/content/tracks``.

Rules (docs/requirements.md §Install, docs/decisions/0001):

* destination must be an existing directory named ``tracks`` whose parent is
  ``content`` (case-insensitive, for Windows);
* the slug must match :data:`package.SLUG_RE`;
* an existing folder WITHOUT our manifest is never touched;
* an existing folder WITH our manifest for the same slug is replaced only when
  ``overwrite=True``, after a backup OUTSIDE ``content/tracks`` (a backup
  inside it would show up in the game as an extra track);
* ``dry_run=True`` is the default: nothing is changed, the plan is returned.
"""

from __future__ import annotations

import json
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path

from .package import MANIFEST_NAME, is_valid_slug


class InstallError(RuntimeError):
    pass


@dataclass
class InstallPlan:
    source: Path
    target: Path
    backup: Path | None
    actions: list[str] = field(default_factory=list)
    executed: bool = False


def check_tracks_dir(tracks_dir: Path) -> Path:
    """Resolve and verify that ``tracks_dir`` really is ``.../content/tracks``."""
    resolved = tracks_dir.expanduser().resolve()
    if not resolved.is_dir():
        raise InstallError(f"{resolved} is not an existing directory")
    if resolved.name.lower() != "tracks" or resolved.parent.name.lower() != "content":
        raise InstallError(f"{resolved} is not a '<AC>/content/tracks' directory")
    if len(resolved.parts) < 4:
        raise InstallError(f"{resolved} is suspiciously close to the filesystem root")
    return resolved


def _read_manifest(folder: Path) -> dict[str, object] | None:
    path = folder / MANIFEST_NAME
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise InstallError(f"unreadable manifest in {folder}: {exc}") from exc
    return data if isinstance(data, dict) else None


def plan_install(
    package_dir: Path,
    tracks_dir: Path,
    backup_dir: Path,
    overwrite: bool = False,
) -> InstallPlan:
    source = package_dir.resolve()
    manifest = _read_manifest(source)
    if manifest is None:
        raise InstallError(f"{source} has no {MANIFEST_NAME}; build it with this tool first")
    slug = source.name
    if not is_valid_slug(slug) or manifest.get("slug") != slug:
        raise InstallError(f"package folder name '{slug}' is not a valid slug matching the manifest")
    tracks = check_tracks_dir(tracks_dir)
    target = tracks / slug
    backup_root = backup_dir.expanduser().resolve()
    if backup_root == tracks or tracks in backup_root.parents:
        raise InstallError("backup directory must be outside content/tracks")

    plan = InstallPlan(source=source, target=target, backup=None)
    if target.exists():
        existing = _read_manifest(target)
        if existing is None or existing.get("slug") != slug:
            raise InstallError(f"{target} exists and was not installed by this tool; refusing")
        if not overwrite:
            raise InstallError(f"{target} exists; re-run with overwrite confirmation")
        stamp = time.strftime("%Y%m%d-%H%M%S")
        plan.backup = backup_root / f"{slug}-{stamp}"
        plan.actions.append(f"move {target} -> {plan.backup}")
    plan.actions.append(f"copy {source} -> {target}")
    return plan


def execute_install(plan: InstallPlan) -> InstallPlan:
    staging = plan.target.parent / f".{plan.target.name}.installing"
    if staging.exists():
        raise InstallError(f"leftover staging folder {staging}; remove it manually")
    shutil.copytree(plan.source, staging)
    moved = False
    try:
        if plan.backup is not None:
            plan.backup.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(plan.target), str(plan.backup))
            moved = True
        staging.rename(plan.target)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        if moved and plan.backup is not None and not plan.target.exists():
            shutil.move(str(plan.backup), str(plan.target))  # restore previous install
        raise
    plan.executed = True
    return plan


def install(
    package_dir: Path,
    tracks_dir: Path,
    backup_dir: Path,
    overwrite: bool = False,
    dry_run: bool = True,
) -> InstallPlan:
    plan = plan_install(package_dir, tracks_dir, backup_dir, overwrite)
    if dry_run:
        return plan
    return execute_install(plan)
