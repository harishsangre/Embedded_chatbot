import { Moon, Sun } from "lucide-react";
import { useEffect, useState } from "react";
import { SecondaryButton } from "./ui";

export function ThemeToggle() {
  const [dark, setDark] = useState(() => localStorage.getItem("theme") === "dark");

  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    localStorage.setItem("theme", dark ? "dark" : "light");
  }, [dark]);

  return (
    <SecondaryButton aria-label="Toggle theme" title="Toggle theme" onClick={() => setDark((value) => !value)}>
      {dark ? <Sun size={18} /> : <Moon size={18} />}
    </SecondaryButton>
  );
}
