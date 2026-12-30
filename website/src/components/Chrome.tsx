"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { REPO } from "@/lib/data";
import { useLang } from "@/lib/i18n";

const LINKS: [string, string, string][] = [
  ["/tasks/", "Tasks", "سوال‌ها"],
  ["/results/", "Results", "نتایج"],
  ["/vocabulary/", "Vocabulary", "لغات"],
  ["/research/", "Research", "تحقیق"],
  ["/start/", "Get started", "شروع"],
  ["/about/", "About", "درباره"],
];

export function Header() {
  const { t, lang, setLang } = useLang();
  const path = usePathname();
  return (
    <>
      <header className="site-header">
        <div className="wrap">
          <Link className="brand" href="/">
            DariKit <span className="muted">+</span> DariAccess
          </Link>
          <nav className="nav" aria-label={t("Main", "اصلی")}>
            {LINKS.map(([href, en, prs]) => (
              <Link key={href} href={href} aria-current={path === href ? "page" : undefined}>
                {t(en, prs)}
              </Link>
            ))}
          </nav>
          <button
            type="button"
            className="button"
            lang={lang === "en" ? "fa-AF" : "en"}
            onClick={() => setLang(lang === "en" ? "prs" : "en")}
          >
            {lang === "en" ? "دری" : "English"}
          </button>
        </div>
      </header>
      <div className="notice">
        <div className="wrap">
          <p>
            {t(
              "Research in progress. AI wrote these tasks and no Dari speaker has checked them, so the scores are test runs, not findings.",
              "تحقیق جریان دارد. این سوال‌ها را هوش مصنوعی نوشته و هیچ دری‌زبان آن‌ها را بررسی نکرده است؛ بنابراین نمره‌ها فقط آزمایشی است، نه یافتهٔ تحقیق.",
            )}
          </p>
          {lang === "prs" && (
            <p lang="en" dir="ltr">
              This Dari translation was drafted by AI and is pending review by a Dari speaker.
            </p>
          )}
        </div>
      </div>
    </>
  );
}

export function Footer() {
  const { t } = useLang();
  return (
    <footer className="site-footer">
      <div className="wrap">
        <span>Meelod Waheed, 2026</span>
        <a href={REPO}>{t("Code and data on GitHub", "کد و داده‌ها در GitHub")}</a>
        <Link href="/all-results/">{t("All results on one page", "همهٔ نتایج در یک صفحه")}</Link>
      </div>
    </footer>
  );
}
