# Description Shortener release rules

This directory is its own app repository. Never publish unrelated parent-workspace files.

- Binary releases use one canonical MAJOR.MINOR.PATCH in VERSION. Derive package fields and portable app-version.json from it; never use 0.0.0.
- Update CHANGELOG.md and create a matching GitHub release for new binaries. Platforms may release independently. Keep correct published packages unchanged for metadata-only integrations; retain old bytes and downloads.
- Run unit tests and actual-model smoke tests before packaging. Verify the packaged helper and native UI.
- Keep the download page and its version history current, with links to bundled open-source components.
- Never commit user inputs, credentials, model weights, virtual environments, or build output.
- Do not claim guaranteed semantic preservation or Apple notarization without evidence.

- Preserve the browser origin and model cache path across app updates. Model cache identity must not depend on the application version. Do not clear cached weights when updating app code.
- Shortening captures the gist and may drop supporting details. Return a useful draft or source excerpt with a review flag instead of blocking solely because some details were omitted. Keep flags outside copied text and exported description fields.
- Linux Mint support needs installer and actual-model checks in Mint userspace. Distinguish userspace-container tests from a booted desktop or GPU hardware test.

- Sweet Suite appId is description-shortener. Publish docs/sweet-suite-release.json only from full anonymous installer downloads whose hashes, sizes and installed versions have been verified. Use full service URLs, never split .bin assets. Preserve the Mac bundle ID and Debian Package name. Windows is portable and has no uninstall registry identity; keep its executable name and ship app-version.json beside it.
