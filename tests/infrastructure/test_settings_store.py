import json
import pathlib

from smoleparote.application.settings import OutputMode, Settings
from smoleparote.infrastructure.settings_store import JsonSettingsStore


class TestJsonSettingsStore:
    def test_returns_defaults_when_no_file(self, tmp_path: pathlib.Path) -> None:
        store = JsonSettingsStore(path=tmp_path / "missing.json")
        settings = store.load()
        assert settings == Settings()

    def test_save_and_load_roundtrip(self, tmp_path: pathlib.Path) -> None:
        path = tmp_path / "settings.json"
        store = JsonSettingsStore(path=path)

        original = Settings(
            hotkey=("option", "command"),
            output_mode=OutputMode.CLIPBOARD_ONLY,
            model_size="base",
            launch_at_login=True,
        )
        store.save(original)
        loaded = store.load()
        assert loaded == original

    def test_creates_parent_directories(self, tmp_path: pathlib.Path) -> None:
        path = tmp_path / "a" / "b" / "settings.json"
        store = JsonSettingsStore(path=path)
        store.save(Settings())
        assert path.exists()

    def test_writes_valid_json(self, tmp_path: pathlib.Path) -> None:
        path = tmp_path / "settings.json"
        store = JsonSettingsStore(path=path)
        store.save(Settings())
        data = json.loads(path.read_text())
        assert data["model_size"] == "tiny"

    def test_handles_corrupt_file(self, tmp_path: pathlib.Path) -> None:
        path = tmp_path / "settings.json"
        path.write_text("not valid json {{{")
        store = JsonSettingsStore(path=path)
        settings = store.load()
        assert settings == Settings()  # Falls back to defaults

    def test_handles_partial_data(self, tmp_path: pathlib.Path) -> None:
        path = tmp_path / "settings.json"
        path.write_text(json.dumps({"model_size": "base"}))
        store = JsonSettingsStore(path=path)
        settings = store.load()
        assert settings.model_size == "base"
        assert settings.hotkey == ("right_option",)  # Default for missing fields
