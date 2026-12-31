/** The title makes room: its letters get narrow where the mascot, or the pointer, passes by. */
const title = document.querySelector<HTMLElement>("[data-title]")!;
const mascot = document.querySelector<HTMLElement>(".mascot");
const name = title.textContent!;

// Scripts that join their letters (Arabic, Devanagari...) cannot be split.
if (/^[\p{Script=Latin}\p{N}\p{P}\p{S}\s]+$/u.test(name) && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
  const spoken = Object.assign(document.createElement("span"), { className: "unseen", textContent: name });
  const drawn = document.createElement("span");
  drawn.setAttribute("aria-hidden", "true");
  const letters: HTMLElement[] = [];
  const words = name.split(/\s+/).map((word) => {
    const box = Object.assign(document.createElement("span"), { className: "word" });
    box.append(...[...word].map((letter) => {
      const span = Object.assign(document.createElement("span"), { textContent: letter });
      letters.push(span);
      return span;
    }));
    return box;
  });
  drawn.append(...words.flatMap((word, index) => (index ? [" ", word] : [word])));
  title.replaceChildren(spoken, drawn);

  // Positions are measured once at rest: measuring while the letters move would make them shake.
  let rest: { x: number; y: number }[] = [];
  const measure = () => {
    press();
    rest = letters.map((letter) => {
      const box = letter.getBoundingClientRect();
      return { x: box.x + box.width / 2 + scrollX, y: box.y + box.height / 2 + scrollY };
    });
  };
  /** Width of every letter, from 100 (at rest) to 50 (someone is right there). */
  const press = (x?: number, y?: number, force = 1) => letters.forEach((letter, index) => {
    const at = rest[index];
    const reach = title.offsetWidth / 6;
    const near = x === undefined || !at ? 0 : Math.exp(-((at.x - x) ** 2 + (y === undefined ? 0 : (at.y - y) ** 2)) / (2 * reach ** 2));
    letter.style.fontStretch = `${100 - 50 * near * force}%`;
  });

  let busy = false;
  const arrive = (start: number, time = start) => {
    const part = Math.min(Math.max(time - start, 0) / 1700, 1);
    const eased = 1 - (1 - part) ** 2;
    const width = title.offsetWidth + title.offsetLeft;
    press(width * eased, undefined, 1 - eased ** 6);
    if (mascot) mascot.style.translate = `${(eased - 1) * 70}vw 0`;
    busy = part < 1;
    if (busy) requestAnimationFrame((now) => arrive(start, now));
    else press();
  };
  document.fonts.ready.then(() => {
    measure();
    arrive(performance.now());
    addEventListener("resize", measure);
    title.addEventListener("pointermove", (event) => {
      if (!busy && event.pointerType === "mouse") press(event.pageX, event.pageY);
    });
    title.addEventListener("pointerleave", () => { if (!busy) press(); });
  });
}
export {};
