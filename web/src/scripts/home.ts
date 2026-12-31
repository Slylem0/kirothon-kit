import "./title";
import { $, anchor, api, data, fill, h } from "./dom";

const t = data<Record<"now" | "next" | "done" | "repo" | "points" | "hacking", string>>();
const steps = [...document.querySelectorAll<HTMLElement>("[data-phase]")];

// The mascot waits at the next moment of the event, or at the finals once they start.
const next = steps.findIndex((step) => new Date(step.dataset.phase!) > new Date());
const lit = next < 0 ? steps.length - 1 : next;
steps.forEach((step, index) => {
  const state = $(".state", step);
  step.className = index < lit ? "past" : index === lit ? "lit" : "";
  state.textContent = index < lit ? t.done : index === lit ? (next < 0 ? t.now : t.next) : "";
  state.hidden = index > lit;
  const here = document.querySelector<HTMLTemplateElement>("#here");
  if (index === lit && here) $(".stop", step).append(here.content.cloneNode(true));
});

if (new Date() > new Date(t.hacking)) {
  for (const button of document.querySelectorAll("[data-actions] a")) {
    button.classList.toggle("light");
    button.classList.toggle("ghost");
  }
}

interface Results { published: boolean; podium?: { place: number; team: string; total: number; repo: string }[] }
api<Results>("results").then(({ published, podium }) => {
  if (!published || !podium) return;
  $("#results .podium").replaceChildren(...podium.map((row) =>
    h("li", { value: row.place }, h("strong", {}, row.team), h("span", {}, fill(t.points, { n: row.total })), anchor(row.repo, t.repo))));
  $("#results").hidden = false;
}, () => { /* The page is useful without the results. */ });
