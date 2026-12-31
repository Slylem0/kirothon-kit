/** What every part of the staff panel uses: its data, its state and small pieces of interface. */
import type { Words } from "../../lib/event";
import { $, api, data, explain, fill, h } from "../dom";
import { token } from "../session";

export interface Criterion { id: string; weight: number; ai: boolean; name: string; guide: string }
interface Submission { repo: string; commit: string; demo: string; notes: string; at: string }
interface Evaluation { status: "waiting" | "queued" | "done" | "failed"; commit: string; total?: number; headline?: string; alerts?: number; injection?: boolean }
export interface Team { name: string; size: number; at: string; members?: { name: string; email: string }[]; submission: Submission | null; evaluation: Evaluation | null }
interface Row { team: string; place: number; total: number; scores: Record<string, number>; judges?: number }
interface Score { team: string; judge: string; scores: Record<string, number>; comment: string }
export interface Dashboard {
  now: string; user: { id: string; roles: string[] }; teams: Record<string, Team>; ranking: Row[]; finalists: string[]; final: Row[];
  scores: Score[]; swaps: object[]; published: boolean; judging_open: boolean; emails_sent: number;
}
export interface Report {
  headline: string; summary: string; strengths: string[]; risks: string[]; questions: string[]; commit: string; at: string;
  scores: Record<string, { score: number; why: string; evidence: string[]; confidence: "high" | "medium" | "low"; unstable: boolean; capped_by?: string }>;
  alerts: { code: keyof Words["staff"]["alert"]; where?: string; quote?: string; text?: string }[];
  facts: Record<string, unknown>;
}
export type Tab = keyof Words["staff"]["tabs"];
export type Filter = "all" | "none" | "off" | "waiting" | "queued" | "done" | "failed" | "alerts";

export const { t, errors, rubric, language, timezone, phases, ai, cut, emails, mascot } = data<{
  t: Words["staff"]; errors: Record<string, string>; rubric: Criterion[]; language: string; timezone: string;
  phases: { name: string; at: string }[]; ai: boolean; cut: boolean; emails: boolean; mascot: string;
}>();

/** main.ts fills in load and render. They live here so that no part has to import main.ts. */
export const panel = {
  board: undefined as unknown as Dashboard, tab: undefined as Tab | undefined, filter: "all" as Filter, search: "",
  load: async () => {}, render: () => {},
};

export const is = (...roles: string[]) => panel.board.user.roles.some((role) => roles.includes(role));
export const call = <T>(path: string, body?: unknown) => api<T>(`staff/${path}`, body, token());
export const when = (value: string | number, options: Intl.DateTimeFormatOptions = { dateStyle: "medium", timeStyle: "short" }) =>
  new Intl.DateTimeFormat(language, { ...options, timeZone: timezone }).format(new Date(value));
export const show = (tab: Tab, filter: Filter = "all") => { panel.tab = tab; panel.filter = filter; panel.search = ""; panel.render(); };
export const notice = (text: string) => { $("#notice").textContent = text; };
export const mine = (id: string) => panel.board.scores.find((s) => s.team === id && s.judge === panel.board.user.id);
/** The same sum as backend/kirothon/scoring.py. */
export const total = (scores: Record<string, number>) =>
  Math.round(rubric.reduce((sum, c) => sum + ((scores[c.id] ?? 0) * c.weight) / 5, 0) * 10) / 10;

/** Button that runs an admin action, reloads the panel and says what happened. */
export const action = (label: string, run: () => Promise<string>, kind = "button") => h("button", {
  class: kind,
  onclick: async (event: Event) => {
    const button = event.currentTarget as HTMLButtonElement;
    button.disabled = true;
    try {
      const text = await run();
      await panel.load();
      notice(text);
    } catch (error) {
      notice(explain(error, errors));
    } finally {
      button.disabled = false;
    }
  },
}, label);

export type Cell = string | number | HTMLElement | null;
export function table(head: string[], rows: Cell[][], empty: string) {
  if (!rows.length) return h("p", { class: "empty" }, empty);
  return h("div", { class: "scroll", tabindex: 0 }, h("table", {},
    h("thead", {}, h("tr", {}, head.map((name) => h("th", { scope: "col" }, name)))),
    h("tbody", {}, rows.map((cells) => h("tr", {}, cells.map((cell, index) => h("td", { "data-label": head[index] }, cell)))))));
}

export const status = (team: Team) => !team.submission ? "none" : !ai ? "off" : (team.evaluation?.status ?? "waiting");
export const tag = (team: Team) => h("span", { class: `tag ${status(team)}` }, t.states[status(team)]);
/** A number on a background of the primary color: the higher the share, the stronger. */
export const heat = (value: string | number, share: number) => h("span", { class: "heat", "--share": `${Math.round(share * 60)}%` }, value);
export const pips = (score: number) => h("span", { class: "pips", "aria-hidden": "true" }, [1, 2, 3, 4, 5].map((n) => h("i", { class: n <= score && "on" })));
export const count = (template: string, n: number) => fill(template, { n });
