import copy
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from sweet_suite_manifest import generate, inspect_installer, pe_metadata, validate_manifest


class SweetSuiteManifestTests(unittest.TestCase):
    def proof(self):
        return {'anonymousFullGet': True, 'record': {'version': '1.6.0', 'os': 'windows', 'arch': 'x64',
            'format': 'zip', 'url': 'https://description-shortener.great-americ-8514.chatgpt.site/download/Description-Shortener-V1.6.0-Windows-x64.zip', 'sha256': 'a'*64},
            'installed': {'appId': 'description-shortener', 'version': '1.6.0', 'os': 'windows', 'arch': 'x64'}}

    def test_requires_full_download_and_matching_installed_metadata(self):
        proof = self.proof()
        self.assertEqual(generate([proof])['downloads'][0]['version'], '1.6.0')
        for key, value in [('anonymousFullGet', False), ('installed', {**proof['installed'], 'version': '1.5.0'})]:
            broken = copy.deepcopy(proof); broken[key] = value
            with self.assertRaises(ValueError):
                generate([broken])
        with self.assertRaises(ValueError):
            generate([proof, proof])

    def test_rejects_chunks_pages_and_placeholder_versions(self):
        for key, value in [('url', 'https://github.com/MichaelBrandonFalk/description-shortener/releases/download/v1.6.0/head.bin'),
                           ('url', 'https://michaelbrandonfalk.github.io/description-shortener/'),
                           ('version', '0.0.0'), ('sha256', 'not-a-hash')]:
            manifest = generate([self.proof()]); manifest['downloads'][0][key] = value
            with self.assertRaises(ValueError):
                validate_manifest(manifest)

    def test_portable_marker_binds_actual_executable_version(self):
        exe = bytearray(256);exe[:2] = b'MZ';struct.pack_into('<I', exe, 0x3c, 64)
        exe[64:70] = b'PE\0\0\x64\x86'
        struct.pack_into('<6I', exe, 128, 0xfeef04bd, 0x10000, 0x10006, 0, 0x10006, 0)
        self.assertEqual(pe_metadata(exe), '1.6.0')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'portable.zip'
            with zipfile.ZipFile(path, 'w') as archive:
                archive.writestr('DescriptionShortener-win32-x64/DescriptionShortener.exe', exe)
                archive.writestr('DescriptionShortener-win32-x64/app-version.json', json.dumps({'appId':'description-shortener','version':'1.5.0'}))
            with self.assertRaisesRegex(ValueError, 'disagree'):
                inspect_installer(path, 'windows')
