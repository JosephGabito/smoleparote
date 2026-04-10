import { useEffect, useState, useCallback } from "react";

/* ── Types ────────────────────────────────────────────────── */

interface SettingsData {
  hotkey: string[];
  output_mode: "auto_insert" | "clipboard_only";
  model_size: string;
  launch_at_login: boolean;
}

interface Permissions {
  microphone: string;
  accessibility: boolean;
  input_monitoring: boolean;
}

interface PyWebViewAPI {
  get_settings(): Promise<SettingsData>;
  get_available_models(): Promise<Record<string, string>>;
  save_settings(data: SettingsData): Promise<SettingsData>;
  check_permissions(): Promise<Permissions>;
  open_accessibility_settings(): Promise<void>;
  open_microphone_settings(): Promise<void>;
  open_input_monitoring_settings(): Promise<void>;
}

declare global {
  interface Window {
    pywebview: { api: PyWebViewAPI };
  }
}

/* ── Key mapping ──────────────────────────────────────────── */

const CODE_TO_KEY: Record<string, string> = {
  AltRight: "right_option",
  AltLeft: "left_option",
  MetaRight: "right_command",
  MetaLeft: "left_command",
  ShiftRight: "right_shift",
  ShiftLeft: "left_shift",
  ControlRight: "right_control",
  ControlLeft: "left_control",
};

const KEY_DISPLAY: Record<string, string> = {
  right_option: "Right \u2325",
  left_option: "Left \u2325",
  option: "\u2325",
  right_command: "Right \u2318",
  left_command: "Left \u2318",
  command: "\u2318",
  right_shift: "Right \u21e7",
  left_shift: "Left \u21e7",
  shift: "\u21e7",
  right_control: "Right \u2303",
  left_control: "Left \u2303",
  control: "\u2303",
};

function codeToKey(code: string): string | null {
  if (CODE_TO_KEY[code]) return CODE_TO_KEY[code];
  if (code.startsWith("Key")) return code.slice(3).toLowerCase();
  if (code.startsWith("Digit")) return code.slice(5);
  return null;
}

function displayKey(name: string): string {
  return KEY_DISPLAY[name] ?? name.toUpperCase();
}

/* ── Component ────────────────────────────────────────────── */

export function Settings() {
  const [settings, setSettings] = useState<SettingsData | null>(null);
  const [models, setModels] = useState<Record<string, string>>({});
  const [perms, setPerms] = useState<Permissions | null>(null);
  const [recording, setRecording] = useState(false);
  const [pressedKeys, setPressedKeys] = useState<Set<string>>(new Set());
  const [saving, setSaving] = useState(false);

  /* ── Init ── */
  const init = useCallback(async () => {
    const api = window.pywebview.api;
    const [s, m, p] = await Promise.all([
      api.get_settings(),
      api.get_available_models(),
      api.check_permissions(),
    ]);
    setSettings(s);
    setModels(m);
    setPerms(p);
  }, []);

  useEffect(() => {
    if (window.pywebview) {
      init();
    } else {
      window.addEventListener("pywebviewready", init);
      return () => window.removeEventListener("pywebviewready", init);
    }
  }, [init]);

  /* ── Save helper ── */
  const save = useCallback(
    async (patch: Partial<SettingsData>) => {
      if (!settings) return;
      setSaving(true);
      try {
        const updated = await window.pywebview.api.save_settings({
          ...settings,
          ...patch,
        });
        setSettings(updated);
      } finally {
        setSaving(false);
      }
    },
    [settings]
  );

  /* ── Hotkey picker ── */
  useEffect(() => {
    if (!recording) return;

    const captured = new Set<string>();

    const onDown = (e: KeyboardEvent) => {
      e.preventDefault();
      e.stopPropagation();
      const k = codeToKey(e.code);
      if (k) {
        captured.add(k);
        setPressedKeys(new Set(captured));
      }
    };

    const onUp = (e: KeyboardEvent) => {
      e.preventDefault();
      e.stopPropagation();
      if (captured.size > 0) {
        const keys = [...captured];
        const hasModifier = keys.some(
          (k) =>
            k.includes("option") ||
            k.includes("command") ||
            k.includes("shift") ||
            k.includes("control")
        );
        if (hasModifier) {
          save({ hotkey: keys });
        }
        // If no modifier, silently discard — bare letters would hijack typing
        setRecording(false);
        setPressedKeys(new Set());
      }
    };

    window.addEventListener("keydown", onDown, true);
    window.addEventListener("keyup", onUp, true);
    return () => {
      window.removeEventListener("keydown", onDown, true);
      window.removeEventListener("keyup", onUp, true);
    };
  }, [recording, save]);

  /* ── Render ── */
  if (!settings || !perms) {
    return <div className="settings-root"><p className="loading">Loading…</p></div>;
  }

  const micOk = perms.microphone === "granted";
  const axOk = perms.accessibility;
  const imOk = perms.input_monitoring;

  return (
    <div className="settings-root">
      <h1>SmoleParote Settings</h1>

      {/* Hotkey */}
      <section>
        <label>Hotkey</label>
        <div className="hotkey-row">
          <span className="hotkey-display">
            {recording
              ? pressedKeys.size > 0
                ? [...pressedKeys].map(displayKey).join(" + ")
                : "Press your hotkey…"
              : settings.hotkey.map(displayKey).join(" + ")}
          </span>
          <button
            className="small-btn"
            onClick={() => setRecording(!recording)}
          >
            {recording ? "Cancel" : "Change"}
          </button>
        </div>
      </section>

      {/* Output mode */}
      <section>
        <label>Output Mode</label>
        <div className="radio-group">
          <label className="radio">
            <input
              type="radio"
              checked={settings.output_mode === "auto_insert"}
              onChange={() => save({ output_mode: "auto_insert" })}
            />
            Auto insert if possible
          </label>
          <label className="radio">
            <input
              type="radio"
              checked={settings.output_mode === "clipboard_only"}
              onChange={() => save({ output_mode: "clipboard_only" })}
            />
            Clipboard only
          </label>
        </div>
      </section>

      {/* Model */}
      <section>
        <label>STT Model</label>
        <select
          value={settings.model_size}
          onChange={(e) => save({ model_size: e.target.value })}
        >
          {Object.entries(models).map(([key, desc]) => (
            <option key={key} value={key}>
              {key} ({desc})
            </option>
          ))}
        </select>
      </section>

      {/* Launch at login */}
      <section>
        <label className="checkbox">
          <input
            type="checkbox"
            checked={settings.launch_at_login}
            onChange={(e) => save({ launch_at_login: e.target.checked })}
          />
          Launch at login
        </label>
      </section>

      {/* Permissions */}
      <section>
        <label>Permissions</label>
        <div className="perm-row">
          <span className={`dot ${micOk ? "green" : "red"}`} />
          <span>Microphone: {micOk ? "Granted" : "Not granted"}</span>
          {!micOk && (
            <button
              className="small-btn"
              onClick={() => window.pywebview.api.open_microphone_settings()}
            >
              Open Settings
            </button>
          )}
        </div>
        <div className="perm-row">
          <span className={`dot ${axOk ? "green" : "red"}`} />
          <span>Accessibility: {axOk ? "Granted" : "Not granted"}</span>
          {!axOk && (
            <button
              className="small-btn"
              onClick={() =>
                window.pywebview.api.open_accessibility_settings()
              }
            >
              Open Settings
            </button>
          )}
        </div>
        <div className="perm-row">
          <span className={`dot ${imOk ? "green" : "red"}`} />
          <span>Input Monitoring: {imOk ? "Granted" : "Not granted"}</span>
          {!imOk && (
            <button
              className="small-btn"
              onClick={() =>
                window.pywebview.api.open_input_monitoring_settings()
              }
            >
              Open Settings
            </button>
          )}
        </div>
      </section>

      {saving && <p className="saving">Saving…</p>}
    </div>
  );
}
