import type { Metadata } from "next";
import Link from "next/link";
import type { CSSProperties } from "react";
import { EnglishOnly } from "@/components/Parts";
import { doc, findings, type Choice, type Reading } from "@/lib/data";

export const metadata: Metadata = {
  title: "Early findings",
  description:
    "Early, unreviewed tests of how three AI models read and write Afghan Dari, and how many tokens it takes.",
};

const LANGUAGES: Record<string, string> = {
  eng_Latn: "English",
  fra_Latn: "French",
  arb_Arab: "Arabic",
  urd_Arab: "Urdu",
  tgk_Cyrl: "Tajik",
  uzn_Latn: "Uzbek",
  pes_Arab: "Iranian Persian",
  tur_Latn: "Turkish",
  hin_Deva: "Hindi",
  tuk_Latn: "Turkmen",
  swh_Latn: "Swahili",
  prs_Arab: "Afghan Dari",
  amh_Ethi: "Amharic",
  ckb_Arab: "Sorani Kurdish",
  pbt_Arab: "Southern Pashto",
  hau_Latn: "Hausa",
  no_passage: "No passage",
};

const percent = (part: number, whole: number) => `${((part / whole) * 100).toFixed(1)}%`;
const share = (part: number, whole: number) => `${Math.round((part / whole) * 100)}%`;
const signed = (value: number) => value.toFixed(1).replace("-", "−");
const range = (x: { low: number; high: number }) => `${signed(x.low)} to ${signed(x.high)}`;
const total = (c: Choice) => c.dari + c.iranian + c.both + c.neither;

function Bar({ label, value, text, tip }: { label: string; value: number; text: string; tip: string }) {
  return (
    <div className="bar-row" tabIndex={0}>
      <span>{label}</span>
      <span className="bar-track">
        <span className="bar" style={{ "--value": value } as CSSProperties} />
        <span className="num">{text}</span>
      </span>
      <span className="tip" role="tooltip">
        {tip}
      </span>
    </div>
  );
}

function ReadingBars({ result }: { result: Reading }) {
  return (
    <div className="stack">
      <h3>{result.model}</h3>
      <div className="bars">
        {["eng_Latn", "prs_Arab", "pes_Arab", "no_passage"].map((code) => {
          const right = result.correct[code]!;
          return (
            <Bar
              key={code}
              label={LANGUAGES[code]!}
              value={right / result.questions}
              text={percent(right, result.questions)}
              tip={`${right} of ${result.questions} correct`}
            />
          );
        })}
      </div>
    </div>
  );
}

function ChoiceRow({ label, choice }: { label: string; choice: Choice }) {
  const all = total(choice);
  const other = choice.both + choice.neither;
  const parts = [
    ["dari", choice.dari, "Dari word"],
    ["iranian", choice.iranian, "Iranian Persian word"],
    ["other", other, "neither"],
  ] as const;
  return (
    <div className="choice">
      <span>{label}</span>
      <span className="split" aria-hidden="true">
        {parts.map(([kind, n]) => n > 0 && <span key={kind} className={`part ${kind}`} style={{ flexGrow: n }} />)}
      </span>
      <span className="tip" role="tooltip">
        {parts.map(([, n, name]) => `${name} ${n}`).join(" · ")}, of {all}
      </span>
    </div>
  );
}

/** Rendered to static HTML, so it can be read without JavaScript. */
export default function Page() {
  const { writing, words, markers, tokens, tokensPerCorrect, readingSingle, readingBatch, languages } = findings;
  const [qwen, phi] = readingSingle as [Reading, Reading];
  const cases = total(writing.qwen);
  const requests: [string, Choice][] = [
    ["Claude, asked for Dari", writing.claude],
    ["Qwen, asked for Dari", writing.qwen],
    ["Qwen, told to avoid Iranian words", writing.qwenInstructed],
    ["Qwen, asked for Iranian Persian", writing.qwenIranian],
  ];
  const markerRows: [string, string][] = [
    ["Professional Dari translation", "professional Dari"],
    ["Claude, asked for Dari", "claude"],
    ["Qwen, asked for Dari", "qwen"],
    ["Qwen, told to avoid Iranian words", "qwenInstructed"],
    ["Professional Iranian Persian translation", "professional Iranian Persian"],
  ];
  const ratio = (code: string) => tokens.tokens[code]! / tokens.tokens.eng_Latn!;
  const extra = Math.round((tokensPerCorrect.prs_Arab! / tokensPerCorrect.eng_Latn! - 1) * 100);

  return (
    <div className="sections">
      <section className="stack">
        <EnglishOnly />
        <h1>Early findings</h1>
        <div className="stack" lang="en" dir="ltr">
          <p className="lede">
            One model we tested read Dari well, but when asked to write Dari it used Iranian Persian words.
          </p>
          <p>
            <strong>These results are early and unreviewed.</strong> No Dari speaker has checked them. They cover three
            models: Claude Opus 5.6, Qwen 3.6 35B and Phi-3 Mini. They are separate from our{" "}
            <Link href="/results/">20 pilot tasks</Link> and use text translated by professionals.
          </p>
          <dl className="facts">
            <div>
              <dt>
                <a href="#writing">Writing</a>
              </dt>
              <dd>
                Asked for Afghan Dari, Qwen chose the Iranian Persian word in {writing.qwen.iranian} of {cases} cases.
                Claude chose the Dari word in {writing.claude.dari}.
              </dd>
            </div>
            <div>
              <dt>
                <a href="#reading">Reading</a>
              </dt>
              <dd>
                The gap between English and Dari depended on the model: {qwen.gap.difference} points for Qwen,{" "}
                {phi.gap.difference} for the small, older Phi-3 Mini.
              </dd>
            </div>
            <div>
              <dt>
                <a href="#tokens">Tokens</a>
              </dt>
              <dd>The same sentences took {ratio("prs_Arab").toFixed(2)} times as many tokens in Dari as in English.</dd>
            </div>
          </dl>
        </div>
      </section>

      <section className="stack" id="writing" lang="en" dir="ltr">
        <h2>Asked for Dari, one model wrote Iranian Persian words</h2>
        <p>
          We found {cases} cases where professional translators used one word in Dari and a different one in Iranian
          Persian. Each model translated the same English sentences, and we counted which word it chose.
        </p>
        <div className="legend small" aria-hidden="true">
          <span className="key dari">Dari word</span>
          <span className="key iranian">Iranian Persian word</span>
          <span className="key other">Neither</span>
        </div>
        <div className="bars" aria-hidden="true">
          {requests.map(([label, choice]) => (
            <ChoiceRow key={label} label={label} choice={choice} />
          ))}
        </div>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Model and request</th>
                <th>Dari word</th>
                <th>Iranian Persian word</th>
                <th>Neither</th>
              </tr>
            </thead>
            <tbody>
              {requests.map(([label, c]) => (
                <tr key={label}>
                  <th>{label}</th>
                  <td className="num">{c.dari}</td>
                  <td className="num">{c.iranian}</td>
                  <td className="num">{c.both + c.neither}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <h3>The ten most common words</h3>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>English</th>
                <th>Dari</th>
                <th>Iranian Persian</th>
                <th>Qwen chose Dari</th>
                <th>Claude chose Dari</th>
              </tr>
            </thead>
            <tbody>
              {words.slice(0, 10).map((w) => (
                <tr key={w.dari}>
                  <th>{w.english}</th>
                  <td>
                    <span lang="fa-AF">{w.dari}</span>
                  </td>
                  <td>
                    <span lang="fa-IR">{w.iranian}</span>
                  </td>
                  <td className="num">
                    {w.qwen} of {w.cases}
                  </td>
                  <td className="num">
                    {w.claude} of {w.cases}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <h3>A second test, without our word list</h3>
        <p>
          We also learned {markers.dari_markers} Dari and {markers.iranian_markers} Iranian Persian marker words from other
          professional translations, leaving out every word in our own list. It points the same way.
        </p>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Text, same {markers.sentences} sentences</th>
                <th>Dari markers</th>
                <th>Iranian markers</th>
                <th>Dari share</th>
              </tr>
            </thead>
            <tbody>
              {markerRows.map(([label, name]) => {
                const m = markers.texts[name]!;
                return (
                  <tr key={name}>
                    <th>{label}</th>
                    <td className="num">{m.dari}</td>
                    <td className="num">{m.iranian}</td>
                    <td className="num">{share(m.dari, m.dari + m.iranian)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <h3>What this does not show</h3>
        <ul>
          <li>Whether either model&rsquo;s Dari is accurate, natural or easy to understand. A fluent speaker has to judge that.</li>
          <li>That readers would be confused. Many people know both words, and some pairs differ only in spelling.</li>
          <li>
            That Claude&rsquo;s Dari is better than the professionals&rsquo;. Its higher share could mean it overuses these
            words.
          </li>
          <li>How often this happens in ordinary text. We chose sentences where the two translations differ.</li>
        </ul>
        <p>Claude translated all the sentences in one session. Qwen translated them one at a time.</p>
      </section>

      <section className="stack" id="reading" lang="en" dir="ltr">
        <h2>How well a model read Dari depended on the model</h2>
        <p>
          Each model answered {qwen.questions} multiple-choice questions about short passages. Only the passage changed
          language. The questions and options stayed in English. &ldquo;No passage&rdquo; shows how many it gets right
          without reading anything.
        </p>
        <div className="two">
          <ReadingBars result={qwen} />
          <ReadingBars result={phi} />
        </div>
        <p>
          Phi-3 Mini did little better with a Dari passage than with none. The two models differ in size, age and training,
          so this does not show which of those matters.
        </p>
        <h3>Two stronger models under the same conditions</h3>
        <p>
          Claude and Qwen answered the same {readingBatch[0]!.questions} questions in batches of 30. Both gaps are small,
          and too close to tell apart.
        </p>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Model</th>
                <th>Questions</th>
                <th>English</th>
                <th>Afghan Dari</th>
                <th>Gap in points</th>
                <th>95% interval</th>
              </tr>
            </thead>
            <tbody>
              {[...readingBatch, ...readingSingle].map((r) => (
                <tr key={r.model + r.questions}>
                  <th>{r.model}</th>
                  <td>
                    {r.questions}, {r.questions === qwen.questions ? "one at a time" : "in batches of 30"}
                  </td>
                  <td className="num">{percent(r.correct.eng_Latn!, r.questions)}</td>
                  <td className="num">{percent(r.correct.prs_Arab!, r.questions)}</td>
                  <td className="num">{signed(r.gap.difference)}</td>
                  <td className="num">{range(r.gap)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p>An interval that includes 0 means the gap could be chance.</p>
        <h3>Dari next to 15 other languages</h3>
        <p>
          Qwen answered {languages[0]!.questions} of the questions, one at a time, with passages in 16 languages. Dari was
          towards the lower end of a close group. Only English, French, Arabic, Pashto and Hausa stood clearly apart from it,
          and with this many comparisons some of those differences could be chance.
        </p>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Passage</th>
                <th>Correct</th>
                <th>Dari minus this language, points</th>
                <th>95% interval</th>
              </tr>
            </thead>
            <tbody>
              {languages.map((l) => (
                <tr key={l.code} className={l.code === "prs_Arab" ? "highlight" : undefined}>
                  <th>{LANGUAGES[l.code]}</th>
                  <td className="num">{percent(l.correct, l.questions)}</td>
                  <td className="num">{l.difference === undefined ? "" : signed(l.difference)}</td>
                  <td className="num">
                    {l.low === undefined || l.high === undefined ? "" : range({ low: l.low, high: l.high })}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="stack" id="tokens" lang="en" dir="ltr">
        <h2>Dari took about 1.5 times as many tokens as English</h2>
        <p>
          Models read text in small pieces called tokens, and many AI services charge by the token. These are the same{" "}
          {tokens.sentences} professionally translated sentences, compared with English.
        </p>
        <div className="bars">
          {["eng_Latn", "prs_Arab", "pes_Arab"].map((code) => (
            <Bar
              key={code}
              label={LANGUAGES[code]!}
              value={ratio(code) / ratio("pes_Arab")}
              text={`${ratio(code).toFixed(2)}×`}
              tip={`${tokens.tokens[code]!.toLocaleString("en")} tokens`}
            />
          ))}
        </div>
        <p>
          In the batch reading test, Qwen used {tokensPerCorrect.prs_Arab} tokens per correct answer with Dari passages and{" "}
          {tokensPerCorrect.eng_Latn} with English ones, {extra}% more. A task written fully in Dari could differ.
        </p>
        <p>This is one model&rsquo;s way of splitting text. Other models split it differently, and tokens are not prices.</p>
      </section>

      <section className="stack" id="limits" lang="en" dir="ltr">
        <h2>Limits of all these tests</h2>
        <ul>
          <li>No Dari speaker has reviewed the results, our word list or the models&rsquo; translations.</li>
          <li>Three models cannot speak for all AI. Only Claude and Qwen did the writing test.</li>
          <li>The reading questions are public, so the models may have seen them. Many can be guessed without the passage.</li>
          <li>The professional translations may contain errors, which would make Dari look harder than it is.</li>
          <li>
            Claude was one of the models tested, and it was also used to run the tests. Fixed rules do the scoring, but
            someone independent should repeat them.
          </li>
          <li>We did not plan these tests in advance, and the intervals are not adjusted for making many comparisons.</li>
        </ul>
        <p>
          The <Link href="/results/">20 pilot tasks</Link> are a separate, smaller test that checks whether our software works.
        </p>
      </section>

      <section className="stack" lang="en" dir="ltr">
        <h2>Check it yourself</h2>
        <p>
          The passages come from <a href="https://github.com/facebookresearch/belebele">Belebele</a> and{" "}
          <a href="https://github.com/facebookresearch/flores">FLORES-200</a>. The full write-up has the methods and what
          other studies found.
        </p>
        <div className="actions">
          <a className="button primary" href={doc("research/literature_review.md")}>
            Full write-up, section 10
          </a>
          <a className="button" href={doc("experiments/reading/README.md")}>
            Every answer
          </a>
        </div>
      </section>
    </div>
  );
}
