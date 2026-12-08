#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
version=$(.venv/bin/python -c 'import sys; sys.path.insert(0, "scripts"); from release_metadata import release_version; print(release_version())')
archive="downloads/Description-Shortener-V${version}-Apple-Silicon.zip"
test -f "$archive"
test -z "$(git status --porcelain)" || { echo 'Commit source changes before releasing.' >&2; exit 1; }
if git rev-parse "v${version}" >/dev/null 2>&1; then echo 'Version tag already exists. Bump VERSION.' >&2; exit 1; fi
.venv/bin/python -m unittest discover -s tests
codesign --verify --deep --strict "dist/Description Shortener V${version}.app"
git tag -a "v${version}" -m "Release Description Shortener V${version}"
git push origin HEAD "v${version}"
.venv/bin/python - <<'PYCODE'
import json
from pathlib import Path
m=json.loads(Path('build/release.json').read_text())
m['platform']='Apple-Silicon'
Path(f"downloads/Description-Shortener-V{m['version']}-Apple-Silicon-release.json").write_text(json.dumps(m,indent=2)+'\n')
PYCODE
gh release create "v${version}" "downloads/Description-Shortener-V${version}-zip-head.bin" "downloads/Description-Shortener-V${version}-zip-tail.bin" "downloads/SHA256-V${version}.txt" "downloads/Description-Shortener-V${version}-Apple-Silicon-release.json" --verify-tag --title "Description Shortener V${version}" --notes-file docs/release_notes.md
