/** The staff panel: loads the data, keeps it fresh and shows one tab. Each tab has its own file here. */
import { $, ApiError, explain, h } from "../dom";
import { signOut, token } from "../session";
import { hideEntry, showSignIn, startEntry } from "./entry";
import { judgingView } from "./judging";
import { manageView } from "./manage";
import { overviewView } from "./overview";
import { call, errors, is, panel, t, when, type Dashboard, type Tab } from "./shared";
import { rankingView, teamsView } from "./tables";

const REFRESH = 30_000;
const VIEWS: Record<Tab, () => HTMLElement> = {
  overview: overviewView, teams: teamsView, ranking: rankingView, judging: judgingView, manage: manageView,
};
const root = $("#staff");
let seen = "";

const leave = () => { signOut(); panel.tab = undefined; showSignIn(); };
const exit = () => h("button", { class: "plain", onclick: leave }, t.sign_out);
/** The data without the clock, to know if something changed. */
const print = (board: Dashboard) => JSON.stringify({ ...board, now: "" });

panel.load = async () => {
  try {
    panel.board = await call<Dashboard>("dashboard");
  } catch (error) {
    if (error instanceof ApiError && error.message === "sign_in") { signOut(); showSignIn(errors.sign_in); return; }
    hideEntry();
    root.replaceChildren(h("section", { class: "sheet" }, h("h1", { class: "unseen" }, t.title), h("p", { role: "alert" }, explain(error, errors)),
      h("div", { class: "actions" }, h("button", { class: "button", onclick: panel.load }, t.refresh), exit())));
    return;
  }
  panel.render();
};

panel.render = () => {
  const tabs: Tab[] = [
    ...(is("admin", "staff") ? ["overview", "teams", "ranking"] as const : []),
    ...(is("admin", "jury") ? ["judging"] as const : []), ...(is("admin") ? ["manage"] as const : []),
  ];
  const tab = panel.tab = panel.tab && tabs.includes(panel.tab) ? panel.tab : tabs[0]!;
  seen = print(panel.board);
  hideEntry();
  keepFocus(() => root.replaceChildren(h("div", { class: "panel" }, h("h1", { class: "unseen" }, t.title),
    h("div", { class: "bar" },
      h("nav", { "aria-label": t.title }, tabs.map((name) => h("button", {
        "aria-current": name === tab ? "page" : undefined, onclick: () => { panel.tab = name; panel.filter = "all"; panel.render(); },
      }, t.tabs[name]))),
      h("div", {}, h("span", { class: "live", id: "live", title: t.live_help }, `${t.live}, ${when(panel.board.now, { timeStyle: "short" })}`),
        h("span", {}, panel.board.user.id), h("button", { class: "plain", onclick: panel.load }, t.refresh), exit())),
    h("p", { class: "message", role: "status", id: "notice" }),
    VIEWS[tab]())));
};

/** Draws again without taking the keyboard away from the button that the person is on. */
function keepFocus(draw: () => void) {
  const all = () => [...root.querySelectorAll<HTMLElement>("button, a, summary, input")];
  const name = (node: HTMLElement) => node.tagName + node.id + node.textContent;
  const now = document.activeElement as HTMLElement | null;
  const found = now && root.contains(now) ? name(now) : "";
  const turn = found ? all().filter((node) => name(node) === found).indexOf(now!) : -1;
  draw();
  if (turn >= 0) all().filter((node) => name(node) === found)[turn]?.focus({ preventScroll: true });
}

/** Refreshes by itself, but never while someone writes, scores or prepares a change. */
async function refresh() {
  const busy = () => document.hidden || !token() || !$("#live") || $("dialog") || panel.tab === "manage"
    || document.activeElement?.matches("input:not([type=range]), select, textarea");
  if (busy()) return;
  try {
    const board = await call<Dashboard>("dashboard");
    if (busy()) return;
    panel.board = board;
    const live = $("#live");
    live.classList.remove("off");
    live.textContent = `${t.live}, ${when(board.now, { timeStyle: "short" })}`;
    if (print(board) !== seen) panel.render();
  } catch (error) {
    if (error instanceof ApiError && error.message === "sign_in") { signOut(); showSignIn(errors.sign_in); return; }
    const live = $("#live");
    if (live) { live.classList.add("off"); live.textContent = t.offline; }
  }
}
setInterval(refresh, REFRESH);
document.addEventListener("visibilitychange", () => void refresh());

if (!await startEntry()) {
  if (token()) await panel.load();
  else showSignIn();
}
