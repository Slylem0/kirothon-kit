/** Everything before the panel: sign in, use an invitation and recover a password. */
import { $, ApiError, explain, fill, onSend } from "../dom";
import { config, newPassword, resetPassword, saveToken, sendCode, signIn, signOut } from "../session";
import { runToPanel } from "./run";
import { errors, panel, t } from "./shared";

const RULES: Record<string, RegExp> = { length: /^.{12,}$/s, upper: /[A-Z]/, lower: /[a-z]/, number: /\d/ };
const entry = $("#entry"), forms = [...entry.querySelectorAll<HTMLElement>(".form")];
const choose = $<HTMLFormElement>("#choose"), code = $("#code");
const field = (form: HTMLElement, name: string) => $<HTMLInputElement>(`[name=${name}]`, form);
const clean = (value: unknown) => String(value).trim().toLowerCase();
let finish: (email: string, password: string, code: string) => Promise<void>;

/** Shows one form. The email that the person already wrote goes with them. */
function go(id: string, { email = "", note = "" } = {}) {
  const known = email || forms.map((form) => field(form, "email")?.value).find(Boolean) || "";
  $("#staff").replaceChildren();
  entry.hidden = false;
  for (const form of forms) {
    form.hidden = form.id !== id;
    if (form.hidden) continue;
    if (form instanceof HTMLFormElement) {
      form.reset();
      form.querySelectorAll<HTMLInputElement>("[data-show]").forEach(reveal);
      field(form, "email").value = known;
      $(".message", form).textContent = "";
    }
    const text = form.querySelector(".note");
    if (text) text.textContent = note;
    [...form.querySelectorAll<HTMLInputElement>("input:not([readonly])")].find((input) => !input.value && input.offsetParent)?.focus();
  }
  check();
}

function reveal(box: HTMLInputElement) {
  field(box.form!, "password").type = box.checked ? "text" : "password";
}

function check() {
  const { value } = field(choose, "password");
  for (const item of choose.querySelectorAll<HTMLElement>("[data-rule]")) item.classList.toggle("ok", RULES[item.dataset.rule!]!.test(value));
  return Object.values(RULES).every((rule) => rule.test(value));
}

function askPassword(email: string, note: string, withCode: boolean, then: typeof finish) {
  code.hidden = !withCode;
  field(choose, "code").disabled = !withCode;
  finish = then;
  go("choose", { email, note });
}

/** Signs in. With a temporary password, the person chooses their own first. */
async function enter(email: string, password: string) {
  if (!await signIn(email, password)) { await runToPanel(); return; }
  askPassword(email, t.new_password_help, false, async (_, next) => {
    // The session of the first sign-in lasts 3 minutes. A new one lets people take their time.
    const session = await signIn(email, password);
    if (session) await newPassword(email, next, session);
  });
}

/** The button of the invitation opens /staff/#invite=password&email=address. See infra/staff.tf. */
async function invitation() {
  const read = (name: string) => {
    const value = location.hash.match(new RegExp(`[#&]${name}=([^&]+)`))?.[1] ?? "";
    try { return decodeURIComponent(value); } catch { return value; }
  };
  const password = read("invite"), email = clean(read("email"));
  if (!password || !email || config.demo) return false;
  history.replaceState(null, "", location.pathname); // The password leaves the address bar and the history.
  signOut();
  go("sign-in", { email, note: t.entry.opening });
  try {
    await enter(email, password);
  } catch (error) {
    const used = error instanceof ApiError && error.message === "wrong_password";
    go("sign-in", { email, note: used ? t.entry.used : explain(error, errors) });
  }
  return true;
}

export const showSignIn = (note = "") => go(config.demo ? "demo" : "sign-in", { note });

export function hideEntry() {
  entry.hidden = true;
  choose.reset();
  $<HTMLFormElement>("#sign-in").reset();
}

/** Resolves to true when an invitation took over the page. */
export async function startEntry() {
  for (const button of entry.querySelectorAll<HTMLElement>("[data-role]")) {
    button.addEventListener("click", () => { saveToken(`demo-${button.dataset.role}`); panel.tab = undefined; void runToPanel(); });
  }
  for (const button of entry.querySelectorAll<HTMLElement>("[data-go]")) button.addEventListener("click", () => go(button.dataset.go!));
  for (const box of entry.querySelectorAll<HTMLInputElement>("[data-show]")) box.addEventListener("change", () => reveal(box));
  field(choose, "password").addEventListener("input", check);
  addEventListener("hashchange", () => void invitation());

  onSend($<HTMLFormElement>("#sign-in"), t.sign_in, errors, (values) => enter(clean(values.get("email")), String(values.get("password"))));
  onSend($<HTMLFormElement>("#forgot"), t.entry.send_code, errors, async (values) => {
    const email = clean(values.get("email"));
    await sendCode(email);
    askPassword(email, fill(t.entry.code_sent, { email }), true, (to, next, number) => resetPassword(to, number, next));
  });
  onSend(choose, t.save_password, errors, async (values) => {
    if (!check()) throw new ApiError("weak_password");
    await finish(clean(values.get("email")), String(values.get("password")), String(values.get("code") ?? "").trim());
    await runToPanel();
  });
  return invitation();
}
