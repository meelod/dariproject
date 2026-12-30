import findingsJson from "@/data/findings.json";
import lexiconJson from "@/data/lexicon.json";
import runsJson from "@/data/runs.json";
import tasksJson from "@/data/tasks.json";

export const CONDITIONS = ["eng_Latn", "prs_Arab", "pes_Arab", "prs_Latn"] as const;
export type Condition = (typeof CONDITIONS)[number];

export interface Item {
  prompt: string;
  context: string;
  options: Record<string, string>;
  reference: string;
  mixedScript: boolean;
  code: boolean;
  status: string;
}

export interface Task {
  id: string;
  domain: string;
  subdomain: string;
  difficulty: string;
  evaluationType: string;
  originalLanguage: string;
  items: Record<Condition, Item>;
}

export interface Answer {
  text: string;
  status: "scored" | "unparseable" | "pending_human" | "error";
  correct: boolean | null;
  parsed: string | null;
  missing: string[];
  outputTokens: number | null;
  cutOff: boolean;
}

export interface Run {
  id: string;
  label: string;
  model: string;
  quantization: string | null;
  backend: string | null;
  sampling: { temperature: number; max_tokens: number; seed: number };
  date: string;
  answers: Record<string, Answer>;
  summary: Record<Condition, { correct: number; gradable: number; pending: number }>;
  size: Record<Condition, { tokens: number; characters: number; bytes: number }>;
  comparisons: {
    label: string;
    pairs: number;
    onlyA: number;
    onlyB: number;
    difference: number;
    low: number | null;
    high: number | null;
  }[];
}

export interface Entry {
  id: string;
  lemma: string;
  variants: string[];
  english: string[];
  iranian: string[];
  romanized: string[];
  domain: string;
  listed: boolean;
  status: string;
}

export interface Expression {
  id: string;
  expression: string;
  literal: string;
  meaning: string;
  status: string;
}

export interface Reading {
  model: string;
  questions: number;
  correct: Record<string, number>;
  gap: { difference: number; low: number; high: number };
}

export interface Choice {
  dari: number;
  iranian: number;
  both: number;
  neither: number;
}

export interface Findings {
  readingSingle: Reading[];
  readingBatch: Reading[];
  languages: { code: string; correct: number; questions: number; difference?: number; low?: number; high?: number }[];
  writing: Record<"qwen" | "qwenInstructed" | "qwenIranian" | "claude", Choice>;
  words: { dari: string; iranian: string; english: string; cases: number; qwen: number; claude: number }[];
  markers: {
    sentences: number;
    dari_markers: number;
    iranian_markers: number;
    texts: Record<string, { dari: number; iranian: number }>;
  };
  tokens: { model: string; sentences: number; tokens: Record<string, number> };
  tokensPerCorrect: Record<string, number>;
}

export const findings = findingsJson as unknown as Findings;
export const tasks = tasksJson as unknown as Task[];
export const runs = runsJson as unknown as Run[];
export const lexicon = lexiconJson as unknown as { entries: Entry[]; expressions: Expression[] };

export const REPO = "https://github.com/meelod/dariproject";
export const doc = (path: string) => `${REPO}/blob/main/${path}`;

export function langOf(condition: Condition): { lang: string; dir: "rtl" | "ltr" } {
  switch (condition) {
    case "eng_Latn":
      return { lang: "en", dir: "ltr" };
    case "prs_Arab":
      return { lang: "fa-AF", dir: "rtl" };
    case "pes_Arab":
      return { lang: "fa-IR", dir: "rtl" };
    case "prs_Latn":
      return { lang: "fa-Latn-AF", dir: "ltr" };
  }
}
