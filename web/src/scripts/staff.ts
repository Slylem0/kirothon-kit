import type { Words } from "../lib/event";
import { $, anchor, api, ApiError, data, explain, fill, h, onSend } from "./dom";
import { config, newPassword, saveToken, signIn, signOut, token } from "./session";

interface Criterion { id: string; weight: number; ai: boolean; name: string; guide: string }
interface Submission { repo: string; commit: string; demo: string; notes: string; at: string }
interface Evaluation { status: "waiting" | "queued" | "done" | "failed"; commit: string; total?: number; headline?: string; alerts?: number; injection?: boolean }
interface Team { name: string; size: number; at: string; members?: { name: string; email: string }[]; submission: Submission | null; evaluation: Evaluation | null }
interface Row { team: string; place: number; total: number; scores: Record<string, number>; judges?: number }
interface Score { team: string; judge: string; scores: Record<string, number>; comment: string }
interface Dashboard {
  user: { id: string; roles: string[] }; teams: Record<string, Team>; ranking: Row[]; finalists: string[]; final: Row[];
  scores: Score[]; swaps: object[]; published: boolean; judging_open: boolean; emails_sent: number;
}
interface Report {
  headline: string; summary: string; strengths: string[]; risks: string[]; questions: string[]; commit: string; at: string;
  scores: Record<string, { score: number; why: string; evidence: string[]; confidence: "high" | "medium" | "low"; unstable: boolean; capped_by?: string }>;
  alerts: { code: keyof Words["staff"]["alert"]; where?: string; quote?: string; text?: string }[];
  facts: Record<string, unknown>;
}
type Tab = keyof Words["staff"]["tabs"];

const { t, errors, rubric, language, timezone, ai, cut, emails } = data<{
  t: Words["staff"]; errors: Record<string, string>; rubric: Criterion[]; language: string; timezone: string;
  ai: boolean; cut: boolean; emails: boolean;
}>();
const root = $("#staff");
let board: Dashboard, tab: Tab | undefined, search = "";

const is = (...roles: string[]) => board.user.roles.some((role) => roles.includes(role));
const call = <T>(path: string, body?: unknown) => api<T>(`staff/${path}`, body, token());
const when = (value: string) =>
  new Intl.DateTimeFormat(language, { dateStyle: "medium", timeStyle: "short", timeZone: timezone }).format(new Date(value));

// --- Sign in -----------------------------------------------------------------

function form(title: string, help: string, button: string, fields: HTMLElement[], send: (values: FormData) => Promise<void>) {
  const node = h("form", { class: "sheet" }, h("h1", {}, title), help && h("p", {}, help), fields,
    h("p", { class: "message", role: "alert" }), h("button", { class: "button" }, button)) as HTMLFormElement;
  onSend(node, button, errors, send);
  root.replaceChildren(node);
  node.querySelector("input")?.focus();
}

function showSignIn() {
  if (config.demo) {
    root.replaceChildren(h("section", { class: "sheet" }, h("h1", {}, t.sign_in), h("p", {}, t.demo_help),
      h("div", { class: "actions" }, (["admin", "jury", "staff"] as const).map((role) => h("button", {
        class: "button", onclick: () => { saveToken(`demo-${role}`); tab = undefined; void load(); },
      }, fill(t.demo_as, { role: t.roles[role] }))))));
    return;
  }
  form(t.sign_in, "", t.sign_in, [
    h("label", {}, t.email, h("input", { name: "email", type: "email", required: true, autocomplete: "username" })),
    h("label", {}, t.password, h("input", { name: "password", type: "password", required: true, autocomplete: "current-password" })),
  ], async (values) => {
    const email = String(values.get("email")).trim().toLowerCase();
    const session = await signIn(email, String(values.get("password")));
    if (!session) return load();
    form(t.new_password, t.new_password_help, t.save_password, [
      h("label", {}, t.new_password, h("input", { name: "password", type: "password", required: true, minlength: 12, autocomplete: "new-password" })),
    ], async (next) => { await newPassword(email, String(next.get("password")), session); await load(); });
  });
}

// --- Panel -------------------------------------------------------------------

async function load() {
  try {
    board = await call<Dashboard>("dashboard");
  } catch (error) {
    if (error instanceof ApiError && error.message === "sign_in") { signOut(); showSignIn(); return; }
    root.replaceChildren(h("section", { class: "sheet" }, h("p", { role: "alert" }, explain(error, errors)),
      h("div", { class: "actions" }, h("button", { class: "button", onclick: load }, t.refresh), exit())));
    return;
  }
  render();
}

const exit = () => h("button", { class: "plain", onclick: () => { signOut(); showSignIn(); } }, t.sign_out);

function render() {
  const tabs: Tab[] = [
    ...(is("admin", "staff") ? ["teams", "ranking"] as const : []),
    ...(is("admin", "jury") ? ["judging"] as const : []), ...(is("admin") ? ["manage"] as const : []),
  ];
  tab = tab && tabs.includes(tab) ? tab : tabs[0]!;
  const views = { teams: teamsView, ranking: rankingView, judging: judgingView, manage: manageView };
  root.replaceChildren(h("div", { class: "panel" }, h("h1", { class: "unseen" }, t.title),
    h("div", { class: "bar" },
      h("nav", { "aria-label": t.title }, tabs.map((name) => h("button", {
        "aria-current": name === tab ? "page" : undefined, onclick: () => { tab = name; render(); },
      }, t.tabs[name]))),
      h("div", {}, h("span", {}, board.user.id), h("button", { class: "plain", onclick: load }, t.refresh), exit())),
    h("p", { class: "message", role: "status", id: "notice" }),
    views[tab]()));
}

const notice = (text: string) => { $("#notice").textContent = text; };

/** Button that runs an admin action, reloads the panel and says what happened. */
const action = (label: string, run: () => Promise<string>, kind = "button") => h("button", {
  class: kind,
  onclick: async (event: Event) => {
    const button = event.currentTarget as HTMLButtonElement;
    button.disabled = true;
    try {
      const text = await run();
      await load();
      notice(text);
    } catch (error) {
      notice(explain(error, errors));
    } finally {
      button.disabled = false;
    }
  },
}, label);

function table(head: string[], rows: (string | number | HTMLElement | null)[][], empty: string) {
  if (!rows.length) return h("p", { class: "empty" }, empty);
  return h("div", { class: "scroll", tabindex: 0 }, h("table", {},
    h("thead", {}, h("tr", {}, head.map((name) => h("th", { scope: "col" }, name)))),
    h("tbody", {}, rows.map((cells) => h("tr", {}, cells.map((cell, index) => h("td", { "data-label": head[index] }, cell)))))));
}

const opener = (id: string) => h("button", { class: "name", onclick: () => open(id) }, board.teams[id]!.name);

function state(team: Team) {
  const found = !team.submission ? "none" : !ai ? "off" : (team.evaluation?.status ?? "waiting");
  return h("span", { class: `tag ${found}` }, t.states[found]);
}

function teamsView() {
  const body = h("div");
  const draw = () => {
    const rows = Object.entries(board.teams)
      .filter(([, team]) => JSON.stringify([team.name, team.members]).toLowerCase().includes(search.toLowerCase()))
      .map(([id, team]) => [
        opener(id), team.size,
        team.submission ? anchor(team.submission.repo, team.submission.repo.replace("https://github.com/", "")) : "",
        state(team), team.evaluation?.total ?? "",
        team.evaluation?.alerts ? h("span", { class: team.evaluation.injection ? "tag failed" : "tag" }, fill(t.alerts, { n: team.evaluation.alerts })) : "",
      ]);
    body.replaceChildren(table([t.team, t.members, t.project, t.state, t.ai_score, t.alerts_title], rows, t.empty_teams));
  };
  draw();
  return h("section", {}, h("label", { class: "search" }, t.search, h("input", {
    type: "search", value: search, oninput: (event: Event) => { search = (event.target as HTMLInputElement).value; draw(); },
  })), body);
}

function rankingView() {
  const names = (list: Criterion[]) => list.map((c) => c.name);
  const scored = rubric.filter((c) => c.ai);
  return h("section", {},
    is("admin") && h("h2", {}, t.final),
    is("admin") && table([t.place, t.team, t.total, t.judges, ...names(rubric)],
      board.final.map((r) => [r.place, opener(r.team), h("strong", {}, r.total), r.judges!, ...rubric.map((c) => r.scores[c.id]!)]), t.final_empty),
    ai && h("h2", {}, t.ai_ranking),
    ai && table([t.place, t.team, t.total, t.state, ...names(scored)],
      board.ranking.map((r) => [r.place, opener(r.team), h("strong", {}, r.total),
        cut && board.finalists.includes(r.team) ? h("span", { class: "tag done" }, t.finalist) : "",
        ...scored.map((c) => r.scores[c.id]!)]), t.empty_ranking));
}

const mine = (id: string) => board.scores.find((s) => s.team === id && s.judge === board.user.id);

function judgingView() {
  return h("section", {},
    !board.judging_open && h("p", { class: "empty" }, t.judging_closed),
    board.finalists.length ? h("ul", { class: "finalists" }, board.finalists.map((id) => h("li", {},
      h("button", { onclick: () => open(id) },
        h("strong", {}, board.teams[id]!.name),
        h("span", {}, board.teams[id]!.evaluation?.headline ?? board.teams[id]!.submission!.repo.replace("https://github.com/", "")),
        h("span", { class: mine(id) ? "tag done" : "tag" }, mine(id) ? t.scored : t.pending)))))
      : h("p", { class: "empty" }, t.empty_judging));
}

function manageView() {
  const part = (title: string, help: string, ...content: (HTMLElement | false)[]) =>
    h("section", { class: "task" }, h("h2", {}, title), h("p", {}, help), h("div", { class: "actions" }, content));
  const pick = (label: string, ids: string[]) => h("label", {}, label,
    h("select", {}, ids.map((id) => h("option", { value: id }, board.teams[id]!.name)))) as HTMLLabelElement;
  const out = pick(t.swap_out, board.finalists);
  const into = pick(t.swap_in, Object.keys(board.teams).filter((id) => board.teams[id]!.submission && !board.finalists.includes(id)));
  const chosen = (label: HTMLElement) => $<HTMLSelectElement>("select", label).value;
  return h("div", { class: "tasks" },
    ai && part(t.review_pending, t.review_pending_help, action(t.review_pending, async () =>
      fill(t.started, { n: (await call<{ started: number }>("evaluate", {})).started }))),
    cut && part(t.swap, t.swap_help, out, into,
      action(t.swap_do, async () => { await call("swap", { out: chosen(out), in: chosen(into) }); return t.swap_done; }),
      board.swaps.length > 0 && action(t.swap_reset, async () => { await call("swap", { reset: true }); return t.swap_done; }, "plain")),
    part(t.publish, t.publish_help,
      action(board.published ? t.publish_again : t.publish_do, async () => { await call("publish", { published: true }); return t.published; }),
      board.published && action(t.unpublish, async () => { await call("publish", { published: false }); return t.unpublished; }, "plain")),
    ai && emails && part(t.feedback, `${t.feedback_help} ${fill(t.feedback_count, { n: board.emails_sent })}.`,
      action(t.feedback_test, () => sendFeedback(true), "plain"), action(t.feedback_do, () => sendFeedback(false))),
    part(t.export, t.export_help, h("button", { class: "button", onclick: download }, t.export_do)));
}

async function sendFeedback(test: boolean) {
  let sent = 0, failed = 0, left = 0, before = Infinity;
  do {
    const result = await call<{ sent: number; failed: number; left: number }>("feedback", { test });
    [sent, failed, before, left] = [sent + result.sent, failed + result.failed, left || Infinity, result.left];
  } while (left > 0 && left < before);
  return fill(t.feedback_done, { sent, failed });
}

function download() {
  // A quote before = + - @ stops spreadsheets from running a team name as a formula.
  const cell = (value: unknown) => {
    const text = String(value ?? "");
    return `"${(typeof value === "string" && /^[=+\-@\t\r]/.test(text) ? "'" + text : text).replaceAll('"', '""')}"`;
  };
  const rows = [[t.team, t.members, t.email, t.repo, "commit", t.state, t.ai_ranking, t.ai_score, t.final, t.total],
    ...Object.entries(board.teams).map(([id, team]) => {
      const first = board.ranking.find((r) => r.team === id), last = board.final.find((r) => r.team === id);
      return [team.name, team.members!.map((m) => m.name).join(", "), team.members!.map((m) => m.email).join(", "),
        team.submission?.repo, team.submission?.commit, state(team).textContent, first?.place, first?.total, last?.place, last?.total];
    })];
  const url = URL.createObjectURL(new Blob(["\ufeff" + rows.map((r) => r.map(cell).join(",")).join("\r\n")], { type: "text/csv" }));
  h("a", { href: url, download: "teams.csv" }).click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

// --- One team ----------------------------------------------------------------

async function open(id: string) {
  const team = board.teams[id]!, body = h("div", { class: "team" });
  const dialog = h("dialog", { "aria-labelledby": "team-name" },
    h("header", {}, h("h2", { id: "team-name" }, team.name), h("button", { class: "plain", onclick: () => dialog.close() }, t.close)),
    body) as HTMLDialogElement;
  dialog.addEventListener("close", () => dialog.remove());
  document.body.append(dialog);
  dialog.showModal();

  let report: Report | undefined;
  if (team.submission && ai) report = await call<Report>("report?team=" + encodeURIComponent(id)).catch(() => undefined);
  const judge = is("admin", "jury") && board.judging_open && board.finalists.includes(id);
  body.append(
    ...[
      team.submission && h("p", { class: "links" }, anchor(team.submission.repo, t.repo),
        team.submission.demo && anchor(team.submission.demo, t.demo), h("span", {}, when(team.submission.at))),
      team.members && h("p", {}, team.members.map((m) => `${m.name} (${m.email})`).join(", ")),
      team.submission?.notes && h("p", {}, `${t.notes}: ${team.submission.notes}`),
      report ? reportView(report, team) : team.submission && ai && h("p", { class: "empty" }, t.no_report),
      judge && scoreForm(id, report, dialog),
      is("admin") && h("div", { class: "actions admin" },
        team.submission && ai && teamAction(t.review_again, dialog, async () => { await call("evaluate", { team: id }); return t.review_started; }),
        teamAction(t.new_code, dialog, async () => fill(t.new_code_done, { team: team.name, ...(await call<{ code: string }>("code", { team: id })) }))),
    ].filter((node): node is HTMLElement => Boolean(node)));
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
      return h("div", {}, h("dt", {}, c.name, h("strong", {}, `${mark.score}/5`)), h("dd", {}, mark.why, " ",
        h("small", {}, [t.confidence[mark.confidence], mark.unstable && t.unstable, mark.capped_by && fill(t.capped, { file: mark.capped_by }),
          mark.evidence.join(", ")].filter(Boolean).join(". "))));
    })),
    h("details", {}, h("summary", {}, t.facts), h("dl", { class: "facts" }, (Object.keys(t.fact) as (keyof typeof t.fact)[]).map((key) =>
      h("div", {}, h("dt", {}, t.fact[key]), h("dd", {}, fact(report.facts[key])))))));
}

function scoreForm(id: string, report: Report | undefined, dialog: HTMLDialogElement) {
  const saved = mine(id);
  const node = h("form", { class: "scores", novalidate: true }, h("h3", {}, t.your_scores),
    rubric.map((c) => h("fieldset", {}, h("legend", {}, c.name), h("p", {}, c.guide),
      h("div", { class: "scale" }, [1, 2, 3, 4, 5].map((n) => h("label", {},
        h("input", { type: "radio", name: c.id, value: n, checked: saved?.scores[c.id] === n }), h("span", {}, n))),
      report?.scores[c.id] && h("small", {}, fill(t.suggested, { n: report.scores[c.id]!.score }))))),
    h("label", {}, t.comment, h("textarea", { name: "comment", rows: 3, maxlength: 1000, value: saved?.comment ?? "" })),
    h("p", { class: "message", role: "alert" }), h("button", { class: "button" }, t.save)) as HTMLFormElement;
  onSend(node, t.save, errors, async (values) => {
    const scores = Object.fromEntries(rubric.map((c) => [c.id, Number(values.get(c.id))]));
    await call("score", { team: id, scores, comment: values.get("comment") });
    dialog.close();
    await load();
    notice(t.saved);
  });
  return node;
}

if (token()) await load();
else showSignIn();
