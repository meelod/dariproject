"use client";

import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import type { Condition } from "@/lib/data";

export type Lang = "en" | "prs";

interface LangState {
  lang: Lang;
  setLang: (lang: Lang) => void;
  /** Pick the string for the current language. Dari strings are unreviewed drafts. */
  t: (en: string, prs: string) => string;
}

const Context = createContext<LangState | null>(null);

export function LangProvider({ children }: { children: ReactNode }) {
  const [lang, setLang] = useState<Lang>("en");

  useEffect(() => {
    if (window.localStorage.getItem("lang") === "prs") setLang("prs");
  }, []);

  useEffect(() => {
    document.documentElement.lang = lang === "prs" ? "fa-AF" : "en";
    document.documentElement.dir = lang === "prs" ? "rtl" : "ltr";
  }, [lang]);

  const value = useMemo<LangState>(
    () => ({
      lang,
      setLang: (next) => {
        window.localStorage.setItem("lang", next);
        setLang(next);
      },
      t: (en, prs) => (lang === "prs" ? prs : en),
    }),
    [lang],
  );
  return <Context value={value}>{children}</Context>;
}

export function useLang(): LangState {
  const value = useContext(Context);
  if (!value) throw new Error("useLang needs LangProvider");
  return value;
}

const CONDITION_NAMES: Record<Condition, [string, string]> = {
  eng_Latn: ["English", "انگلیسی"],
  prs_Arab: ["Afghan Dari", "دری افغانستان"],
  pes_Arab: ["Iranian Persian", "فارسی ایران"],
  prs_Latn: ["Romanized Dari", "دری با حروف لاتین"],
};

const DOMAIN_NAMES: Record<string, [string, string]> = {
  education: ["Education", "تعلیم"],
  mathematics: ["Mathematics", "ریاضی"],
  computer_science: ["Computer science", "کمپیوتر ساینس"],
  higher_education: ["Higher education", "تحصیلات عالی"],
  public_services: ["Public services", "خدمات عامه"],
  cultural_pragmatic: ["Culture and conversation", "فرهنگ و گفتگو"],
  reading_comprehension: ["Reading", "درک مطلب"],
  digital_literacy: ["Digital skills", "مهارت‌های دیجیتال"],
};

const SCORING: Record<string, [string, string]> = {
  multiple_choice: ["Multiple choice", "چهار جوابه"],
  numeric: ["Number", "عدد"],
  exact_match: ["Exact answer", "جواب دقیق"],
  required_facts: ["Required facts", "حقایق لازم"],
  structured: ["JSON", "JSON"],
  human_rubric: ["Needs a human rater", "نیاز به ارزیابی انسان"],
};

export function useNames() {
  const { t } = useLang();
  const pick = (table: Record<string, [string, string]>, key: string) => {
    const pair = table[key];
    return pair ? t(...pair) : key.replaceAll("_", " ");
  };
  return {
    condition: (c: Condition) => pick(CONDITION_NAMES, c),
    domain: (d: string) => pick(DOMAIN_NAMES, d),
    scoring: (s: string) => pick(SCORING, s),
  };
}
