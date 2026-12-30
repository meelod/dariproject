"use client";

import { useEffect, useState } from "react";
import { CONDITIONS, langOf, runs, tasks, type Condition } from "@/lib/data";
import { useLang, useNames } from "@/lib/i18n";
import { FourWays, RunPicker } from "@/components/Parts";

export function Tasks() {
  const { t } = useLang();
  const names = useNames();
  const [id, setId] = useState(tasks[0]!.id);
  const [runId, setRunId] = useState(runs[0]!.id);

  useEffect(() => {
    const read = () => {
      const wanted = window.location.hash.slice(1);
      if (tasks.some((task) => task.id === wanted)) setId(wanted);
    };
    read();
    window.addEventListener("hashchange", read);
    return () => window.removeEventListener("hashchange", read);
  }, []);

  const choose = (next: string) => {
    setId(next);
    window.history.replaceState(null, "", `#${next}`);
  };
  const index = tasks.findIndex((task) => task.id === id);
  const task = tasks[index]!;
  const run = runs.find((r) => r.id === runId)!;
  const domains = [...new Set(tasks.map((x) => x.domain))];
  const sample = task.items.eng_Latn;
  const isLetter = Object.keys(sample.options).length > 0;

  return (
    <div className="stack">
      <h1>{t("The 20 tasks", "بیست سوال")}</h1>
      <p className="lede">
        {t(
          "Each task is the same question in four languages, with the answer the model gave. All people, places and documents are invented.",
          "هر سوال به چهار شکل زبانی آمده است، همراه با جواب مدل. همهٔ اشخاص، جاها و اسناد خیالی است.",
        )}
      </p>
      <div className="controls">
        <label>
          {t("Task", "سوال")}
          <select value={id} onChange={(e) => choose(e.target.value)}>
            {domains.map((domain) => (
              <optgroup key={domain} label={names.domain(domain)}>
                {tasks
                  .filter((x) => x.domain === domain)
                  .map((x) => (
                    <option key={x.id} value={x.id}>
                      {tasks.indexOf(x) + 1}. {x.subdomain.replaceAll("_", " ")}
                    </option>
                  ))}
              </optgroup>
            ))}
          </select>
        </label>
        <RunPicker runs={runs} value={runId} onChange={setRunId} />
        <div className="actions">
          <button className="button" type="button" disabled={index === 0} onClick={() => choose(tasks[index - 1]!.id)}>
            {t("Previous", "قبلی")}
          </button>
          <button className="button" type="button" disabled={index === tasks.length - 1} onClick={() => choose(tasks[index + 1]!.id)}>
            {t("Next", "بعدی")}
          </button>
        </div>
      </div>
      <p className="muted">
        {names.domain(task.domain)} · {names.scoring(task.evaluationType)} ·{" "}
        {task.originalLanguage === "prs"
          ? t("drafted in Dari first", "اول به دری نوشته شده")
          : t("drafted in English first", "اول به انگلیسی نوشته شده")}
      </p>
      <FourWays task={task} run={run}>
        {(c: Condition) => {
          const item = task.items[c];
          if (!item.context) return null;
          const text = item.code
            ? { dir: "ltr" as const, lang: "en" }
            : item.mixedScript
              ? langOf("prs_Arab")
              : langOf(c);
          return (
            <div className={item.code ? "doc codeblock" : "doc"} {...text}>
              {item.context}
            </div>
          );
        }}
      </FourWays>
      <section className="stack">
        <h2>{t("Answer key", "جواب درست")}</h2>
        <p className="muted">
          {task.evaluationType === "human_rubric"
            ? t("No single right answer. A person has to rate these; this is an example of a good one.", "یک جواب واحد وجود ندارد. انسان باید به این جواب‌ها نمره بدهد؛ این یک نمونهٔ خوب است.")
            : isLetter
              ? t("The correct option is in bold above.", "گزینهٔ درست در بالا پررنگ شده است.")
              : t("The scorer compares each answer with this.", "هر جواب با این مقایسه می‌شود.")}
        </p>
        {!isLetter && (
          <dl className="facts">
            {CONDITIONS.map((c) => (
              <div key={c}>
                <dt>{names.condition(c)}</dt>
                <dd {...langOf(c)}>{task.items[c].reference}</dd>
              </div>
            ))}
          </dl>
        )}
      </section>
    </div>
  );
}
