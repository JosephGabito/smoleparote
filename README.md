# SmoleParote

SmoleParote is a tiny local-first dictation app for macOS.

Hold a hotkey. Speak. Release. Your words are transcribed locally and either pasted back into the app you were using or copied to the clipboard as a safe fallback.

No cloud. No account. No assistant theater. Just a smol parote in your menu bar turning noise into text.

## Why is it called SmoleParote?

Because while testing the model, it emitted a cursed little phrase on the keyboard, and around the same time my kid randomly said "small parrot."

That was enough.

The name stuck.

## What it does

1. Hold the configured hotkey.
2. Speak.
3. Release the hotkey.
4. Audio is transcribed locally with `faster-whisper`.
5. SmoleParote either:
   - pastes into the previously focused app, or
   - leaves the text on the clipboard as a fallback.

Default hotkey: **Right Option (⌥)**.

## Install from a release

If you are installing from a published release, download the latest macOS DMG from the repository's Releases tab.
Use a predictable asset name like:

```text
SmoleParote-<version>-macos.dmg
```

The current DMG is a plain disk image, so the install flow is:

1. Download `SmoleParote.dmg`
2. Open it
3. Move `SmoleParote.app` into `Applications`
4. Launch `SmoleParote.app`

On first launch, the app checks its required permissions and reports missing ones clearly.
Microphone permission is typically requested on first recording.
Accessibility and Input Monitoring are required for hotkey capture and paste delivery, and usually need manual approval in System Settings.

## Requirements for building from source

- macOS
- Python 3.12+
- Node.js 18+
- Xcode Command Line Tools

SmoleParote currently targets macOS packaging and permissions behavior directly. It is not intended to be a cross-platform desktop app right now.

## Command context

Unless a section says otherwise, run commands:

- from the repo root
- after creating the project virtualenv

Example:

```bash
python3 -m venv venv
```

## Development setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -e ".[dev]"

cd frontend
npm install
npm run build
cd ..
```

## Run in development

```bash
source venv/bin/activate
smoleparote
```

First run loads the local Whisper `tiny` model. If it is not already cached, it will be downloaded.

## Make targets

The repo includes a small `Makefile` for the common paths:

| Command | What it does |
|---|---|
| `make dev` | installs Python dev deps into `venv/` and builds the frontend |
| `make test` | runs `venv/bin/pytest -q` |
| `make frontend` | builds the frontend only |
| `make app` | builds `dist/SmoleParote.app` via `venv/bin/python setup_app.py py2app` |
| `make dmg` | builds `dist/SmoleParote.dmg` |
| `make clean` | removes `build/` and `dist/` |

## Build the app bundle

```bash
python3 -m venv venv
venv/bin/pip install -e ".[dev]"
make app
```

Output:

```text
dist/SmoleParote.app
```

Quick smoke check after `make app`:

- `dist/SmoleParote.app` exists
- the app launches without Terminal
- the menu bar icon appears
- Settings opens

## Build the DMG installer

```bash
make dmg
```

Output:

```text
dist/SmoleParote.dmg
```

Quick smoke check after `make dmg`:

- `dist/SmoleParote.dmg` exists
- it mounts cleanly
- `SmoleParote.app` can be copied out of it

## Packaging notes

SmoleParote is packaged with `py2app` using [`setup_app.py`](setup_app.py).

Current bundle metadata:

| Field | Value |
|---|---|
| Bundle name | `SmoleParote` |
| Bundle identifier | `com.smoleparote.app` |
| Minimum macOS | `13.0` |
| Dock behavior | `LSUIElement = true` (menu bar app) |
| Microphone usage description | set in the app plist |

### Frontend assets

The app bundle expects the built frontend under:

```text
frontend/dist/
```

`make app` already builds the frontend first.

### App icon

The packaging flow uses:

```text
resources/AppIcon.icns
```

The current source art and regeneration instructions live in [`resources/README.md`](resources/README.md).
For public release builds, prefer generating `AppIcon.icns` from a real `1024x1024` square source image.

## Code signing and notarization

`make app` and `make dmg` produce **unsigned** local builds.

For public distribution outside the Mac App Store, signing and notarization should be treated as required, not optional.

The normal path is:

1. Sign the app
2. Build or re-sign the DMG if needed
3. Notarize the DMG
4. Staple the notarization ticket

Example commands:

```bash
codesign --deep --force --options runtime --timestamp \
  --sign "Developer ID Application: Your Name" \
  dist/SmoleParote.app

xcrun notarytool submit dist/SmoleParote.dmg \
  --apple-id "you@example.com" \
  --team-id "TEAMID1234" \
  --password "app-specific-password" \
  --wait

xcrun stapler staple dist/SmoleParote.dmg
```

Useful verification commands:

```bash
codesign --verify --deep --strict --verbose=2 dist/SmoleParote.app
spctl --assess --type execute --verbose=4 dist/SmoleParote.app
```

Without signing and notarization, users may need to right-click → Open on first launch to get past Gatekeeper.

If you publish release assets, keep the DMG name predictable. A good pattern is:

```text
SmoleParote-<version>-macos.dmg
```

## Release checklist

Before publishing a public build:

1. `make clean`
2. `make test`
3. `make app`
4. Smoke-test `dist/SmoleParote.app`
5. `make dmg`
6. Sign the `.app`
7. Notarize the `.dmg`
8. Staple the ticket
9. Test the final DMG on a clean macOS user account or machine

## Settings

From the menu bar icon **●** → **Settings…**

Current settings:

- **Hotkey** — configurable hold-to-record shortcut
- **Output mode**
  - `Auto insert if possible`
  - `Clipboard only`
- **STT model**
  - `tiny`
  - `base`
  - `small`
  - `medium`
- **Launch at login**
- **Permissions**
  - microphone status
  - accessibility status
  - input monitoring status
  - links to open the relevant macOS settings panes

Settings are stored at:

```text
~/Library/Application Support/SmoleParote/settings.json
```

## Permissions

SmoleParote needs three macOS permissions:

1. **Microphone**
   Needed for recording audio.

2. **Accessibility**
   Needed for simulated paste delivery.

3. **Input Monitoring**
   Needed for the global hotkey to receive keystrokes from other apps.

The app checks these on startup and the settings page shows the current state.

## Diagnostics

Logs are written to:

```text
~/Library/Logs/SmoleParote/smoleparote.log
```

From the menu bar, **Copy Diagnostics** copies:

- app version
- Python version
- macOS version
- architecture
- the last 100 log lines

If clipboard writes fail completely, the last transcription is preserved at:

```text
~/Library/Application Support/SmoleParote/last_transcription.txt
```

## Reliability behavior

Current hardening in the app:

- explicit recording states: `idle`, `recording`, `transcribing`, `delivering`
- lock-guarded dictation state transitions
- 60-second recording timeout to recover from missed key-up events
- single-instance lock to avoid duplicate tray/hotkey processes
- clipboard fallback when direct delivery is not available
- atomic settings writes using temp file + `os.replace()`
- startup permission preflight logging
- graceful failure if the STT model cannot be loaded

## Architecture

```text
src/smoleparote/
├── domain/           # Audio and transcription value objects, recording state
├── application/      # Dictation use case, settings model, ports
├── infrastructure/   # Recorder, local STT, hotkey, text output, permissions, settings, diagnostics
└── interfaces/       # pywebview overlay/settings UI, tray icon, app entry point

frontend/             # React overlay + settings UI (Vite + TypeScript)
resources/            # icon source art and generated AppIcon.icns
```

## Tests

Run tests from the project venv:

```bash
./venv/bin/pytest -q
```

Current result in this repo: `68 passed`.

## Tech choices

| Choice | Why |
|---|---|
| `faster-whisper` | local STT without a cloud dependency |
| `sounddevice` | simple microphone capture |
| `pynput` | global hotkey support with left/right modifier distinction |
| `pywebview` | small native shell instead of Electron |
| `pyobjc` | direct macOS APIs for tray, clipboard, permissions, and key events |
| `py2app` | boring macOS app-bundle packaging for a Python app |
| JSON settings file | simple local persistence |

## Known limitations

- Language is currently hardcoded to English in the transcription path.
- Text insertion is still paste-based; if the target ignores `Cmd+V`, the clipboard fallback is the real success path.
- Launch at login uses a LaunchAgent. If the app is moved after enabling it, disable and re-enable it from Settings.
- `py2app` bundles are not tiny; expect a real macOS app bundle, not a minimal script wrapper.

## Short version

SmoleParote is a tiny dictation bird.

It lives in your menu bar.  
It hears your words.  
It tries not to embarrass itself.  
If it cannot paste, it at least keeps the text alive.
