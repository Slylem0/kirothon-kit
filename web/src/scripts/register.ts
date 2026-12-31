import { $, api, data, fill, h, onSend } from "./dom";

const { t, errors, min, max } = data<{ t: Record<string, string>; errors: Record<string, string>; min: number; max: number }>();
const list = $("#members"), add = $<HTMLButtonElement>("#add"), form = $<HTMLFormElement>("#form");

function number() {
  [...list.children].forEach((member, index) => {
    $("legend", member).textContent = index ? fill(t.member!, { n: index + 1 }) : t.leader!;
    $("button", member).hidden = index < min;
  });
  add.hidden = list.children.length >= max;
}

function addMember() {
  const member: HTMLElement = h("fieldset", {},
    h("legend"),
    h("label", {}, t.name, h("input", { name: "name", required: true, minlength: 2, maxlength: 100, autocomplete: "off" })),
    h("label", {}, t.email, h("input", { name: "email", type: "email", required: true, maxlength: 200, autocomplete: "off" })),
    h("button", { type: "button", class: "plain", onclick: () => { member.remove(); number(); add.focus(); } }, t.remove));
  list.append(member);
  number();
  return member;
}

for (let n = 0; n < Math.max(1, min); n++) addMember();
add.addEventListener("click", () => $("input", addMember()).focus());

onSend(form, t.sending!, errors, async (values) => {
  const emails = values.getAll("email");
  const result = await api<{ team: string; code: string }>("register", {
    team: values.get("team"), website: values.get("website"), consent: values.has("consent"),
    members: values.getAll("name").map((name, index) => ({ name, email: emails[index] })),
  });
  const done = $("#done");
  $("h1", done).textContent = fill(t.done!, { team: result.team });
  $("output", done).textContent = result.code;
  $("#copy").addEventListener("click", async (event) => {
    await navigator.clipboard.writeText(result.code);
    (event.target as HTMLElement).textContent = t.copied!;
  });
  form.hidden = true;
  done.hidden = false;
  done.focus();
});
