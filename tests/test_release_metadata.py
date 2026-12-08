import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from release_metadata import canonical, legacy_version, sync_desktop_version, verify_marker, write_marker


class ReleaseMetadataTests(unittest.TestCase):
    def test_versions_and_legacy_os_metadata(self):
        self.assertEqual(canonical('1.6.0'), '1.6.0')
        self.assertEqual(legacy_version('1.5'), '1.5.0')
        for value in ['0.0.0', '1.5', '01.6.0', 'v1.6.0', '1.6.0\n', '', None]:
            with self.assertRaises(ValueError):
                canonical(value)

    def test_generated_desktop_fields_and_portable_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'VERSION').write_text('1.6.0\n')
            (root / 'desktop').mkdir()
            for name, data in [('package.json', {'name': 'description-shortener-desktop', 'version': '1.5.0'}),
                               ('package-lock.json', {'version': '1.5.0', 'packages': {'': {'version': '1.5.0'}}})]:
                (root / 'desktop' / name).write_text(json.dumps(data))
            sync_desktop_version(root)
            self.assertEqual(json.loads((root / 'desktop/package.json').read_text())['version'], '1.6.0')
            self.assertEqual(json.loads((root / 'desktop/package-lock.json').read_text())['packages']['']['version'], '1.6.0')
            write_marker(root, '1.6.0')
            verify_marker(root, '1.6.0')
            (root / 'app-version.json').write_text('{"appId":"wrong-app","version":"1.6.0"}')
            with self.assertRaises(ValueError):
                verify_marker(root, '1.6.0')
