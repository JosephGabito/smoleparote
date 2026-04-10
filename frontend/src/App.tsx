import { useEffect, useState } from "react";

type OverlayState = "idle" | "recording" | "success" | "error";

declare global {
  interface Window {
    setOverlayState: (state: OverlayState, message?: string) => void;
  }
}

export function App() {
  const [state, setState] = useState<OverlayState>("idle");
  const [message, setMessage] = useState("");

  useEffect(() => {
    window.setOverlayState = (newState: OverlayState, msg?: string) => {
      setState(newState);
      setMessage(msg ?? "");
    };
  }, []);

  if (state === "idle") return null;

  const dotClass = `dot ${state}`;
  const label =
    state === "recording"
      ? "Listening..."
      : message || (state === "success" ? "Done" : "Error");

  return (
    <div className="container">
      <div className={dotClass} />
      <span className="msg">{label}</span>
    </div>
  );
}
