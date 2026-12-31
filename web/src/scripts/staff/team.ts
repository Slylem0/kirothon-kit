/** One team in a side sheet: its project, the AI report and, for the jury, the scorer. */
import { $, anchor, fill, h } from "../dom";
import { scorer } from "./judging";
import { action, ai, call, is, panel, pips, rubric, t, when, type Report, type Team } from "./shared";

export async function open(id: string) {
  const { board } = panel, team = board.teams[id]!;
  const judge = is("admin", "jury") && board.judging_open && board.finalists.includes(id);
  const report = h("div", { class: "team" }, h("div", { class: "loading", "aria-hidden": "true" }, h("i"), h("i")));
  const dialog = h("dialog", { "aria-labelledby": "team-name", class: judge && "wide" },
    h("header", {}, h("h2", { id: "team-name" }, team.name),
      judge && h("button", { class: "plain jump", onclick: () => $(".scorer, .thanks", dialog).scrollIntoView({ behavior: "smooth" }) }, t.score_do),
      h("button", { class: "plain", onclick: () => dialog.close() }, t.close)),
    h("div", { class: "sides" }, report)) as HTMLDialogElement;
  dialog.addEventListener("close", () => dialog.remove());
  document.body.append(dialog);
  dialog.showModal();

  const found = team.submission && ai ? await call<Report>("report?team=" + encodeURIComponent(id)).catch(() => undefined) : undefined;
  report.replaceChildren(
    ...[
      team.submission && h("p", { class: "links" }, anchor(team.submission.repo, t.repo),
        team.submission.demo && anchor(team.submission.demo, t.demo), h("span", {}, when(team.submission.at))),
      team.members && h("p", {}, team.members.map((m) => `${m.name} (${m.email})`).join(", ")),
      team.submission?.notes && h("p", {}, `${t.notes}: ${team.submission.notes}`),
      found ? reportView(found, team) : team.submission && ai && h("p", { class: "empty" }, t.no_report),
      is("admin") && h("div", { class: "actions admin" },
        team.submission && ai && teamAction(t.review_again, dialog, async () => { await call("evaluate", { team: id }); return t.review_started; }),
        teamAction(t.new_code, dialog, async () => fill(t.new_code_done, { team: team.name, ...(await call<{ code: string }>("code", { team: id })) }))),
    ].filter((node): node is HTMLElement => Boolean(node)));
  if (judge) report.after(scorer(id, found, dialog, open));
}

function teamAction(label: string, dialog: HTMLDialogElement, run: () => Promise<string>) {
  const button = action(label, run, "plain");
  button.addEventListener("click", () => dialog.close());
  return button;
}

function reportView(report: Report, team: Team) {
  const list = (title: string, items: string[]) => items.length > 0 && h("div", {}, h("h3", {}, title), h("ul", {}, items.map((i) => h("li", {}, i))));
  const fact = (value: unknown) => typeof value === "boolean" ? (value ? t.yes : t.no) : Array.isArray(value) ? value.join(", ")
    : typeof value === "string" ? when(value) : String(value);
  return h("section", { class: "report" },
    report.commit !== team.submission?.commit && h("p", { class: "tag failed" }, t.old_report),
    h("p", { class: "headline" }, report.headline), h("p", {}, report.summary),
    report.alerts.length > 0 && h("div", { class: "alerts" }, h("h3", {}, t.alerts_title),
      h("ul", {}, report.alerts.map((a) => h("li", {}, fill(t.alert[a.code] ?? a.code, a))))),
    h("div", { class: "columns" }, list(t.strengths, report.strengths), list(t.risks, report.risks), list(t.questions, report.questions)),
    h("dl", { class: "marks" }, rubric.filter((c) => report.scores[c.id]).map((c) => {
      const mark = report.scores[c.id]!;
      return h("div", {}, h("dt", {}, h("span", {}, c.name), pips(mark.score), h("strong", {}, `${mark.score}/5`)), h("dd", {}, mark.why, " ",
        h("small", {}, [t.confidence[mark.confidence], mark.unstable && t.unstable, mark.capped_by && fill(t.capped, { file: mark.capped_by }),
          mark.evidence.join(", ")].filter(Boolean).join(". "))));
    })),
    h("details", {}, h("summary", {}, t.facts), h("dl", { class: "facts" }, (Object.keys(t.fact) as (keyof typeof t.fact)[]).map((key) =>
      h("div", {}, h("dt", {}, t.fact[key]), h("dd", {}, fact(report.facts[key])))))));
}
