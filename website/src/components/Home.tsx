"use client";

import Link from "next/link";
import { CONDITIONS, findings, lexicon, runs, tasks } from "@/lib/data";
import { useLang, useNames } from "@/lib/i18n";
import { FourWays } from "@/components/Parts";

export function Home() {
  const { t } = useLang();
  const names = useNames();
  const run = runs[0]!;
  const { writing } = findings;
  const cases = Object.values(writing.qwen).reduce((sum, n) => sum + n, 0);
  const bus = tasks.find((task) => task.id === "DA_PUB_0002")!;
  return (
    <div className="sections">
      <section className="stack">
        <h1>{t("Does AI help you equally well in Dari?", "آیا هوش مصنوعی به زبان دری هم به همان خوبی کمک می‌کند؟")}</h1>
        <p className="lede">
          {t(
            "We give a model the same everyday task in four languages and compare the answers. This one asks it to read a bus timetable: the buses leave at 6:30, 7:15, 8:00 and 8:45, and the trip takes 35 minutes.",
            "ما یک کار روزمره را به چهار شکل زبانی به مدل می‌دهیم و جواب‌ها را مقایسه می‌کنیم. در این مثال، مدل باید تقسیم اوقات بس را بخواند: بس‌ها ساعت ۶:۳۰، ۷:۱۵، ۸:۰۰ و ۸:۴۵ حرکت می‌کنند و سفر ۳۵ دقیقه است.",
          )}
        </p>
        <FourWays task={bus} run={run} />
        <p className="muted">
          {t(
            `The right answer is 7:15. The model was ${run.model}, running on a laptop. One wrong answer proves nothing about Romanized Dari, but it shows the kind of gap we want to measure.`,
            `جواب درست ۷:۱۵ است. مدل ${run.model} روی یک کمپیوتر شخصی اجرا شد. یک جواب نادرست چیزی را ثابت نمی‌کند، اما نوع تفاوتی را نشان می‌دهد که می‌خواهیم اندازه بگیریم.`,
          )}
        </p>
        <div className="actions">
          <Link className="button" href="/tasks/">
            {t("Browse all 20 tasks", "دیدن هر ۲۰ سوال")}
          </Link>
          <Link className="button" href="/results/">
            {t("See the pilot results", "دیدن نتایج آزمایشی")}
          </Link>
        </div>
      </section>

      <section className="stack">
        <h2>{t("Early findings", "یافته‌های ابتدایی")}</h2>
        <p>
          {t(
            `In a separate test with professionally translated text, one model read Dari well but used Iranian Persian words when asked to write it: in ${writing.qwen.iranian} of ${cases} cases. Another model chose the Dari word in ${writing.claude.dari}. No Dari speaker has reviewed this yet.`,
            `در یک آزمایش جداگانه با متن ترجمه‌شدهٔ مسلکی، یک مدل دری را خوب خواند، اما وقتی از آن خواستیم به دری بنویسد، در ${writing.qwen.iranian} مورد از ${cases} مورد کلمهٔ فارسی ایران را به کار برد. مدل دیگر در ${writing.claude.dari} مورد کلمهٔ دری را انتخاب کرد. هیچ دری‌زبان این نتیجه را هنوز بررسی نکرده است.`,
          )}
        </p>
        <div className="actions">
          <Link className="button primary" href="/findings/">
            {t("Read the early findings", "خواندن یافته‌های ابتدایی")}
          </Link>
        </div>
      </section>

      <section className="stack">
        <h2>{t("Latest pilot run", "آخرین اجرای آزمایشی")}</h2>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>{t("Language", "زبان")}</th>
                <th>{t("Correct", "درست")}</th>
                <th>{t("Awaiting a human rater", "در انتظار ارزیابی انسان")}</th>
              </tr>
            </thead>
            <tbody>
              {CONDITIONS.map((c) => (
                <tr key={c}>
                  <th>{names.condition(c)}</th>
                  <td className="num">
                    {run.summary[c].correct} / {run.summary[c].gradable}
                  </td>
                  <td className="num">{run.summary[c].pending}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p>
          {t(
            "Almost everything was right, so these tasks are too easy to show a difference. Harder tasks, checked by Dari speakers, come next.",
            "تقریباً همهٔ جواب‌ها درست بود؛ یعنی این سوال‌ها برای نشان دادن تفاوت بسیار آسان است. قدم بعدی سوال‌های سخت‌تر است که دری‌زبانان آن‌ها را بررسی کرده باشند.",
          )}
        </p>
      </section>

      <section className="stack">
        <h2>{t("Two open-source tools", "دو ابزار متن‌باز")}</h2>
        <dl className="facts">
          <div>
            <dt>DariAccess</dt>
            <dd>
              {t(
                "Runs the same tasks in every language, scores the answers and compares them task by task.",
                "سوال‌های یکسان را به هر زبان اجرا می‌کند، به جواب‌ها نمره می‌دهد و آن‌ها را سوال به سوال مقایسه می‌کند.",
              )}
            </dd>
          </div>
          <div>
            <dt>DariKit</dt>
            <dd>
              {t(
                `A Python library that cleans, splits and looks up Afghan Dari text. Its word list has ${lexicon.entries.length} entries so far.`,
                `یک کتابخانهٔ پایتون برای پاک‌سازی، جدا کردن و جستجوی متن دری افغانستان. فهرست لغات آن فعلاً ${lexicon.entries.length} مدخل دارد.`,
              )}{" "}
              <Link href="/vocabulary/">{t("Search the vocabulary", "جستجو در لغات")}</Link>
            </dd>
          </div>
        </dl>
      </section>

      <section className="stack">
        <h2>{t("Do you speak Dari?", "آیا شما دری صحبت می‌کنید؟")}</h2>
        <p>
          {t(
            "You can help most by telling us what sounds wrong. You do not need to write code.",
            "بزرگ‌ترین کمک شما این است که بگویید کدام جمله یا کلمه درست نیست. به برنامه‌نویسی نیازی نیست.",
          )}
        </p>
        <div className="actions">
          <a className="button" href="https://github.com/meelod/dariproject/issues/new">
            {t("Suggest a correction on GitHub", "پیشنهاد اصلاح در GitHub")}
          </a>
        </div>
      </section>
    </div>
  );
}
