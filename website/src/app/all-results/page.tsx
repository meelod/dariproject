import type { Metadata } from "next";
import Link from "next/link";
import { CONDITIONS, doc, langOf, runs, tasks, type Answer, type Condition } from "@/lib/data";

export const metadata: Metadata = {
  title: "All pilot results on one page",
  description: "Every pilot task, answer key, model answer and score from both test runs, as plain text.",
};

const NAMES: Record<Condition, string> = {
  eng_Latn: "English",
  prs_Arab: "Afghan Dari",
  pes_Arab: "Iranian Persian",
  prs_Latn: "Romanized Dari",
};

function outcome(answer: Answer): string {
  if (answer.status === "pending_human") return "awaiting a human rater";
  const extra = answer.missing.length ? ` (scorer did not find: ${answer.missing.join(", ")})` : "";
  return (answer.correct ? "correct" : "wrong") + extra;
}

/** Rendered to static HTML, so it can be read without JavaScript. */
export default function Page() {
  return (
    <div className="sections" lang="en" dir="ltr">
      <section className="stack">
        <h1>All pilot results on one page</h1>
        <p className="lede">
          All 20 tasks in four languages, with the answer key and what the model said in both test runs. Written out in
          full so that people and software can read it from top to bottom.
        </p>
        <p>
          This page covers the pilot only. <Link href="/findings/">The early findings</Link> cover the reading, writing and
          token tests.
        </p>
        <h2>Read this first</h2>
        <ul>
          <li>These are software tests, not research findings. No Dari speaker has checked the tasks.</li>
          <li>Twenty tasks are too few to say that any language did better or worse.</li>
          <li>
            Run 1 marked one correct English answer wrong because of an error in our answer key (DA_PUB_0001). With the key
            corrected, English scored 16 of 18 in run 1.
          </li>
          <li>Between the runs we also let the model show its working in numeric tasks and raised the length limit.</li>
          <li>
            Both runs used {runs[0]!.model} on a local computer at temperature 0. <a href={doc("experiments/SMOKE_TEST.md")}>Notes on both runs</a>
          </li>
        </ul>
      </section>

      <section className="stack">
        <h2>Scores</h2>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Language</th>
                {[...runs].reverse().map((run) => (
                  <th key={run.id}>{run.label}: correct of scored</th>
                ))}
                <th>Awaiting a human rater, each run</th>
                <th>Prompt tokens compared with English, run 2</th>
              </tr>
            </thead>
            <tbody>
              {CONDITIONS.map((c) => (
                <tr key={c}>
                  <th>{NAMES[c]}</th>
                  {[...runs].reverse().map((run) => (
                    <td key={run.id}>
                      {run.summary[c].correct} of {run.summary[c].gradable}
                    </td>
                  ))}
                  <td>{runs[0]!.summary[c].pending}</td>
                  <td>{runs[0]!.size[c].tokens.toFixed(2)} times</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {tasks.map((task, index) => (
        <section className="stack" key={task.id} id={task.id}>
          <h2>
            Task {index + 1}: {task.subdomain.replaceAll("_", " ")} ({task.id})
          </h2>
          <p className="muted">
            Domain: {task.domain.replaceAll("_", " ")}. Scoring: {task.evaluationType.replaceAll("_", " ")}. First drafted
            in: {task.originalLanguage === "prs" ? "Dari" : "English"}.
          </p>
          {CONDITIONS.map((c) => {
            const item = task.items[c];
            const text = langOf(c);
            return (
              <div className="record stack" key={c}>
                <h3>{NAMES[c]}</h3>
                {item.context && (
                  <div className={item.code ? "doc codeblock" : "doc"} dir={item.code ? "ltr" : "auto"}>
                    {item.context}
                  </div>
                )}
                <p {...text} style={{ whiteSpace: "pre-wrap" }}>
                  {item.prompt}
                </p>
                {Object.entries(item.options).map(([label, option]) => (
                  <p key={label} {...text}>
                    {label}) {option}
                  </p>
                ))}
                <p>
                  <strong>Answer key:</strong> <span dir="auto">{item.reference}</span>
                </p>
                {[...runs].reverse().map((run) => {
                  const answer = run.answers[`${task.id}:${c}`]!;
                  return (
                    <div key={run.id} className="stack" style={{ gap: "0.25rem" }}>
                      <p>
                        <strong>{run.label}:</strong> {outcome(answer)}
                        {answer.cutOff && ", cut off at the length limit"}
                      </p>
                      <div className="doc" dir="auto" style={{ unicodeBidi: "plaintext" }}>
                        {answer.text}
                      </div>
                    </div>
                  );
                })}
              </div>
            );
          })}
        </section>
      ))}
    </div>
  );
}
