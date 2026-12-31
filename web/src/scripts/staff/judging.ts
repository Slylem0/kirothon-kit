/** What a judge sees: the finalists and the scorer, which is the rubric itself as a chart to fill. */
import { $, fill, h, onSend } from "../dom";
import { call, count, errors, mine, panel, rubric, t, total, type Report } from "./shared";
import { open } from "./team";

const GRADES = [1, 2, 3, 4, 5];

export function judgingView() {
  const { board } = panel, all = board.finalists.length, done = board.finalists.filter(mine).length;
  if (!all) return h("section", {}, h("p", { class: "empty" }, t.empty_judging));
  return h("section", { class: "judging" },
    !board.judging_open && h("p", { class: "empty" }, t.judging_closed),
    h("div", { class: "progress" }, h("h2", {}, fill(t.progress, { done, all })),
      h("div", { class: "track", "aria-hidden": "true" }, board.finalists.map((id) => h("i", { class: mine(id) && "on" })))),
    done < all && h("ol", { class: "steps" }, t.judging_steps.map((step) => h("li", {}, step))),
    h("ul", { class: "finalists" }, board.finalists.map((id) => {
      const team = board.teams[id]!, own = mine(id);
      return h("li", {}, h("button", { onclick: () => open(id) },
        h("strong", {}, team.name),
        h("span", {}, team.evaluation?.headline ?? team.submission!.repo.replace("https://github.com/", "")),
        h("span", { class: own ? "tag done" : "tag" }, own ? count(t.your_total, total(own.scores)) : t.pending),
        board.judging_open && h("span", { class: "go" }, own ? t.score_edit : t.score_do)));
    })));
}

export function scorer(id: string, report: Report | undefined, dialog: HTMLDialogElement, next: typeof open) {
  const key = `draft ${panel.board.user.id} ${id}`, saved = mine(id);
  const draft = JSON.parse(sessionStorage.getItem(key) ?? "null") as { scores: Record<string, number>; comment: string } | null;
  const scores = { ...(draft ?? saved)?.scores };
  const sum = h("strong"), missing = h("p", { class: "missing" }), changed = h("p", { class: "missing" });
  const comment = h("textarea", { name: "comment", rows: 3, maxlength: 1000, value: (draft ?? saved)?.comment ?? "" }) as HTMLTextAreaElement;

  const update = () => {
    const left = rubric.filter((c) => !scores[c.id]);
    sum.textContent = String(total(scores));
    missing.textContent = left.length ? fill(t.missing, { names: left.map((c) => c.name).join(", ") }) : t.complete;
    for (const c of rubric) $(`[data-level="${c.id}"]`, node).textContent = scores[c.id] ? t.levels[scores[c.id]! - 1]! : "";
  };
  const keep = () => {
    sessionStorage.setItem(key, JSON.stringify({ scores, comment: comment.value }));
    changed.textContent = t.draft;
  };

  const criterion = (c: (typeof rubric)[number], index: number) => {
    const hint = report?.scores[c.id];
    const group = h("div", { class: index ? "criterion" : "criterion active", role: "radiogroup", "aria-labelledby": `name-${c.id}`, "aria-describedby": `detail-${c.id}` },
      h("div", { class: "cells" }, GRADES.map((n) => h("label", { class: hint?.score === n && "hint" },
        h("input", { type: "radio", name: c.id, value: n, checked: scores[c.id] === n, "aria-label": `${n}, ${t.levels[n - 1]}` }), h("span", {}, n)))),
      h("div", { class: "name-of" }, h("b", { id: `name-${c.id}` }, c.name), h("span", {}, count(t.weight, c.weight)), h("em", { "data-level": c.id })),
      h("div", { class: "detail", id: `detail-${c.id}` }, h("h4", {}, c.name), h("p", {}, c.guide),
        hint ? h("p", {}, h("b", {}, count(t.suggested, hint.score)), ". ", hint.why, " ", h("small", {}, hint.evidence.join(", ")))
          : !c.ai && h("p", {}, t.only_you)));
    const set = (n: number) => {
      const input = $<HTMLInputElement>(`input[value="${n}"]`, group);
      input.checked = true;
      input.focus();
      scores[c.id] = n;
      update();
      keep();
    };
    const activate = () => {
      node.querySelector(".active")?.classList.remove("active");
      group.classList.add("active");
    };
    group.addEventListener("change", (event) => set(Number((event.target as HTMLInputElement).value)));
    group.addEventListener("focusin", activate);
    group.addEventListener("pointerover", (event) => event.pointerType === "mouse" && activate());
    group.addEventListener("keydown", (event) => {
      // Up means more here, because the columns grow upwards.
      const move = { ArrowUp: 1, ArrowRight: 1, ArrowDown: -1, ArrowLeft: -1 }[event.key];
      const n = move ? Math.min(5, Math.max(1, (scores[c.id] ?? (move > 0 ? 0 : 2)) + move)) : Number(event.key);
      if (!GRADES.includes(n)) return;
      event.preventDefault();
      set(n);
    });
    return group;
  };

  const node = h("form", { class: "scorer", novalidate: true }) as HTMLFormElement;
  node.append(h("div", { class: "score-head" }, h("h3", {}, t.your_scores), h("output", {}, sum, " ", t.out_of)),
    h("div", { class: rubric.length > 6 ? "chart rows" : "chart" }, rubric.map(criterion)),
    report ? h("p", { class: "legend" }, t.ai_mark) : "",
    h("p", { class: "help" }, t.scale_help),
    h("label", {}, t.comment, comment),
    missing, changed, h("p", { class: "message", role: "alert" }), h("button", { class: "button" }, t.save));
  comment.addEventListener("input", keep);
  if (draft) changed.textContent = t.draft;
  update();

  onSend(node, t.save, errors, async () => {
    await call("score", { team: id, scores: Object.fromEntries(rubric.map((c) => [c.id, scores[c.id] ?? 0])), comment: comment.value });
    sessionStorage.removeItem(key);
    await panel.load();
    node.replaceWith(thanks(id, total(scores), dialog, next));
    $<HTMLElement>(".thanks", dialog).focus();
  });
  return node;
}

/** Confirms the scores and leads to the next project without going back to the list. */
function thanks(id: string, points: number, dialog: HTMLDialogElement, next: typeof open) {
  const { board } = panel, left = board.finalists.find((team) => !mine(team));
  const go = (then?: () => void) => () => { dialog.close(); then?.(); };
  return h("div", { class: "thanks", tabindex: -1, role: "status" },
    h("h3", {}, fill(t.saved_title, { team: board.teams[id]!.name })),
    h("p", { class: "score-head" }, h("output", {}, h("strong", {}, points), " ", t.out_of)),
    !left && h("p", {}, t.all_scored),
    h("div", { class: "actions" },
      left && h("button", { class: "button", onclick: go(() => void next(left)) }, fill(t.next_team, { team: board.teams[left]!.name })),
      h("button", { class: left ? "plain" : "button", onclick: go() }, t.back_list)));
}
