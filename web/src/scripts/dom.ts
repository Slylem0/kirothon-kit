/** Small helpers shared by every page. Text always goes in as text, never as HTML. */

type Child = Node | string | number | null | undefined | false;
type Props = Record<string, unknown>;

export function h(tag: string, props: Props = {}, ...children: (Child | Child[])[]): HTMLElement {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value === undefined || value === null || value === false) continue;
    if (key.startsWith("--")) node.style.setProperty(key, String(value)); // The security policy blocks style="", not this.
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value as EventListener);
    else if (key === "value") (node as HTMLInputElement).value = String(value);
    else node.setAttribute(key, value === true ? "" : String(value));
  }
  node.append(...children.flat().filter((c): c is Node | string | number => c !== null && c !== undefined && c !== false).map(
    (c) => (c instanceof Node ? c : String(c))));
  return node;
}

/** A link only when it is https, so data can never run code. */
export const anchor = (url: string, label: string) =>
  url.startsWith("https://") ? h("a", { href: url, target: "_blank", rel: "noopener noreferrer" }, label) : h("span", {}, label);

export const $ = <T extends HTMLElement = HTMLElement>(selector: string, from: ParentNode = document) =>
  from.querySelector<T>(selector)!;

export const data = <T>() => JSON.parse($("#data").textContent!) as T;

export const fill = (template: string, values: Record<string, unknown>) =>
  template.replace(/{(\w+)}/g, (_, key) => String(values[key] ?? ""));

export class ApiError extends Error {}

/** Calls the API. Throws an ApiError whose message is a key of "errors" in the locales. */
export async function api<T = Record<string, never>>(path: string, body?: unknown, token?: string): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api/${path}`, {
      method: body === undefined ? "GET" : "POST",
      headers: { ...(body !== undefined && { "content-type": "application/json" }), ...(token && { authorization: `Bearer ${token}` }) },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("unknown");
  }
  const result = await response.json().catch(() => ({}));
  if (response.status === 401) throw new ApiError("sign_in");
  if (!response.ok) throw new ApiError(result.error ?? "unknown");
  return result as T;
}

export const explain = (error: unknown, errors: Record<string, string>) =>
  (error instanceof ApiError && errors[error.message]) || errors.unknown!;

/** Sends a form once at a time and shows the error next to the button. */
export function onSend(form: HTMLFormElement, busy: string, errors: Record<string, string>, send: (values: FormData) => Promise<void>) {
  const button = $<HTMLButtonElement>("button.button", form), label = button.textContent, message = $(".message", form);
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!form.reportValidity()) return;
    button.disabled = true;
    button.textContent = busy;
    message.textContent = "";
    try {
      await send(new FormData(form));
    } catch (error) {
      message.textContent = explain(error, errors);
    } finally {
      button.disabled = false;
      button.textContent = label;
    }
  });
}
