# SmoleParote — Local Dictation Utility

## What this is
A tiny local-first dictation tool for macOS. Hold a configurable hotkey to record, release to transcribe and insert text.

## Architecture
DDD-lite with four layers:
- `src/smoleparote/domain/` — Value objects, enums. No framework imports.
- `src/smoleparote/application/` — Settings model, use cases, and ports (protocols). No infrastructure imports.
- `src/smoleparote/infrastructure/` — Implementations: audio recorder, whisper transcriber, macOS text output, hotkey listener, settings store, permissions, launch agent, diagnostics.
- `src/smoleparote/interfaces/` — App entry point, pywebview overlay + settings window, tray icon. Wiring and mapping only.
- `frontend/` — React overlay + settings UI (Vite + TypeScript, multi-entry build).

## Running (dev)
```bash
source venv/bin/activate
pip install -e ".[dev]"
cd frontend && npm install && npm run build && cd ..
smoleparote
```

## Building the .app
```bash
make app    # builds SmoleParote.app in dist/
make dmg    # builds SmoleParote.dmg in dist/
```

## Testing
```bash
pytest
```

## Code standards
- Python 3.12+, type hints everywhere
- Ruff for linting: `ruff check src/ tests/`
- pytest for tests
- Domain must not import infrastructure or frameworks
- Application defines ports as protocols; infrastructure implements them
