# Sweet Suite integration

App ID: `description-shortener`.

Catalog: https://michaelbrandonfalk.github.io/description-shortener/#downloads

Manifest: https://michaelbrandonfalk.github.io/description-shortener/sweet-suite-release.json

## Installed identity

| Platform | Stable identity | Installed version and legacy names |
| --- | --- | --- |
| macOS arm64 | `com.michaelbrandonfalk.description-shortener` | Read `Contents/Info.plist` → `CFBundleShortVersionString`. The retained V1.5 bundle reports `1.5`, equivalent to `1.5.0`. Display/bundle names are `Description Shortener V1.5`; recognize earlier `Description Shortener V<version>` names with the same bundle ID. Executable: `Contents/MacOS/DescriptionShortener`. |
| Windows x64 portable | `app-version.json` → `appId: description-shortener` | Root layout: `DescriptionShortener-win32-x64/DescriptionShortener.exe` and `app-version.json` beside it. V1.6.0 has marker version and executable ProductVersion `1.6.0`. ProductName is `Description Shortener`. The legacy V1.5 portable build has ProductName `DescriptionShortener`, executable ProductVersion `1.5.0`, and no marker; recognize `DescriptionShortener.exe` and its executable version resource. Internal npm package name remains `description-shortener-desktop`. There is no installer product code or uninstall-registry entry to preserve, and none is fabricated for a portable ZIP. |
| Linux Mint / Ubuntu x64 DEB | Debian Package `description-shortener` | Read the installed package version with `dpkg-query`. Retained V1.5 reports `1.5`, equivalent to `1.5.0`. Desktop name: `Description Shortener`; desktop entry: `description-shortener.desktop`; executable: `/opt/description-shortener/DescriptionShortener`. Mint 22.x is the listed target; this is not LMDE qualification. |

The normalized legacy versions do not claim the existing installer bytes were changed. Future packages derive all version fields from the single canonical `VERSION` file. New Windows portable releases have a version marker so detection does not depend on folder names. No Sweet Suite installation or updater is bundled.

## Release process

1. Set `VERSION` to the next non-placeholder MAJOR.MINOR.PATCH. Package scripts derive metadata and the portable marker from it. Preserve the bundle ID, DEB Package name and Windows executable/layout.
2. Build only platforms needing new binaries. Native delivery verification checks the final ZIP/DEB, package metadata, architecture, interface and model/file processing. Keep correct published packages unchanged; platform releases can be independent.
3. Upload final distribution pieces to a new GitHub release, publish the release, and register their complete-file manifests with the official download service. Never change old installer bytes.
4. Update `release/sweet-suite-artifacts.json` with the latest final release-manifest URL per platform/architecture/format/edition. These internal source manifests are not end-user installer links.
5. Run `python scripts/sweet_suite_manifest.py --artifacts release/sweet-suite-artifacts.json`, or dispatch **Verify and publish Sweet Suite release manifest** on main. This downloads each complete installer anonymously, verifies every byte against the final SHA-256/size, inspects installed versions and binary architectures, and writes the shared JSON only if every selected record passes. The workflow publishes the verified JSON to GitHub Pages and retains verification evidence.

The shared manifest contains direct HTTPS complete-file URLs under the official service, never `.bin` pieces, release pages or login URLs. Keep the previous manifest if verification fails. No unsupported platform or unverified checksum should be advertised.

## Verification scope

See the V1.6.0 release notes and verification evidence for the exact builds checked. Mac/Linux V1.5 packages are retained rather than repackaged. V1.6.0 changes only Windows packaging metadata. Native Mint 22.3 userspace testing belongs to V1.4's unchanged Linux runtime; the V1.5 DEB was installed and exercised on Ubuntu 22.04. Full booted Mint/GPU testing remains outside that coverage.
