/** After signing in, the mascot runs across the screen and opens the panel, which loads behind it. */
import { h } from "../dom";
import { mascot, panel, t } from "./shared";

const EASE = "cubic-bezier(0.65, 0, 0.35, 1)";
/** The curtain between two edges, as shares of the width. Both edges lean forward. */
const curtain = (left: number, right: number) =>
  `polygon(${left + 25}% 0, ${right + 25}% 0, ${right}% 100%, ${left}% 100%)`;

export async function runToPanel() {
  if (!mascot || matchMedia("(prefers-reduced-motion: reduce)").matches) return panel.load();
  const word: string = t.entry.go;
  // Scripts that join their letters (Arabic, Devanagari...) cannot be split.
  const parts = /^[\p{Script=Latin}\p{N}\p{P}\p{S}\s]+$/u.test(word) ? [...word] : [word];
  const letters = parts.map((part) => h("span", {}, part));
  const runner = h("div", { class: "runner" }, h("img", { src: `/${mascot}`, alt: "" }));
  const stage = h("div", { class: "run", "aria-hidden": "true", "--letters": [...word].length }, h("p", {}, letters), runner);
  document.body.append(stage);
  try {
    const wide = stage.offsetWidth, size = runner.offsetWidth, PASS = 1250;
    const pass = (delay = 0) => runner.animate(
      { translate: [`${-size}px 0`, `${wide}px 0`] }, { duration: PASS, delay, fill: "both" }).finished;
    // Each letter jumps up when the mascot has just passed over it.
    for (const letter of letters) {
      const at = (letter.offsetLeft + letter.offsetWidth / 2 + size / 2) / (wide + size);
      letter.animate([
        { opacity: 0, transform: "translateY(45%) scale(0.5, 1.3)" },
        { opacity: 1, transform: "translateY(-14%) scale(1.06, 0.96)", offset: 0.55 },
        { opacity: 1, transform: "none" },
      ], { duration: 420, delay: 120 + PASS * at, easing: "ease-out", fill: "backwards" });
    }
    const first = pass(120);
    await stage.animate({ clipPath: [curtain(-25, -25), curtain(-25, 100)] }, { duration: 420, easing: EASE }).finished;
    let ready = false;
    const load = panel.load().finally(() => { ready = true; scrollTo({ top: 0, behavior: "instant" }); });
    await first;
    while (!ready) await pass(); // A slow connection only means another lap.
    await load;
    await stage.animate({ clipPath: [curtain(-25, 100), curtain(100, 100)] }, { duration: 520, easing: EASE, fill: "forwards" }).finished;
  } finally {
    stage.remove();
  }
}
