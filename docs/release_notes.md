Description Shortener V1.6.0 adds Sweet Suite detection metadata to the Windows portable build. The shortening engine and pinned model are unchanged.

- Canonical release version comes from VERSION as MAJOR.MINOR.PATCH. Executable ProductVersion/FileVersion and the portable app-version.json derive from it.
- Windows keeps DescriptionShortener-win32-x64/DescriptionShortener.exe. The marker is beside the executable. This is a portable ZIP, not an installer: no uninstall-registry key is created.
- Mac V1.5 and Linux V1.5 downloads remain unchanged. Their real installed versions are 1.5, represented as 1.5.0 for semantic-version comparisons.
- The Mac bundle ID remains com.michaelbrandonfalk.description-shortener; the DEB Package remains description-shortener.

[Public downloads](https://michaelbrandonfalk.github.io/description-shortener/#downloads). [Complete Windows V1.6.0 ZIP](https://description-shortener.great-americ-8514.chatgpt.site/download/Description-Shortener-V1.6.0-Windows-x64.zip).

The Windows build remains an unsigned x64 preview. Extract the whole folder into a writable location. Python and the local model are included. The .bin release assets are distribution pieces, not installers; the complete-file link above is the end-user download.

Sweet Suite appId: description-shortener. The public integration manifest is generated only after complete public downloads pass size, SHA-256 and installed-version verification. No updater or Sweet Suite installation is added to this app.

Verification: 35 Python tests and 8 browser-rule tests passed locally. [Windows native build](https://github.com/MichaelBrandonFalk/description-shortener/actions/runs/48115892278) and [delivered ZIP verification](https://github.com/MichaelBrandonFalk/description-shortener/actions/runs/48117727934) passed on Windows Server 2022, including 11 model cases, Settings/cache checks, XLSX/DOCX/CSV/TXT preservation, packaged interface, clean shutdown, PE version metadata and the portable marker.

The download service now uses a native streaming Worker. This fixes CPU-limit truncation without changing existing installer bytes. Complete anonymous Mac V1.5 and Linux V1.5 downloads matched their published SHA-256 values, and their actual package IDs, installed versions and binary architectures were inspected. Mac/Linux were not rebuilt; this is not a new native Linux Mint desktop/GPU test.

The complete anonymous Windows V1.6.0 download also passed SHA-256 and size verification (7,203,765,265 bytes; SHA-256 b4464842ceb82b4f3616c4a1dece26d8243c80626b6070a3964989b76817fa33). Its PE architecture/version and adjacent app-version.json were independently inspected from that downloaded ZIP. The public Sweet Suite manifest lists only these three verified builds.
