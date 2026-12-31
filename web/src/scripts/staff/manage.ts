/** What only an admin can do. */
import { $, fill, h } from "../dom";
import { action, ai, call, count, cut, emails, panel, t } from "./shared";
import { download } from "./tables";

export function manageView() {
  const { board } = panel;
  const part = (title: string, help: string, ...content: (HTMLElement | false)[]) =>
    h("section", { class: "task" }, h("div", {}, h("h2", {}, title), h("p", {}, help)), h("div", { class: "actions" }, content));
  const pick = (label: string, ids: string[]) => h("label", {}, label,
    h("select", {}, ids.map((id) => h("option", { value: id }, board.teams[id]!.name))));
  const out = pick(t.swap_out, board.finalists);
  const into = pick(t.swap_in, Object.keys(board.teams).filter((id) => board.teams[id]!.submission && !board.finalists.includes(id)));
  const chosen = (label: HTMLElement) => $<HTMLSelectElement>("select", label).value;
  return h("div", { class: "tasks" },
    ai && part(t.review_pending, t.review_pending_help, action(t.review_pending, async () =>
      count(t.started, (await call<{ started: number }>("evaluate", {})).started))),
    cut && part(t.swap, t.swap_help, out, into,
      action(t.swap_do, async () => { await call("swap", { out: chosen(out), in: chosen(into) }); return t.swap_done; }),
      board.swaps.length > 0 && action(t.swap_reset, async () => { await call("swap", { reset: true }); return t.swap_done; }, "plain")),
    part(t.publish, t.publish_help,
      action(board.published ? t.publish_again : t.publish_do, async () => { await call("publish", { published: true }); return t.published; }),
      board.published && action(t.unpublish, async () => { await call("publish", { published: false }); return t.unpublished; }, "plain")),
    ai && emails && part(t.feedback, `${t.feedback_help} ${count(t.feedback_count, board.emails_sent)}.`,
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
