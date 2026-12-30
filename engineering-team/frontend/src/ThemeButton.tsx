import { useState } from "react";
import { Moon, Sun, SunMoon } from "lucide-react";
import IconButton from "./IconButton";
import { applyMode, nextMode, storedMode, type Mode } from "./themes";

const ICONS = { auto: SunMoon, light: Sun, dark: Moon } as const;

// One button that cycles auto → light → dark; its tooltip names the current mode.
export default function ThemeButton() {
  const [mode, setMode] = useState<Mode>(storedMode);
  const Icon = ICONS[mode];
  return (
    <IconButton label={`Theme: ${mode}`} onClick={() => { const m = nextMode(mode); applyMode(m); setMode(m); }}>
      <Icon size={18} aria-hidden="true" />
    </IconButton>
  );
}
