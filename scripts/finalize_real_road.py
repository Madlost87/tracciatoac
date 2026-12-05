"""Use a rendered preview in an owned generated package, refreshing its manifest."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--build', type=Path, required=True)
    args = parser.parse_args()
    build = args.build.resolve()
    summary = json.loads((build/'build-summary.local.json').read_text(encoding='utf-8'))
    root = build/summary['slug']
    manifest_path = root/'ac_track_exporter.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    if manifest.get('generator') != 'ac_track_exporter' or manifest.get('slug') != summary['slug']:
        raise ValueError('Refusing to edit a package without matching ownership')
    preview = build/'anteprima-arrivo.png'
    if not preview.is_file():
        raise FileNotFoundError('Render the current scene before finalizing')
    if preview.stat().st_mtime < (root/f"{summary['slug']}.kn5").stat().st_mtime:
        raise ValueError('Preview predates the KN5; render the current build first')
    shutil.copyfile(preview,root/'ui/preview.png')
    manifest['placeholders'] = [p for p in manifest['placeholders'] if p != 'ui/preview.png']
    for relative in manifest['files']:
        path = (root/relative).resolve()
        if not path.is_relative_to(root):
            raise ValueError('Invalid manifest path')
        manifest['files'][relative] = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest_path.write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print('Rendered preview installed in package; all manifest hashes refreshed.')


if __name__ == '__main__':
    main()
