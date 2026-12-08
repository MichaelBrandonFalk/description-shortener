"""Canonical release versions and installed identity checks. No updater or registry writes."""
import json
import plistlib
import re
import struct
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP_ID = 'description-shortener'
NAME = 'Description Shortener'
BUNDLE_ID = 'com.michaelbrandonfalk.description-shortener'
SEMVER = re.compile(r'(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)\Z')


def canonical(value):
    if not isinstance(value, str) or not SEMVER.fullmatch(value) or value == '0.0.0':
        raise ValueError('Release version must be a non-placeholder MAJOR.MINOR.PATCH.')
    return value


def legacy_version(value):
    """Only normalize genuine legacy package versions, never infer from a filename."""
    if re.fullmatch(r'\d+\.\d+', value):
        value += '.0'
    return canonical(value)


def release_version():
    return canonical((ROOT / 'VERSION').read_text().strip())


def sync_desktop_version(root=ROOT):
    version = canonical((root / 'VERSION').read_text().strip())
    for filename in ['package.json', 'package-lock.json']:
        path = root / 'desktop' / filename
        data = json.loads(path.read_text())
        data['version'] = version
        if filename == 'package-lock.json':
            data['packages']['']['version'] = version
        path.write_text(json.dumps(data, indent=2) + '\n')
    return version


def write_marker(folder, version):
    (Path(folder) / 'app-version.json').write_text(
        json.dumps({'appId': APP_ID, 'version': canonical(version)}, indent=2) + '\n')


def verify_marker(folder, version):
    actual = json.loads((Path(folder) / 'app-version.json').read_text())
    if actual != {'appId': APP_ID, 'version': canonical(version)}:
        raise ValueError('Portable version marker does not match this release.')


def verify_package(folder, os_name, version):
    folder = Path(folder)
    version = canonical(version)
    if os_name == 'macos':
        info = plistlib.loads((folder / 'Contents/Info.plist').read_bytes())
        assert info['CFBundleIdentifier'] == BUNDLE_ID
        assert info['CFBundleShortVersionString'] == info['CFBundleVersion'] == version
        binary = (folder / 'Contents/MacOS/DescriptionShortener').read_bytes()[:8]
        assert struct.unpack('<II', binary) == (0xfeedfacf, 0x100000c)
        verify_marker(folder / 'Contents/MacOS', version)
        return {'appId': APP_ID, 'os': os_name, 'arch': 'arm64', 'version': version,
                'packageVersion': info['CFBundleShortVersionString'], 'packageId': BUNDLE_ID,
                'displayName': info['CFBundleDisplayName'], 'portable': False}
    verify_marker(folder, version)
    if os_name == 'windows':
        exe = folder / 'DescriptionShortener.exe'
        # The path travels as a JSON literal, not interpolated PowerShell source.
        command = "$p=ConvertFrom-Json @'\n" + json.dumps(str(exe)) + "\n'@; (Get-Item -LiteralPath $p).VersionInfo | Select-Object ProductVersion,FileVersion,ProductName,FileDescription,OriginalFilename | ConvertTo-Json -Compress"
        info = json.loads(subprocess.check_output(['powershell', '-NoProfile', '-NonInteractive', '-Command', command], text=True))
        assert info['ProductVersion'] == version
        assert info['FileVersion'] in (version, version + '.0')
        assert info['ProductName'] == NAME
        with exe.open('rb') as source:
            source.seek(0x3c); offset = struct.unpack('<I', source.read(4))[0]
            source.seek(offset); assert source.read(6) == b'PE\0\0\x64\x86'
        return {'appId': APP_ID, 'os': os_name, 'arch': 'x64', 'version': version,
                'packageVersion': info['ProductVersion'], 'packageId': None,
                'displayName': info['ProductName'], 'executable': exe.name,
                'portable': True, 'uninstallRegistry': False, 'executableMetadata': info}
    if os_name == 'linux':
        package = subprocess.check_output(['dpkg-query', '-W', '-f=${Package}\t${Version}\t${Architecture}', APP_ID], text=True).split('\t')
        assert package == [APP_ID, version, 'amd64']
        with (folder / 'DescriptionShortener').open('rb') as source:
            header = source.read(20)
        assert header[:6] == b'\x7fELF\x02\x01' and struct.unpack_from('<H', header, 18)[0] == 62
        return {'appId': APP_ID, 'os': os_name, 'arch': 'x64', 'version': version,
                'packageVersion': package[1], 'packageId': package[0],
                'displayName': NAME, 'portable': False}
    raise ValueError('Unsupported platform.')


if __name__ == '__main__':
    sync_desktop_version()
