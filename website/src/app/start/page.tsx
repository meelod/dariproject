import type { Metadata } from "next";
import { EnglishOnly } from "@/components/Parts";
import { doc, REPO } from "@/lib/data";

export const metadata: Metadata = { title: "Get started" };

export default function Page() {
  return (
    <div className="sections">
      <section className="stack">
        <EnglishOnly />
        <h1>Run it yourself</h1>
        <p className="lede">
          Everything runs on your own computer. You need <a href="https://docs.astral.sh/uv/">uv</a>, which also installs
          Python if you do not have it.
        </p>
      </section>
      <section className="stack" dir="ltr" lang="en">
        <h2>Install</h2>
        <pre tabIndex={0}>
          <code>{`git clone ${REPO}.git\ncd dariproject\nuv sync --all-packages`}</code>
        </pre>
      </section>
      <section className="stack" dir="ltr" lang="en">
        <h2>Work with Dari text</h2>
        <pre tabIndex={0}>
          <code>{`from darikit import lookup, tokenize

[t.text for t in tokenize("نمره ۱۲٫۵ گرفتم.")]
# ['نمره', '۱۲٫۵', 'گرفتم', '.']

lookup("پوهنتون")[0].entry.english_glosses
# ('university',)`}</code>
        </pre>
        <p>
          <a href={doc("packages/darikit/README.md")}>DariKit guide</a>
        </p>
      </section>
      <section className="stack" dir="ltr" lang="en">
        <h2>Test a model</h2>
        <p>Try the whole process with a fake model first. It needs no network and costs nothing.</p>
        <pre tabIndex={0}>
          <code>uv run dariaccess run --config experiments/configs/mock.yaml</code>
        </pre>
        <p>
          To test a real model on your computer, install it in Ollama and follow the{" "}
          <a href={doc("packages/dariaccess/README.md")}>DariAccess guide</a>.
        </p>
      </section>
      <section className="stack" dir="ltr" lang="en">
        <h2>Review the Dari</h2>
        <p>This creates one web page that a Dari speaker can fill in offline and send back.</p>
        <pre tabIndex={0}>
          <code>{`uv run dariaccess review-export datasets/benchmark/pilot_v0.1.0.jsonl \\
  --condition prs_Arab --reviewer r1 --output review_r1.html`}</code>
        </pre>
      </section>
    </div>
  );
}
