/** Teams and ranking. */
import { anchor, h } from "../dom";
import { ai, count, cut, heat, is, panel, rubric, status, t, table, tag, type Criterion, type Filter, type Team } from "./shared";
import { open } from "./team";

const opener = (id: string) => h("button", { class: "name", onclick: () => open(id) }, panel.board.teams[id]!.name);
const matches = (team: Team, filter: Filter) =>
  filter === "all" || (filter === "alerts" ? Boolean(team.evaluation?.alerts) : status(team) === filter);

export function teamsView() {
  const teams = Object.entries(panel.board.teams);
  const body = h("div"), chips = h("div", { class: "chips", role: "group", "aria-label": t.state });
  const draw = () => {
    chips.replaceChildren(...(["all", "none", "off", "waiting", "queued", "done", "failed", "alerts"] as const).flatMap((filter) => {
      const n = teams.filter(([, team]) => matches(team, filter)).length;
      const label = filter === "all" ? t.all : filter === "alerts" ? t.alerts_title : t.states[filter];
      return n || filter === "all" || filter === panel.filter ? [h("button", {
        id: `chip-${filter}`, "aria-pressed": String(filter === panel.filter),
        onclick: () => { panel.filter = filter; draw(); document.getElementById(`chip-${filter}`)?.focus(); },
      }, label, " ", h("b", {}, n))] : [];
    }));
    const rows = teams
      .filter(([, team]) => matches(team, panel.filter)
        && JSON.stringify([team.name, team.members]).toLowerCase().includes(panel.search.toLowerCase()))
      .map(([id, team]) => [
        opener(id), team.size,
        team.submission ? anchor(team.submission.repo, team.submission.repo.replace("https://github.com/", "")) : "",
        tag(team), team.evaluation?.total ?? "",
        team.evaluation?.alerts ? h("span", { class: team.evaluation.injection ? "tag failed" : "tag" }, count(t.alerts, team.evaluation.alerts)) : "",
      ]);
    body.replaceChildren(table([t.team, t.members, t.project, t.state, t.ai_score, t.alerts_title], rows, t.empty_teams));
  };
  draw();
  return h("section", {}, h("div", { class: "filters" }, h("label", { class: "search" }, t.search, h("input", {
    type: "search", value: panel.search, oninput: (event: Event) => { panel.search = (event.target as HTMLInputElement).value; draw(); },
  })), chips), body);
}

/** The total as a bar, so distances between teams are visible. */
const bar = (total: number) => h("span", { class: "total", "--size": `${total}%` }, h("strong", {}, total), h("i"));
const names = (list: Criterion[]) => list.map((c) => c.name);
const marks = (scores: Record<string, number>, list: Criterion[]) => list.map((c) => heat(scores[c.id] ?? "", (scores[c.id] ?? 0) / 5));

export function rankingView() {
  const { board } = panel, scored = rubric.filter((c) => c.ai);
  return h("section", {},
    is("admin") && h("h2", {}, t.final),
    is("admin") && table([t.place, t.team, t.total, t.judges, ...names(rubric)],
      board.final.map((r) => [r.place, opener(r.team), bar(r.total), r.judges!, ...marks(r.scores, rubric)]), t.final_empty),
    ai && h("h2", {}, t.ai_ranking),
    ai && table([t.place, t.team, t.total, t.state, ...names(scored)],
      board.ranking.map((r) => [r.place, opener(r.team), bar(r.total),
        cut && board.finalists.includes(r.team) ? h("span", { class: "tag done" }, t.finalist) : "",
        ...marks(r.scores, scored)]), t.empty_ranking));
}

export function download() {
  const { board } = panel;
  // A quote before = + - @ stops spreadsheets from running a team name as a formula.
  const cell = (value: unknown) => {
    const text = String(value ?? "");
    return `"${(typeof value === "string" && /^[=+\-@\t\r]/.test(text) ? "'" + text : text).replaceAll('"', '""')}"`;
  };
  const rows = [[t.team, t.members, t.email, t.repo, "commit", t.state, t.ai_ranking, t.ai_score, t.final, t.total],
    ...Object.entries(board.teams).map(([id, team]) => {
      const first = board.ranking.find((r) => r.team === id), last = board.final.find((r) => r.team === id);
      return [team.name, team.members!.map((m) => m.name).join(", "), team.members!.map((m) => m.email).join(", "),
        team.submission?.repo, team.submission?.commit, t.states[status(team)], first?.place, first?.total, last?.place, last?.total];
    })];
  const url = URL.createObjectURL(new Blob(["\ufeff" + rows.map((r) => r.map(cell).join(",")).join("\r\n")], { type: "text/csv" }));
  h("a", { href: url, download: "teams.csv" }).click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
