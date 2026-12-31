/** The light and dark switch in the header. Without a choice, the page follows the system. */
const button = document.querySelector<HTMLButtonElement>("#theme")!;
const system = matchMedia("(prefers-color-scheme: dark)");
const calm = matchMedia("(prefers-reduced-motion: reduce)");
const page = document.documentElement;

const dark = () => (page.dataset.theme ? page.dataset.theme === "dark" : system.matches);
const show = () => button.setAttribute("aria-pressed", String(dark()));

button.addEventListener("click", () => {
  const change = () => {
    page.dataset.theme = dark() ? "light" : "dark";
    show();
  };
  try { localStorage.setItem("theme", dark() ? "light" : "dark"); } catch { /* It lasts until the page closes. */ }
  if (calm.matches || !document.startViewTransition) change();
  else document.startViewTransition(change);
});
system.addEventListener("change", show);
show();
button.hidden = false;
