import { file } from "../lib/event";

export const GET = () =>
  new Response(`:root{--primary:${file.theme.primary};--accent:${file.theme.accent}}`, { headers: { "content-type": "text/css" } });
