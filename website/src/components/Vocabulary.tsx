"use client";

import { useMemo, useState } from "react";
import { lexicon } from "@/lib/data";
import { useLang } from "@/lib/i18n";

const fold = (s: string) =>
  s.toLowerCase().replaceAll("ي", "ی").replaceAll("ك", "ک").replaceAll("\u200c", "").replace(/\s+/g, " ").trim();

export function Vocabulary() {
  const { t } = useLang();
  const [query, setQuery] = useState("");
  const [domain, setDomain] = useState("");
  const domains = [...new Set(lexicon.entries.map((e) => e.domain))].sort();
  const wanted = fold(query);
  const shown = useMemo(
    () =>
      lexicon.entries.filter(
        (e) =>
          (!domain || e.domain === domain) &&
          (!wanted ||
            [e.lemma, ...e.variants, ...e.english, ...e.iranian, ...e.romanized].some((form) => fold(form).includes(wanted))),
      ),
    [wanted, domain],
  );
  return (
    <div className="sections">
      <section className="stack">
        <h1>{t("Afghan Dari vocabulary", "لغات دری افغانستان")}</h1>
        <p className="lede">
          {t(
            "Words that Afghan Dari often says differently from Iranian Persian. AI drafted every entry and none has been checked, so do not use this as a dictionary. Many words are used in both countries.",
            "کلماتی که در دری افغانستان اغلب با فارسی ایران فرق دارد. همه را هوش مصنوعی نوشته و هیچ‌کدام بررسی نشده است؛ پس از آن مانند قاموس استفاده نکنید. بسیاری از کلمات در هر دو کشور به کار می‌رود.",
          )}
        </p>
        <div className="controls">
          <label>
            {t("Search in Dari, English or Latin letters", "جستجو به دری، انگلیسی یا حروف لاتین")}
            <input type="search" dir="auto" value={query} onChange={(e) => setQuery(e.target.value)} />
          </label>
          <label>
            {t("Topic", "موضوع")}
            <select value={domain} onChange={(e) => setDomain(e.target.value)}>
              <option value="">{t("All topics", "همه")}</option>
              {domains.map((d) => (
                <option key={d} value={d}>
                  {d.replaceAll("_", " ")}
                </option>
              ))}
            </select>
          </label>
        </div>
        <p className="muted" role="status">
          {t(`${shown.length} of ${lexicon.entries.length} entries`, `${shown.length} از ${lexicon.entries.length} مدخل`)}
        </p>
        {shown.length > 0 ? (
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  <th>{t("Dari", "دری")}</th>
                  <th>{t("English", "انگلیسی")}</th>
                  <th>{t("Iranian Persian", "فارسی ایران")}</th>
                  <th>{t("In Latin letters", "با حروف لاتین")}</th>
                  <th>{t("Also in a public list", "در فهرست عمومی هم هست")}</th>
                </tr>
              </thead>
              <tbody>
                {shown.map((e) => (
                  <tr key={e.id}>
                    <th className="lemma" lang="fa-AF" dir="rtl">
                      {e.lemma}
                    </th>
                    <td lang="en">{e.english.join(", ")}</td>
                    <td lang="fa-IR" dir="rtl">
                      {e.iranian.join("، ")}
                    </td>
                    <td lang="fa-Latn-AF">{e.romanized.join(", ")}</td>
                    <td>{e.listed ? t("Yes", "بلی") : t("No", "نخیر")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p>{t("No entry matches. Try a shorter word or another topic.", "چیزی پیدا نشد. کلمهٔ کوتاه‌تر یا موضوع دیگری را امتحان کنید.")}</p>
        )}
      </section>
      <section className="stack">
        <h2>{t("Expressions", "اصطلاحات")}</h2>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>{t("Expression", "اصطلاح")}</th>
                <th>{t("Word for word", "معنای لفظی")}</th>
                <th>{t("What it means", "منظور")}</th>
              </tr>
            </thead>
            <tbody>
              {lexicon.expressions.map((x) => (
                <tr key={x.id}>
                  <th className="lemma" lang="fa-AF" dir="rtl">
                    {x.expression}
                  </th>
                  <td lang="en">{x.literal}</td>
                  <td lang="en">{x.meaning}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
