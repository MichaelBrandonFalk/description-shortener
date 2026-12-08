Description Shortener V1.6.0 adds Sweet Suite detection metadata to the Windows portable build. The shortening engine and pinned model are unchanged.

- Canonical release version comes from VERSION as MAJOR.MINOR.PATCH. Executable ProductVersion/FileVersion and the portable app-version.json derive from it.
- Windows keeps DescriptionShortener-win32-x64/DescriptionShortener.exe. The marker is beside the executable. This is a portable ZIP, not an installer: no uninstall-registry key is created.
- Mac V1.5 and Linux V1.5 downloads remain unchanged. Their real installed versions are 1.5, represented as 1.5.0 for semantic-version comparisons.
- The Mac bundle ID remains com.michaelbrandonfalk.description-shortener; the DEB Package remains description-shortener.

[Public downloads](https://michaelbrandonfalk.github.io/description-shortener/#downloads). [Complete Windows V1.6.0 ZIP](https://description-shortener.great-americ-8514.chatgpt.site/download/Description-Shortener-V1.6.0-Windows-x64.zip).

The Windows build remains an unsigned x64 preview. Extract the whole folder into a writable location. Python and the local model are included. The .bin release assets are distribution pieces, not installers; the complete-file link above is the end-user download.

Sweet Suite appId: description-shortener. The public integration manifest is generated only after complete public downloads pass size, SHA-256 and installed-version verification. No updater or Sweet Suite installation is added to this app.
