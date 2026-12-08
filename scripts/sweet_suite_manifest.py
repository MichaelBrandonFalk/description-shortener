"""Verify complete public installers, then generate Sweet Suite's shared manifest.

Never accepts a split .bin asset as an installer or publishes unverified records.
Run from release CI after final assets and the official download service are live.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import struct
import subprocess
import tarfile
from urllib.parse import urlsplit, unquote
import zipfile

from release_metadata import APP_ID, BUNDLE_ID, NAME, canonical, legacy_version

SERVICE = 'https://description-shortener.great-americ-8514.chatgpt.site/download/'
PLATFORMS = {'Apple-Silicon': ('macos', 'arm64', 'zip'),
             'Windows-x64': ('windows', 'x64', 'zip'),
             'Linux-x64': ('linux', 'x64', 'deb')}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def installer_url(artifact):
    name = artifact['archive']
    require(PurePosixPath(name).name == name and not name.endswith('.bin'), 'Not a complete installer filename.')
    os_name, arch, extension = PLATFORMS[artifact['platform']]
    require(name.endswith('.' + extension), 'Installer format does not match platform.')
    require(isinstance(artifact['bytes'], int) and artifact['bytes'] > 0, 'Invalid installer size.')
    require(bool(re.fullmatch('[0-9a-f]{64}', artifact['sha256'])), 'Invalid SHA-256.')
    legacy_version(artifact['version'])
    return SERVICE + name


def pe_version_resources(data):
    require(data[:2] == b'MZ', 'Not a Windows executable.')
    pe = struct.unpack_from('<I', data, 0x3c)[0]
    require(data[pe:pe+6] == b'PE\0\0\x64\x86', 'Expected Windows x64 executable.')
    sections = struct.unpack_from('<H', data, pe+6)[0]
    optional_size = struct.unpack_from('<H', data, pe+20)[0]
    optional = pe+24
    require(struct.unpack_from('<H', data, optional)[0] == 0x20b, 'Expected PE32+ optional header.')
    resource_rva, resource_size = struct.unpack_from('<II', data, optional+112+16)
    require(resource_rva and resource_size, 'Executable has no version resources.')
    section_start = optional+optional_size

    def rva_offset(rva):
        for index in range(sections):
            entry = section_start+index*40
            virtual_size, address, raw_size, raw = struct.unpack_from('<IIII', data, entry+8)
            if address <= rva < address+max(virtual_size, raw_size):
                result = raw+rva-address
                require(result < len(data), 'Resource RVA exceeds executable.')
                return result
        raise ValueError('Resource RVA is outside executable sections.')

    base = rva_offset(resource_rva)

    def entries(relative):
        require(0 <= relative <= resource_size-16, 'Invalid resource directory offset.')
        named, ids = struct.unpack_from('<HH', data, base+relative+12)
        require(relative+16+(named+ids)*8 <= resource_size, 'Resource directory exceeds section.')
        return [struct.unpack_from('<II', data, base+relative+16+index*8) for index in range(named+ids)]

    roots = [target & 0x7fffffff for kind, target in entries(0) if kind == 16 and target & 0x80000000]
    require(len(roots) == 1, 'Missing or ambiguous RT_VERSION directory.')
    output = []
    for _, names in entries(roots[0]):
        require(names & 0x80000000, 'Invalid version name directory.')
        for _, leaf in entries(names & 0x7fffffff):
            require(not leaf & 0x80000000, 'Invalid version resource leaf.')
            require(leaf+16 <= resource_size, 'Version data entry exceeds resource section.')
            rva, size = struct.unpack_from('<II', data, base+leaf)
            start = rva_offset(rva)
            require(start+size <= len(data), 'Version resource exceeds executable.')
            output.append(data[start:start+size])
    return output


def pe_metadata(data):
    versions = set()
    for resource in pe_version_resources(data):
        key = 'VS_VERSION_INFO\0'.encode('utf-16-le')
        require(resource[6:6+len(key)] == key, 'Invalid version resource root.')
        fixed = (6+len(key)+3) & ~3
        values = struct.unpack_from('<6I', resource, fixed)
        require(values[:2] == (0xfeef04bd, 0x10000), 'Invalid fixed file version signature.')
        version = values[4] >> 16, values[4] & 0xffff, values[5] >> 16, values[5] & 0xffff
        require(version[3] == 0, 'Unexpected fourth ProductVersion component.')
        versions.add(canonical('.'.join(map(str, version[:3]))))
    require(len(versions) == 1, 'Missing or conflicting executable ProductVersion.')
    return versions.pop()


def inspect_installer(path, os_name):
    path = Path(path)
    if os_name in ('macos', 'windows'):
        with zipfile.ZipFile(path) as archive:
            names = [n for n in archive.namelist() if not n.startswith('__MACOSX/')]
            if os_name == 'macos':
                import plistlib
                candidates = [n for n in names if n.endswith('.app/Contents/Info.plist')]
                require(len(candidates) == 1, 'Expected exactly one Mac app bundle.')
                info = plistlib.loads(archive.read(candidates[0]))
                root = candidates[0][:-len('Info.plist')]
                require(info['CFBundleIdentifier'] == BUNDLE_ID, 'Mac bundle identity changed.')
                with archive.open(root + 'MacOS/' + info['CFBundleExecutable']) as binary:
                    require(binary.read(8) == struct.pack('<II', 0xfeedfacf, 0x100000c), 'Expected arm64 Mach-O.')
                version = legacy_version(info['CFBundleShortVersionString'])
                require(legacy_version(info['CFBundleVersion']) == version, 'Mac version fields disagree.')
                return {'appId': APP_ID, 'os': os_name, 'arch': 'arm64', 'version': version,
                        'packageVersion': info['CFBundleShortVersionString'], 'packageId': BUNDLE_ID,
                        'displayName': info['CFBundleDisplayName']}
            candidates = [n for n in names if PurePosixPath(n).name == 'DescriptionShortener.exe']
            require(len(candidates) == 1, 'Expected one portable Windows executable.')
            exe = candidates[0]
            version = pe_metadata(archive.read(exe))
            marker_name = str(PurePosixPath(exe).parent / 'app-version.json')
            require(marker_name in names, 'Windows portable build has no app-version.json beside the executable.')
            require(json.loads(archive.read(marker_name)) == {'appId': APP_ID, 'version': version}, 'Portable identity and executable version disagree.')
            return {'appId': APP_ID, 'os': os_name, 'arch': 'x64', 'version': version,
                    'packageVersion': version, 'packageId': None, 'displayName': NAME,
                    'portableLayout': exe, 'marker': marker_name, 'uninstallRegistry': False}
    require(os_name == 'linux', 'Unsupported OS.')
    control = None
    binary_arch = None
    with path.open('rb') as source:
        require(source.read(8) == b'!<arch>\n', 'Not a DEB installer.')
        while header := source.read(60):
            require(len(header) == 60 and header[-2:] == b'`\n', 'Invalid DEB member.')
            size = int(header[48:58]); name = header[:16].decode().strip().rstrip('/')
            start = source.tell()
            if name.startswith('control.tar'):
                with tarfile.open(fileobj=io.BytesIO(source.read(size)), mode='r:*') as tar:
                    entries = [entry for entry in tar if entry.name.lstrip('./') == 'control']
                    require(len(entries) == 1, 'Missing DEB control metadata.')
                    control = dict(line.split(': ', 1) for line in tar.extractfile(entries[0]).read().decode().splitlines() if ': ' in line)
            elif name == 'data.tar':
                with tarfile.open(fileobj=source, mode='r|') as tar:
                    for entry in tar:
                        if entry.name.lstrip('./') == 'opt/description-shortener/DescriptionShortener':
                            binary = tar.extractfile(entry).read(20)
                            require(binary[:6] == b'\x7fELF\x02\x01', 'Expected 64-bit Linux executable.')
                            binary_arch = struct.unpack_from('<H', binary, 18)[0]
                            break
            source.seek(start + size + size % 2)
    require(control and control['Package'] == APP_ID and control['Architecture'] == 'amd64' and binary_arch == 62, 'Linux package ID or architecture changed.')
    return {'appId': APP_ID, 'os': os_name, 'arch': 'x64', 'version': legacy_version(control['Version']),
            'packageVersion': control['Version'], 'packageId': control['Package'], 'displayName': NAME}


def verify_file(artifact, path):
    os_name, arch, extension = PLATFORMS[artifact['platform']]
    url = installer_url(artifact)
    with Path(path).open('rb') as source:
        digest = hashlib.file_digest(source, 'sha256').hexdigest()
    require(Path(path).stat().st_size == artifact['bytes'] and digest == artifact['sha256'], 'Complete installer size or SHA-256 mismatch.')
    installed = inspect_installer(path, os_name)
    require(installed['version'] == legacy_version(artifact['version']) and installed['arch'] == arch, 'Installed version or architecture disagrees with release.')
    return {'record': {'version': installed['version'], 'os': os_name, 'arch': arch,
                       'format': extension, 'url': url, 'sha256': digest},
            'bytes': artifact['bytes'], 'installed': installed}


def validate_manifest(manifest):
    require(manifest.get('schemaVersion') == 1 and manifest.get('appId') == APP_ID and manifest.get('name') == NAME, 'Invalid Sweet Suite identity/schema.')
    require(isinstance(manifest.get('downloads'), list) and bool(manifest['downloads']), 'No verified downloads.')
    seen = set()
    for record in manifest['downloads']:
        canonical(record['version'])
        require(record['os'] in ('macos', 'windows', 'linux') and record['arch'] in ('arm64', 'x64', 'universal'), 'Unsupported OS or architecture.')
        require(record['format'] in ('zip', 'dmg', 'exe', 'deb', 'appimage', 'tar.gz'), 'Invalid installer format.')
        url = urlsplit(record['url'])
        require(record['url'].startswith(SERVICE) and not url.username and not url.query and not url.fragment and unquote(url.path).endswith('.' + record['format']), 'Not a direct official HTTPS installer URL.')
        require(bool(re.fullmatch('[0-9a-f]{64}', record['sha256'])), 'Invalid SHA-256.')
        key = (record['os'], record['arch'], record['format'], record.get('variant'))
        require(key not in seen, 'Duplicate platform/architecture/format/edition.')
        seen.add(key)
    return manifest


def generate(evidence):
    records = []
    for proof in evidence:
        require(proof.get('anonymousFullGet') is True, 'Full anonymous download verification is required.')
        record = proof['record']; installed = proof['installed']
        require(installed['appId'] == APP_ID and all(installed[key] == record[key] for key in ['version', 'os', 'arch']), 'Installed metadata does not match the manifest record.')
        records.append(record)
    return validate_manifest({'schemaVersion': 1, 'appId': APP_ID, 'name': NAME, 'downloads': records})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--artifacts', type=Path, required=True, help='Tracked list of public release-manifest URLs.')
    parser.add_argument('--work', type=Path, default=Path('build/sweet-suite-release'))
    parser.add_argument('--output', type=Path, default=Path('docs/sweet-suite-release.json'))
    args = parser.parse_args(); args.work.mkdir(parents=True, exist_ok=True)
    evidence = []
    for index, url in enumerate(json.loads(args.artifacts.read_text())):
        require(url.startswith('https://github.com/MichaelBrandonFalk/description-shortener/releases/download/'), 'Unexpected release manifest source.')
        artifact = json.loads(subprocess.check_output(['curl', '-q', '-fsSL', '--proto', '=https', '--proto-redir', '=https', url]))
        target = args.work / artifact['archive']; direct = installer_url(artifact)
        result = subprocess.check_output(['curl', '-q', '-fsSL', '--proto', '=https', '--proto-redir', '=https', '--max-time', '3600', '-o', str(target), '-w', '%{http_code}', direct], text=True)
        require(result == '200', 'Complete public installer GET did not return HTTP 200.')
        proof = verify_file(artifact, target); proof['anonymousFullGet'] = True
        (args.work / f'evidence-{index}.json').write_text(json.dumps(proof, indent=2) + '\n')
        evidence.append(proof)
        target.unlink()  # CI needs space for one complete installer at a time.
    manifest = generate(evidence)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.output.with_suffix('.verified.tmp')
    temporary.write_text(json.dumps(manifest, indent=2) + '\n')
    temporary.replace(args.output)  # A failed platform never leaves a partial public manifest.
    print(json.dumps(manifest, indent=2))


if __name__ == '__main__':
    main()
