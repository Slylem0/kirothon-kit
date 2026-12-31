// What event.yaml decides about the look. The security policy allows no inline styles, so it is a file.
import { file } from "../lib/event";

const { event, rubric, theme } = file;

// The longest word of the name fills the page. Widths are in em, close to those of the title's font.
const width = (word: string) =>
  [...word].reduce((sum, letter) => sum + (/[ijlI1.,:'’!|-]/.test(letter) ? 0.38 : /[frt]/.test(letter) ? 0.58 : /[mwMW]/.test(letter) ? 1.02 : /[\u2e80-\uffff]/.test(letter) ? 1.05 : 0.7), 0);
const words = event.name.trim().split(/\s+/);
const longest = Math.max(3.2, ...words.map(width));
const lines: number[] = [];
for (const word of words) {
  const joined = (lines.at(-1) ?? Infinity) + 0.3 + width(word);
  if (joined <= longest) lines[lines.length - 1] = joined;
  else lines.push(width(word));
}
// The mascot goes up next to the last line when that line leaves it enough room.
const lift = lines.length > 1 && lines.at(-1)! < longest * 0.62 ? 1 : 0;

export const GET = () =>
  new Response([
    `:root{--primary:${theme.primary};--accent:${theme.accent};--longest:${longest.toFixed(2)};--lines:${lines.length};--lift:${lift};--heaviest:${Math.max(...rubric.map((c) => c.weight))}}`,
    `.rubric:not(.many),.chart{--columns:${rubric.map((c) => `${c.weight}fr`).join(" ")}}`,
    ...rubric.map((c, index) => `.rubric li:nth-child(${index + 1}){--weight:${c.weight}}`),
  ].join("\n"), { headers: { "content-type": "text/css" } });
