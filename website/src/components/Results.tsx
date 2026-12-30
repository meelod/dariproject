"use client";

import Link from "next/link";
import { Fragment, useState, type CSSProperties } from "react";
import { CONDITIONS, doc, runs, tasks, type Condition } from "@/lib/data";
import { useLang, useNames } from "@/lib/i18n";
import { Icon, RunPicker, useVerdict, verdictKind } from "@/components/Parts";

export function Results() {
  const { t } = useLang();
  const names = useNames();
  const verdict = useVerdict();
  const [runId, setRunId] = useState(runs[0]!.id);
  const run = runs.find((r) => r.id === runId)!;
  const latest = run.id === runs[0]!.id;
  const domains = [...new Set(tasks.map((x) => x.domain))];
  const widest = Math.max(...CONDITIONS.map((c) => run.size[c].tokens));
  const condition = (label: string) => names.condition(label.trim() as Condition);

  return (
    <div className="sections">
      <section className="stack">
        <h1>{t("Pilot results", "نتایج آزمایشی")}</h1>
        <p className="lede">
          {t(
            "Two test runs of one model. They show that the software works, and that the tasks need to be harder.",
            "دو اجرای آزمایشی از یک مدل. این‌ها نشان می‌دهد که برنامه کار می‌کند و سوال‌ها باید سخت‌تر شود.",
          )}
        </p>
        <p>
          {t("For tests with professionally translated text, see the ", "برای آزمایش‌ها با متن ترجمه‌شدهٔ مسلکی، ")}
          <Link href="/findings/">{t("early findings", "یافته‌های ابتدایی")}</Link>
          {t(".", " را ببینید.")}
        </p>
        <RunPicker runs={runs} value={runId} onChange={setRunId} />
        <p className="muted">
          {run.model} · {run.backend} · {run.date} · {t("temperature", "درجهٔ تصادف")} {run.sampling.temperature}
        </p>
        <p>
          {latest
            ? t(
                "The one wrong answer is a real mistake by the model: it chose the 8:45 bus instead of the 7:15.",
                "تنها جواب نادرست، اشتباه واقعی مدل است: به جای بس ۷:۱۵، بس ۸:۴۵ را انتخاب کرد.",
              )
            : t(
                "This run exposed two of our own mistakes. The answer key rejected one correct English answer (library registration), and the maths prompts did not let the model show its working. Both were fixed before run 2.",
                "این اجرا دو اشتباه خود ما را نشان داد. یک جواب درست انگلیسی (ثبت نام کتابخانه) نادرست حساب شد، و سوال‌های ریاضی به مدل اجازه نمی‌داد مراحل حل را بنویسد. هر دو پیش از اجرای دوم اصلاح شد.",
              )}
        </p>
      </section>

      <section className="stack">
        <h2>{t("Every task, every language", "هر سوال، به هر زبان")}</h2>
        <div className="legend small">
          {(["good", "bad", "wait"] as const).map((kind) => (
            <span key={kind} className={`verdict ${kind}`}>
              <Icon kind={kind} />
              {{ good: t("Correct", "درست"), bad: t("Wrong", "نادرست"), wait: t("Awaiting a human rater", "در انتظار ارزیابی انسان") }[kind]}
            </span>
          ))}
        </div>
        <div className="scroll">
          <table className="matrix">
            <thead>
              <tr>
                <th>{t("Task", "سوال")}</th>
                {CONDITIONS.map((c) => (
                  <th key={c}>{names.condition(c)}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {domains.map((domain) => (
                <Fragment key={domain}>
                  <tr className="group">
                    <th colSpan={5}>{names.domain(domain)}</th>
                  </tr>
                  {tasks
                    .filter((x) => x.domain === domain)
                    .map((task) => (
                      <tr key={task.id}>
                        <th lang="en">{task.subdomain.replaceAll("_", " ")}</th>
                        {CONDITIONS.map((c) => {
                          const answer = run.answers[`${task.id}:${c}`]!;
                          const label = `${task.subdomain.replaceAll("_", " ")}, ${names.condition(c)}: ${verdict(answer)}`;
                          return (
                            <td key={c}>
                              <Link className={`cell ${verdictKind(answer)}`} href={`/tasks/#${task.id}`} aria-label={label} title={label}>
                                <Icon kind={verdictKind(answer)} />
                              </Link>
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                </Fragment>
              ))}
              <tr>
                <th>{t("Correct, of those scored", "درست، از جواب‌های نمره‌شده")}</th>
                {CONDITIONS.map((c) => (
                  <td key={c} className="num">
                    <strong>
                      {run.summary[c].correct} / {run.summary[c].gradable}
                    </strong>
                  </td>
                ))}
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <section className="stack">
        <h2>{t("Can we say one language did worse?", "آیا می‌توان گفت یک زبان ضعیف‌تر بود؟")}</h2>
        <p>
          {t(
            "No. We compare the same task in two languages and look at tasks where only one was right. At least 6 such tasks, all in one direction, are needed before chance becomes an unlikely explanation.",
            "نه. ما یک سوال را به دو زبان مقایسه می‌کنیم و سوال‌هایی را می‌بینیم که فقط به یک زبان درست جواب داده شده است. دست‌کم ۶ سوال از این نوع، همه به نفع یک زبان، لازم است تا تصادف توضیح بعید باشد.",
          )}
        </p>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>{t("First language", "زبان اول")}</th>
                <th>{t("Second language", "زبان دوم")}</th>
                <th>{t("Tasks compared", "سوال‌های مقایسه‌شده")}</th>
                <th>{t("Only first right", "فقط اولی درست")}</th>
                <th>{t("Only second right", "فقط دومی درست")}</th>
              </tr>
            </thead>
            <tbody>
              {run.comparisons.map((c) => {
                const [a, b] = c.label.split("−");
                return (
                  <tr key={c.label}>
                    <td>{condition(a!)}</td>
                    <td>{condition(b!)}</td>
                    <td className="num">{c.pairs}</td>
                    <td className="num">{c.onlyA}</td>
                    <td className="num">{c.onlyB}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>

      <section className="stack">
        <h2>{t("These prompts used more tokens in Dari", "این سوال‌ها به دری توکن‌های بیشتری مصرف کرد")}</h2>
        <p>
          {t(
            "AI services usually charge per token, a small piece of text. Bars show prompt length in tokens relative to English, which is 1. This applies to this model and these prompts only.",
            "خدمات هوش مصنوعی معمولاً بر اساس توکن (پارچه‌های کوچک متن) پول می‌گیرد. ستون‌ها طول سوال را نسبت به انگلیسی، که ۱ است، نشان می‌دهد. این فقط برای همین مدل و همین سوال‌ها است.",
          )}
        </p>
        <div className="bars">
          {CONDITIONS.map((c) => {
            const size = run.size[c];
            return (
              <div className="bar-row" key={c} tabIndex={0}>
                <span>{names.condition(c)}</span>
                <span className="bar-track">
                  <span className="bar" style={{ "--value": size.tokens / widest } as CSSProperties} />
                  <span className="num">{size.tokens.toFixed(2)}×</span>
                </span>
                <span className="tip" role="tooltip">
                  <strong>{size.tokens.toFixed(2)}×</strong> {t("tokens", "توکن")} · {size.characters.toFixed(2)}×{" "}
                  {t("characters", "حرف")} · {size.bytes.toFixed(2)}× {t("bytes", "بایت")}
                </span>
              </div>
            );
          })}
        </div>
        <details>
          <summary>{t("Show as a table", "نمایش به شکل جدول")}</summary>
          <div className="scroll" style={{ marginTop: "0.75rem" }}>
            <table>
              <thead>
                <tr>
                  <th>{t("Language", "زبان")}</th>
                  <th>{t("Tokens", "توکن")}</th>
                  <th>{t("Characters", "حرف")}</th>
                  <th>{t("Bytes", "بایت")}</th>
                </tr>
              </thead>
              <tbody>
                {CONDITIONS.map((c) => (
                  <tr key={c}>
                    <th>{names.condition(c)}</th>
                    <td className="num">{run.size[c].tokens.toFixed(2)}×</td>
                    <td className="num">{run.size[c].characters.toFixed(2)}×</td>
                    <td className="num">{run.size[c].bytes.toFixed(2)}×</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
      </section>

      <section className="stack">
        <h2>{t("Not measured yet on these tasks", "هنوز با این سوال‌ها اندازه نشده")}</h2>
        <ul>
          <li>{t("Other models. Comparing models needs at least two.", "مدل‌های دیگر. برای مقایسه دست‌کم دو مدل لازم است.")}</li>
          <li>{t("Whether giving the model Dari vocabulary or clearer instructions helps.", "این‌که آیا دادن لغات دری یا دستور واضح‌تر به مدل کمک می‌کند.")}</li>
          <li>{t("What it would cost to improve AI in Dari, and who could pay for it.", "این‌که بهتر ساختن هوش مصنوعی به دری چقدر هزینه دارد و چه کسی می‌تواند آن را بپردازد.")}</li>
        </ul>
        <div className="actions">
          <Link className="button" href="/all-results/">
            {t("Every answer on one page", "همهٔ جواب‌ها در یک صفحه")}
          </Link>
          <a className="button" href={doc("experiments/SMOKE_TEST.md")}>
            {t("Notes on both runs", "یادداشت دربارهٔ هر دو اجرا")}
          </a>
        </div>
      </section>
    </div>
  );
}
