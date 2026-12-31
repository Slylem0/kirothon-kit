import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { parse } from "yaml";
import type en from "../../../locales/en.json";

export type Words = typeof en;
type Text = string | Record<string, string>;

interface EventFile {
  event: {
    name: string; tagline: Text; description: Text; community: string; community_url: string; contact_email: string;
    location: Text; timezone: string; default_language: string; languages: string[];
  };
  schedule: Record<Phase, string>;
  teams: { min_members: number; max_members: number };
  rubric: { id: string; weight: number; judged_by: "both" | "jury"; name: Text; guide: Text }[];
  finalists: number;
  prizes: { name: Text; reward: Text }[];
  evaluator: { enabled: boolean };
  emails: { enabled: boolean };
  theme: { primary: string; accent: string; logo: string; mascot: string };
}

export const PHASES = ["registration_opens", "registration_closes", "hacking_starts", "submissions_close", "finals"] as const;
export type Phase = (typeof PHASES)[number];
export const PAGES = ["home", "register", "submit", "staff"] as const;
export type Page = (typeof PAGES)[number];

const root = resolve(process.cwd(), "..");
export const file: EventFile = parse(readFileSync(resolve(root, "event.yaml"), "utf8"));
export const languages = file.event.languages;

export const words = (language: string): Words =>
  JSON.parse(readFileSync(resolve(root, "locales", `${language}.json`), "utf8"));

/** A text of event.yaml in one language, or in the default one if it was not translated. */
export const text = (value: Text, language: string): string =>
  typeof value === "string" ? value : (value[language] ?? value[file.event.default_language] ?? Object.values(value)[0]!);

export const link = (page: Page, language: string): string =>
  "/" + [language === file.event.default_language ? "" : language, page === "home" ? "" : page]
    .filter(Boolean).map((part) => part + "/").join("");

export const fill = (template: string, values: Record<string, string | number>): string =>
  template.replace(/{(\w+)}/g, (_, key) => String(values[key] ?? ""));

export const date = (phase: Phase, language: string, options: Intl.DateTimeFormatOptions): string =>
  new Intl.DateTimeFormat(language, { timeZone: file.event.timezone, ...options }).format(new Date(file.schedule[phase]));

export const rubric = (language: string) =>
  file.rubric.map(({ id, weight, judged_by, name, guide }) =>
    ({ id, weight, ai: judged_by === "both", name: text(name, language), guide: text(guide, language) }));
