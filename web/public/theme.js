// Runs before the first paint, so the saved theme never flashes. The switch is in src/scripts/theme.ts.
try {
  const saved = localStorage.getItem("theme");
  if (saved === "light" || saved === "dark") document.documentElement.dataset.theme = saved;
} catch { /* Storage is blocked: the page follows the system. */ }
