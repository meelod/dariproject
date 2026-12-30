import type { Metadata } from "next";
import Link from "next/link";
import { EnglishOnly } from "@/components/Parts";
import { doc } from "@/lib/data";

export const metadata: Metadata = { title: "Research" };

export default function Page() {
  return (
    <div className="sections">
      <section className="stack">
        <EnglishOnly />
        <h1>The question and the plan</h1>
        <p className="lede">
          For the same practical task, does a person asking in Dari get a correct answer as often as a person asking in
          English? We do not assume the answer. Finding no gap would be a result too.
        </p>
      </section>

      <section className="stack" lang="en" dir="ltr">
        <h2>What we compare</h2>
        <dl className="facts">
          <div>
            <dt>English and Dari</dt>
            <dd>The main question: does the language change whether the answer is right?</dd>
          </div>
          <div>
            <dt>Dari script and Latin letters</dt>
            <dd>Many people type Dari in Latin letters. Does that cost them accuracy?</dd>
          </div>
          <div>
            <dt>Dari and Iranian Persian</dt>
            <dd>The script is the same and much vocabulary is shared. Does the variety still matter?</dd>
          </div>
          <div>
            <dt>Cheap fixes</dt>
            <dd>Does a clearer instruction, or a short list of Dari words, improve the answers, and at what cost?</dd>
          </div>
        </dl>
      </section>

      <section className="stack" lang="en" dir="ltr">
        <h2>How others have approached it</h2>
        <p>
          We are not the first to test AI in Dari. This project adds the same practical task across four language
          conditions, in the open. The <a href={doc("research/literature_review.md")}>full review</a> gives sources and
          says what we could not verify.
        </p>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Work</th>
                <th>What it covers</th>
                <th>What it leaves open</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <th>
                  <a href="https://github.com/FraidoonOmarzai/Dari-Pashto-LLM-v0.1">AfghanEval</a>, 2026
                </th>
                <td>Afghan Dari and Pashto questions, translation and dialect, rated by native speakers</td>
                <td>We found no matching English, Iranian Persian or Romanized versions of each task</td>
              </tr>
              <tr>
                <th>
                  <a href="https://aclanthology.org/2026.silkroadnlp-1.10/">Arnob and Mahi</a>, 2026
                </th>
                <td>Five small models on Persian, Dari and Tajiki</td>
                <td>Dari appears only in the translation data</td>
              </tr>
              <tr>
                <th>
                  <a href="https://github.com/MurtazaKafka/sawda-bench">Sawda</a>, 2026
                </th>
                <td>Whether translation keeps the intent of Dari trade messages</td>
                <td>Everyday questions and documents</td>
              </tr>
              <tr>
                <th>
                  <a href="https://arxiv.org/abs/2305.15425">Petrov et al.</a>, 2023
                </th>
                <td>How token counts differ between languages, by up to 15 times</td>
                <td>Whether the longer Dari prompts also lead to worse answers</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <section className="stack" lang="en" dir="ltr">
        <h2>How a test works</h2>
        <ol>
          <li>The model gets each task in all four languages, in a shuffled order, with the same settings.</li>
          <li>Fixed rules score the answers that have one right value. No AI grades another AI.</li>
          <li>Open-ended answers wait for human raters.</li>
          <li>We compare languages task by task, because four versions of one task are not four separate tasks.</li>
        </ol>
        <p>
          The <a href={doc("research/statistical_analysis_plan.md")}>analysis plan</a> is a draft. It will be frozen before
          any run that is meant to answer the question.
        </p>
      </section>

      <section className="stack" lang="en" dir="ltr">
        <h2>Limits you should know</h2>
        <ul>
          <li>No Dari speaker has checked the tasks or vocabulary. The Dari may be unnatural or lean towards Iranian Persian.</li>
          <li>There are 20 pilot tasks. Even 200 would often miss a modest difference between languages.</li>
          <li>People spell Romanized Dari in many ways. Each task here uses one.</li>
          <li>One way of writing Dari cannot stand for every region or speaker.</li>
        </ul>
      </section>

      <section className="stack" lang="en" dir="ltr">
        <h2>What we have found so far</h2>
        <p>
          Early, unreviewed tests of reading, writing and token use are on the <Link href="/findings/">findings page</Link>. They
          are exploratory and do not answer the main question above.
        </p>
      </section>

      <section className="stack" lang="en" dir="ltr">
        <h2>What happens next</h2>
        <ol>
          <li>Find at least two Dari reviewers, and settle whether ethics approval is needed.</li>
          <li>Correct the tasks and write harder ones.</li>
          <li>Run the first real comparison on reviewed tasks.</li>
          <li>Study costs and funding, which has not started.</li>
        </ol>
      </section>
    </div>
  );
}
