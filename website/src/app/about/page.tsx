import type { Metadata } from "next";
import { EnglishOnly } from "@/components/Parts";
import { doc, REPO } from "@/lib/data";

export const metadata: Metadata = { title: "About" };

export default function Page() {
  return (
    <div className="sections">
      <section className="stack">
        <EnglishOnly />
        <h1>About this project</h1>
        <p className="lede" lang="en" dir="ltr">
          Meelod Waheed, a software engineer with a computer science degree, started this project to find out whether AI
          serves people equally well whatever language they use.
        </p>
      </section>
      <section className="stack" lang="en" dir="ltr">
        <h2>Who has contributed</h2>
        <dl className="facts">
          <div>
            <dt>Author and maintainer</dt>
            <dd>Meelod Waheed</dd>
          </div>
          <div>
            <dt>Dari reviewers</dt>
            <dd>
              None yet. <a href={doc("CONTRIBUTING.md")}>See how to help</a>.
            </dd>
          </div>
          <div>
            <dt>Use of AI</dt>
            <dd>
              Claude, an AI model made by Anthropic, wrote most of the code, tasks, vocabulary, translations and text,
              including this site.
            </dd>
          </div>
          <div>
            <dt>Institutions and funding</dt>
            <dd>None</dd>
          </div>
        </dl>
      </section>
      <section className="stack" lang="en" dir="ltr">
        <h2>Cite it</h2>
        <p>Please say that the tasks are unreviewed, and give the commit you used.</p>
        <pre tabIndex={0}>
          <code>{`@software{waheed_dariproject_2026,
  author  = {Waheed, Meelod},
  title   = {DariKit and DariAccess},
  version = {0.1.0},
  year    = {2026},
  url     = {${REPO}}
}`}</code>
        </pre>
      </section>
      <section className="stack" lang="en" dir="ltr">
        <h2>Licence</h2>
        <p>
          The code is open source under Apache-2.0. The original data and text are under CC BY 4.0: use them freely, with
          credit. The fonts, IBM Plex and Noto Naskh Arabic, are under the SIL Open Font License.{" "}
          <a href={doc("DATA_LICENSES.md")}>Licence details</a>
        </p>
      </section>
    </div>
  );
}
