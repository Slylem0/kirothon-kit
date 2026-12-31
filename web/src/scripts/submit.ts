import { $, api, data, fill, onSend } from "./dom";

const { t, errors } = data<{ t: Record<string, string>; errors: Record<string, string> }>();
const form = $<HTMLFormElement>("#form");

onSend(form, t.sending!, errors, async (values) => {
  const result = await api<{ repo: string; commit: string; by_hand: boolean }>("submit", Object.fromEntries(values));
  const done = $("#done");
  $("p", done).textContent = fill(t.done_help!, {
    commit: result.commit.slice(0, 7), repo: result.repo.replace("https://github.com/", ""),
  });
  if (result.by_hand) done.append(Object.assign(document.createElement("p"), { textContent: t.by_hand! }));
  form.hidden = true;
  done.hidden = false;
  done.focus();
});
