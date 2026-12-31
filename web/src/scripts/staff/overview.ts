/** The state of the event at a glance. The charts are HTML and SVG, without any library. */
import { fill, h } from "../dom";
import { ai, count, cut, heat, language, mascot, panel, phases, rubric, show, status, t, when, type Filter, type Tab } from "./shared";

const HOUR = 3_600_000;

export function overviewView() {
  return h("div", { class: "overview" }, moment(), funnel(), todo(), arrivals(), ai && marks());
}

/** "Submissions close in 2 days 3 hours", with the server's clock. */
function moment() {
  const skew = new Date(panel.board.now).getTime() - Date.now(), title = h("h2");
  const list = phases.map((phase) => h("li", {}, h("b", {}, phase.name), h("span", {}, when(phase.at, { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" }))));
  const node = h("section", { class: "moment" }, title, h("ol", {}, list), mascot && h("img", { src: `/${mascot}`, alt: "" }));
  const unit = (value: number, name: string) => new Intl.NumberFormat(language, { style: "unit", unit: name, unitDisplay: "long" }).format(value);
  const draw = () => {
    const now = Date.now() + skew, next = phases.findIndex((phase) => new Date(phase.at).getTime() > now);
    list.forEach((item, index) => { item.className = next < 0 || index < next ? "past" : index === next ? "next" : ""; });
    if (next < 0) { title.textContent = fill(t.overview.over, { phase: phases.at(-1)!.name }); return; }
    const left = new Date(phases[next]!.at).getTime() - now, minutes = Math.ceil(left / 60_000);
    const [days, hours] = [Math.floor(minutes / 1440), Math.floor((minutes % 1440) / 60)];
    const time = days ? [unit(days, "day"), hours && unit(hours, "hour")] : [hours && unit(hours, "hour"), unit(minutes % 60, "minute")];
    title.textContent = fill(t.overview.next, { phase: phases[next]!.name, time: time.filter(Boolean).join(" ") });
  };
  draw();
  const timer = setInterval(() => (node.isConnected ? draw() : clearInterval(timer)), 10_000);
  return node;
}

const scoredFinalists = () => panel.board.finalists.filter((id) => panel.board.scores.some((s) => s.team === id));

function funnel() {
  const teams = Object.values(panel.board.teams), finalists = panel.board.finalists.length;
  const steps: [string, number][] = [
    [t.overview.registered, teams.length], [t.overview.submitted, teams.filter((team) => team.submission).length],
    ...(ai ? [[t.overview.reviewed, teams.filter((team) => status(team) === "done").length]] as [string, number][] : []),
    ...(cut ? [[t.overview.finalists, finalists]] as [string, number][] : []), [t.overview.scored, scoredFinalists().length],
  ];
  return h("section", { class: "funnel" }, h("h2", {}, t.overview.funnel), h("ol", {}, steps.map(([name, n], index) => {
    const percent = teams.length ? Math.round((n / teams.length) * 100) : 0;
    return h("li", { "--size": `${percent}%` }, h("span", {}, name), h("strong", {}, n), h("i"),
      h("small", {}, index ? count(t.overview.percent, percent) : count(t.overview.people, teams.reduce((sum, team) => sum + team.size, 0))));
  })));
}

function todo() {
  const { board } = panel, teams = Object.values(board.teams);
  const waiting = teams.filter((team) => status(team) === "waiting").length;
  const items: [string, number, Tab, Filter][] = [
    [t.overview.todo_injection, teams.filter((team) => team.evaluation?.injection).length, "teams", "alerts"],
    [t.overview.todo_failed, teams.filter((team) => status(team) === "failed").length, "teams", "failed"],
    [t.overview.todo_waiting, waiting, "teams", "waiting"],
    [t.overview.todo_unscored, board.judging_open ? board.finalists.length - scoredFinalists().length : 0, "judging", "all"],
  ];
  const open = items.filter(([, n]) => n > 0);
  return h("section", { class: "todo" }, h("h2", {}, t.overview.todo), open.length
    ? h("ul", {}, open.map(([text, n, tab, filter]) => h("li", {}, h("button", { onclick: () => show(tab, filter) }, count(text, n)))))
    : h("p", { class: "empty" }, t.overview.nothing));
}

function svg(tag: string, props: Record<string, string>, ...children: Node[]) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, value] of Object.entries(props)) node.setAttribute(key, value);
  node.append(...children);
  return node;
}

/** Two running totals over time. A range input on top gives the pointer, the finger and the keyboard the same reading. */
function arrivals() {
  const teams = Object.values(panel.board.teams), title = h("h2", {}, t.overview.arrivals);
  if (!teams.length) return h("section", { class: "arrivals" }, title, h("p", { class: "empty" }, t.overview.arrivals_empty));
  const times = (list: (string | undefined)[]) => list.filter(Boolean).map((at) => new Date(at!).getTime()).sort((a, b) => a - b);
  const registered = times(teams.map((team) => team.at)), submitted = times(teams.map((team) => team.submission?.at));
  const last = Math.max(registered.at(-1)!, submitted.at(-1) ?? 0);
  const start = registered[0]!, end = Math.max(last, start + HOUR), top = teams.length;
  const x = (time: number) => ((time - start) / (end - start)) * 100, y = (n: number) => 100 - (n / top) * 100;
  const until = (list: number[], time: number) => list.filter((at) => at <= time).length;
  const line = (list: number[]) => "M0,100" + list.map((at, index) => `H${x(at)}V${y(index + 1)}`).join("") + "H100";

  const stops = [...new Set([...registered, ...submitted])].sort((a, b) => a - b);
  const reading = h("p", { class: "reading" }), cursor = h("i", { class: "cursor" });
  const range = h("input", { type: "range", min: 0, max: stops.length - 1, "aria-label": t.overview.arrivals }) as HTMLInputElement;
  const read = (index: number) => {
    const time = stops[index]!;
    const text = fill(t.overview.arrivals_now, { time: when(time), teams: until(registered, time), submissions: until(submitted, time) });
    range.value = String(index);
    range.setAttribute("aria-valuetext", text);
    reading.textContent = text;
    cursor.style.setProperty("--x", `${x(time)}%`);
  };
  range.addEventListener("input", () => read(Number(range.value)));
  range.addEventListener("pointermove", (event) => {
    const box = range.getBoundingClientRect(), time = start + ((event.clientX - box.left) / box.width) * (end - start);
    read(Math.max(0, stops.findLastIndex((stop) => stop <= time)));
  });
  read(stops.length - 1);

  const label = (name: string, n: number, kind: string) => h("span", { class: kind, "--y": `${y(n)}%` }, h("b", {}, n), " ", name);
  // The two labels would touch when the totals are close, so then they go in one line above and below.
  const close = y(submitted.length) - y(top) < 16;
  const days = end - start > 24 * HOUR;
  const mark = (time: number) => when(time, days ? { month: "short", day: "numeric" } : { timeStyle: "short" });
  return h("section", { class: "arrivals" }, title, reading,
    h("div", { class: close ? "plot close" : "plot" },
      h("div", { class: "area" }, svg("svg", { viewBox: "0 0 100 100", preserveAspectRatio: "none", "aria-hidden": "true" },
        svg("path", { class: "fill", d: line(submitted) + "V100Z" }), svg("path", { class: "teams", d: line(registered) }), svg("path", { class: "submissions", d: line(submitted) })) as unknown as HTMLElement,
        cursor, range),
      h("div", { class: "ends", "aria-hidden": "true" }, label(t.overview.registered, top, "teams"), label(t.overview.submitted, submitted.length, "submissions")),
      h("div", { class: "axis", "aria-hidden": "true" }, h("span", {}, mark(start)), h("span", {}, mark((start + end) / 2)), h("span", {}, mark(end)))));
}

/** How many projects got each score in each criterion. */
function marks() {
  const rows = panel.board.ranking, title = h("h2", {}, t.overview.marks);
  if (!rows.length) return h("section", { class: "spread" }, title, h("p", { class: "empty" }, t.overview.marks_empty));
  const list = rubric.filter((c) => c.ai);
  const counts = list.map((c) => [1, 2, 3, 4, 5].map((n) => rows.filter((row) => row.scores[c.id] === n).length));
  const most = Math.max(...counts.flat());
  const average = new Intl.NumberFormat(language, { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  return h("section", { class: "spread" }, title, h("p", {}, t.overview.marks_help), h("table", {},
    h("thead", {}, h("tr", {}, h("td"), [1, 2, 3, 4, 5].map((n) => h("th", { scope: "col" }, n)), h("th", { scope: "col" }, t.overview.average))),
    h("tbody", {}, list.map((c, index) => h("tr", {}, h("th", { scope: "row" }, c.name),
      counts[index]!.map((n) => h("td", {}, heat(n, n / most))),
      h("td", {}, h("strong", {}, average.format(rows.reduce((sum, row) => sum + (row.scores[c.id] ?? 0), 0) / rows.length))))))));
}
