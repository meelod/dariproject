"use client";

import type { ReactNode } from "react";
import { CONDITIONS, langOf, type Answer, type Condition, type Run, type Task } from "@/lib/data";
import { useLang, useNames } from "@/lib/i18n";

export function Icon({ kind }: { kind: "good" | "bad" | "wait" }) {
  const path = { good: "M4 10.5l4 4 8-9", bad: "M5 5l10 10M15 5L5 15", wait: "M10 5v5.5l3.5 2" }[kind];
  return (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {kind === "wait" && <circle cx="10" cy="10" r="8" strokeWidth="1.8" />}
      <path d={path} />
    </svg>
  );
}

export function verdictKind(answer: Answer): "good" | "bad" | "wait" {
  if (answer.status === "pending_human") return "wait";
  return answer.correct ? "good" : "bad";
}

export function useVerdict() {
  const { t } = useLang();
  return (answer: Answer) =>
    ({
      good: t("Correct", "درست"),
      bad: t("Wrong", "نادرست"),
      wait: t("Awaiting a human rater", "در انتظار ارزیابی انسان"),
    })[verdictKind(answer)];
}

export function Verdict({ answer }: { answer: Answer }) {
  const label = useVerdict()(answer);
  const kind = verdictKind(answer);
  return (
    <span className={`verdict ${kind}`}>
      <Icon kind={kind} />
      {label}
    </span>
  );
}

export function RunPicker({ runs, value, onChange }: { runs: Run[]; value: string; onChange: (id: string) => void }) {
  const { t } = useLang();
  const label = (index: number) =>
    index === 0 ? t("Run 2, after fixes", "اجرای دوم، پس از اصلاح") : t("Run 1", "اجرای اول");
  return (
    <div className="segmented" role="group" aria-label={t("Test run", "اجرای آزمایشی")}>
      {runs.map((run, index) => (
        <button key={run.id} type="button" aria-pressed={run.id === value} onClick={() => onChange(run.id)}>
          {label(index)}
        </button>
      ))}
    </div>
  );
}

/** Model answers mix scripts, so each paragraph picks its own direction. */
export function Reply({ answer, short }: { answer: Answer; short: boolean }) {
  return (
    <div className={short ? "text big" : "text"} dir="auto" tabIndex={short ? undefined : 0}>
      {answer.text}
    </div>
  );
}

export function FourWays({ task, run, children }: { task: Task; run: Run; children?: (c: Condition) => ReactNode }) {
  const names = useNames();
  const { t } = useLang();
  return (
    <div className="quad">
      {CONDITIONS.map((condition) => {
        const item = task.items[condition];
        const answer = run.answers[`${task.id}:${condition}`];
        const text = langOf(condition);
        return (
          <article key={condition} id={condition}>
            <div className="cond">{names.condition(condition)}</div>
            {children?.(condition)}
            <div className="q" {...text}>
              {item.prompt}
            </div>
            {Object.keys(item.options).length > 0 && (
              <ul className="options" {...text}>
                {Object.entries(item.options).map(([label, option]) => (
                  <li key={label} className={label === item.reference ? "key" : undefined}>
                    <span>{label}</span>
                    <span>{option}</span>
                  </li>
                ))}
              </ul>
            )}
            {answer && (
              <div className="reply">
                <span className="small muted">{t("The model answered", "جواب مدل")}</span>
                <Reply answer={answer} short={answer.text.length < 12} />
                <Verdict answer={answer} />
                {answer.missing.length > 0 && (
                  <span className="small muted">
                    {t("Not found by the scorer:", "در جواب پیدا نشد:")} {answer.missing.join(", ")}
                  </span>
                )}
                {answer.cutOff && (
                  <span className="small muted">
                    {t("Cut off at the length limit", "به دلیل حد طول، جواب ناتمام ماند")}
                  </span>
                )}
              </div>
            )}
          </article>
        );
      })}
    </div>
  );
}

export function EnglishOnly() {
  const { lang } = useLang();
  if (lang === "en") return null;
  return <p className="muted">این صفحه فعلاً فقط به زبان انگلیسی است.</p>;
}
