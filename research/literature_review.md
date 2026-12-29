# Literature and software review

Date of review: 2026-12-29. Bracketed `@` keys refer to [related_work.bib](related_work.bib).

**How to read this.** *Established* means a source we opened reports it. *Hypothesis* means we intend to test it. *Proposed contribution* means it is ours to deliver and has not been delivered yet. Unless stated otherwise we read papers' abstracts and repository or dataset pages; full text was read only where marked **(PDF read)**. Items we could not verify are listed at the end.

## 1. Summary

1. **The closest work is AfghanEval**, from the Afghanistan Artificial Intelligence Institute (AAII) [@afghaneval-aaii-2026]. It already covers Afghan Dari QA, instructions, summarisation, translation and dialect. Its v1.0 plan, due to start on 4 January 2027, adds Afghan authenticity, dialect robustness and cultural knowledge, with 3+ annotators. **Dialect fidelity, cultural knowledge and "a native-written Dari benchmark" are therefore not novel contributions of this project.**
2. **A large Dari deficit cannot be assumed.** In AAII's blind baseline, Llama 3.1 8B was rated correct on 90% of its sampled Dari answers and Qwen3-8B on 80%, with mean Afghan-dialect ratings of 4.47 and 4.17 out of 5. That is 30 answers per language per model, and there was no paired English arm for those questions. In the same baseline, English→Dari translation was much weaker than Dari→English.
3. **Evidence elsewhere points to a script effect.** Studies of Indian languages, Urdu and Sinhala report worse results on romanized input (§5). We did not find a public Romanized Dari benchmark; a commercial firm says it offers one as a service [@ariana-nexus-llm-eval].
4. **Cost per correct answer is an established measure**, formalised as *cost-of-pass* [@erol2026costofpasseconomicframeworkevaluating]. Our "cost per successful task" is an application of it, not a new metric.
5. **Recommended narrower contribution:** paired measurement of the *same* practical, document-grounded task across `eng_Latn`, `prs_Arab`, `pes_Arab` and `prs_Latn`, reported with cost per successful task and the gain from low-cost interventions.

## 2. Dari-specific evaluation and data

### AfghanEval and Dari-Pashto-LLM (AAII) — closest overlap
- **Authors, date:** Fraidoon Omarzai / AAII; repository created 2026-11-17, last pushed 2026-12-17 [@afghaneval-aaii-2026].
- **Objective:** an open model, instruction dataset and benchmark for Afghan Dari and Pashto.
- **Size:** v0.1 is planned at 200 items, 100 per language. The public dev split has 142 (71 Dari: 21 QA, 17 instruction, 11 summarisation, 22 translation). v1.0 is planned at 800 scored items plus a safety module.
- **Evaluation:** chrF++, dialect-marker counts and blind native ratings, with a second rater on 20%. v1.0 plans Krippendorff's alpha and bootstrap intervals.
- **Software:** harness, loaders, blind-rating tools. **Licence:** code Apache-2.0; own items CC BY 4.0 (GitHub does not auto-detect the licence file).
- **Limitations:** small rated samples, still in development; results table empty and no GitHub release when we looked.
- **Relevance to DariKit:** its Dari/Iranian marker list can corroborate lexicon entries. **To DariAccess:** direct overlap on dialect and culture. We found no English-paired, Iranian-Persian-paired or Romanized condition in its plan.
- **Redistributable:** the dev split, under CC BY 4.0. The test split is private and must stay so.
- **Collaboration:** the strongest candidate. Shared reviewers, a shared marker list and complementary task families would serve both projects.

### One Language, Three of Its Voices **(PDF read)**
- **Authors, date:** Arnob and Mahi, March 2026 [@arnob-mahi-2026-one].
- **Objective:** five open models (1.5B–4B) on sentiment, translation, NLI and QA across Iranian Persian, Dari and Tajiki.
- **Size:** a pool of over 240,000 samples, 1,000 test instances per task.
- **Evaluation:** accuracy, macro-F1, exact match, BLEU, chrF; English prompts only.
- **Key limitation for us:** its Table 1 shows Dari only in the FLORES-200 translation data; sentiment, NLI and QA are Iranian Persian. The Dari vocabulary analysis is qualitative. The authors note that Tajiki results confound script with dialect.
- **Finding:** base models "often over-corrected" Dari towards the Tehrani standard, reported qualitatively.
- **Licence, redistribution:** not checked for its code; the underlying datasets carry their own terms.
- **Relevance:** motivates measuring substitution, and separating script from variety. **Gap left:** native Dari task completion.

### Sawda
- **Author, date:** Murtaza Nikzad, August 2026 [@sawda-bench-2026; @sawda-writeup-2026].
- **Objective:** whether translation preserves intent in Dari/Farsi–English trade messages.
- **Size:** 60 native-validated items, six systems, 180 blind judgments on a 30-item subset, one native validator.
- **Finding relevant to method:** two LLM judges matched the human labels exactly 48% and 49% of the time (kappa 0.14 and 0.17), below the 80% bar set in advance.
- **Licence:** **none found**, so its data must not be copied or redistributed without permission.
- **Relevance to DariAccess:** a reason not to use LLM judges as ground truth for Dari; also a good precedent for request caching and constructed blindness. **Collaboration:** a Dari-speaking researcher with annotation experience.

### ADAT terminology dataset
- **Author, date:** QH VisionX, April 2026 [@adat-2026]. **Size:** the published file has **3 entries**. **Licence:** MIT.
- **Relevance:** negligible at its current size. Its Dari term for "artificial intelligence" (هوش مصنوعی) is also the Iranian term, which shows that shared vocabulary is normal.

### DariBERT
- **Author, date:** Hugging Face user `hahang`, 2026 [@daribert-2026].
- **Objective:** adapt ParsBERT towards Dari. **Size:** 211 vocabulary entries (207 unique Dari forms). **Licence:** Apache-2.0.
- **Limitations:** the card calls it an experimental learning project, not a fully trained Dari model.
- **Relevance to DariKit:** the published vocabulary CSV can corroborate entries, with attribution. **To DariAccess:** none directly.

### Dari emotion resources
- **LetHerLearn** [@hussiny2023emotionanalysistweetsbanning]: 7,600 manually annotated Dari tweets about the ban on women's education.
- **PersianEmo** [@hussiny-etal-2024-persianemo]: combines Dari and Farsi emotion data.
- **Relevance:** native Dari text, but a classification task on sensitive content. Dataset licences were not checked; do not reuse before checking.

### APARSIN
- **Authors, date:** Jafari et al., 2026 [@jafari-etal-2026-aparsin]. **Objective:** sentiment and translation over 14 Iranic varieties.
- **Caution:** "Zoroastrian Dari" (`gbz`) in this paper is a different language from Afghan Dari (`prs`). The paper also includes Kabuli Dari material.
- **Relevance:** no practical task completion. Data licence not verified.

## 3. Identifying Dari versus Iranian Persian

- **Malmasi and Dras (2015) (PDF read)** [@malmasi-dras-2015-persian-dari]: 28,000 news sentences, 14,000 per variety; 96% accuracy in domain, about 87% on 79,000 out-of-domain sentences, all of them Iranian Persian because no other Dari corpus was available. Publishes a feature-derived lexicon sample. We did not find a download or licence for the corpus.
- **PALI** [@ahmadi-etal-2023-pali]: identification across Perso-Arabic-script languages, including "unconventional" writing.
- **lct-iranic-lid** [@lct-iranic-lid-2026]: a gated dataset whose metadata lists `prs` and over a million rows; no licence stated, contents not inspected.
- **Implication for DariKit:** separation is feasible on news text, but we hold no licensed training corpus. A transparent lexical baseline that abstains is the honest starting point.
- **Codes:** `prs` (Dari, Afghan Persian) and `pes` (Iranian Persian) are individual languages under the macrolanguage `fas`/`fa` [@iso639-3-prs; @iana-subtags]. A dataset tagged only `fa` does not say which variety it holds.

## 4. Persian toolkits

| | Hazm [@hazm-repo] | Parsivar [@mohtaj-etal-2018-parsivar] | DadmaTools [@etezadi-etal-2022-dadmatools; @jafari-etal-2025-dadmatools] | Shekar [@Amirivojdan_2025] |
|---|---|---|---|---|
| Licence | MIT | MIT | Apache-2.0 | MIT |
| Last push seen | 2026-04 | 2024-01 | 2025-08 | 2026-10 |
| Language target | Persian | Persian | Persian | Persian |
| Scope | normalise, tokenise, tag, parse, embed | preprocessing, tagging, parsing, spelling | neural pipelines, adapters | normalisation, tokenisation, ONNX models |
| Python | 3.12+ | older; NLTK-based | 3.11–3.12 | 3.11+ |

None of the four documents Afghan Dari support in what we read. We ran Hazm 0.12.1 on four Dari sentences and one normaliser string. It kept پوهنتون and ZWNJ compounds intact, but:

- its default word tokenizer split `۱۲٫۵`, a URL and an email address into pieces;
- it joined a verb phrase with an underscore (`آمده_بودند`);
- its default normaliser turned the Pashto letter ښ in `پښتو` into س.

These are defaults for a different goal, not defects, and five strings are not a benchmark. They do explain why DariKit needs offset-preserving, non-substituting behaviour. Parsivar also documents a "Pinglish" (Latin to Persian script) option, which is a useful baseline for Romanized input. All four licences allow reuse with attribution; contributing Dari support upstream is worth raising with maintainers.

## 5. Romanized input

*Established for other languages:*
- **Script Gap** [@khullar-etal-2026-script]: real health messages in five Indian languages and Nepali; consistent degradation on romanized messages, with gaps of up to 24 points.
- **Urdu idioms** [@khan-akter-2026-evaluating]: native-script performance is relatively stable, while unstandardised Roman Urdu causes consistency problems.
- **Sinhala** [@rajapakse2026scriptsensitivitybenchmarkinglanguage]: 24 open models degrade sharply on romanized text, measured by perplexity rather than by task success.

*Persian transliteration work* mostly concerns Tajik Cyrillic and Perso-Arabic [@merchant2025connectingpersianspeakingworldtransliteration; @merchant2025parstranslittrulyversatiletajikfarsi]. A 9.8-million-pair Finglish dataset exists [@finglish-large-2026], but it is rule-generated from Persian text, so it does not document how Afghans type.

*Romanized Dari:* **we did not find** a public dataset, corpus or LLM benchmark. Ariana Nexus states that it tests Romanized Dari commercially, with native-written prompts, natural spelling variation and a script twin per item [@ariana-nexus-llm-eval]. The gap is therefore an *open, reproducible* resource, not the idea. Its method also carries a warning: rule-converted or single-spelling Romanized prompts do not represent real typing.

Searches run on 2026-12-29, all with limited recall:
- web: "Romanized Dari OR Persian transliteration dataset Finglish …"; "Romanized Dari dataset OR corpus …"; "Romanized Persian Finglish LLM benchmark question answering …"; "LLM performance romanized user input vs native script …"
- arXiv API: `Dari AND Romanized` (0 results), `Finglish` (0 results), `Romanized AND Persian` (3 results, none relevant)
- Hugging Face datasets: search `dari`, search `finglish`, filter `language:prs`

## 6. Multilingual benchmarks and frameworks

| Resource | Coverage relevant here | Size | Licence | Note |
|---|---|---|---|---|
| FLORES-200 / FLORES+ [@nllbteam2022languageleftbehindscaling; @flores-plus] | `prs_Arab` and `pes_Arab` | translated sentences, dev and devtest | CC BY-SA 4.0, gated | access terms ask users not to re-host where crawlers can reach it |
| Belebele [@bandarkar-etal-2024-belebele] | `pes_Arab`; **no `prs_Arab`** | 900 questions per variety, 122 varieties | CC BY-SA 4.0 | parallel reading comprehension |
| Global-MMLU [@singh-etal-2025-global] | `fa`; **no `prs`** | 42 languages | Apache-2.0 | mixes machine translation, professional translation and post-edits |
| MuBench [@han-etal-2026-mubench] | Persian; no separate Dari found in the PDF text | 61 languages, 3.9M samples | not checked | reports persistent English/low-resource disparity |
| HELM [@liang2023holistic; @helm-repo] | English-centred framework | 7 metrics, 16 core scenarios | Apache-2.0 | in maintenance mode since 2026-06-01 |
| SEA-HELM [@susanto-etal-2025-sea] | Southeast Asian languages | five pillars | MIT (repository) | regional linguistic and cultural evaluation |

**Relevance.** HELM's multi-metric reporting and SEA-HELM's regional, culture-aware design inform DariAccess. We do not build on the HELM codebase, because it is in maintenance mode and our need is small. FLORES+ is a useful external check on translation, loaded from its source and never copied here. The [awesome-SilkRoadNLP](https://github.com/SilkRoadNLP/awesome-SilkRoadNLP) list describes Dari computational work as "extremely limited" and accepts contributions [@awesome-silkroadnlp]; it has no detected licence.

**Practical-query precedent.** XLingEval compares LLM answers to healthcare queries across languages [@jin2023betteraskenglishcrosslingual], so asking whether users get equally useful answers in different languages is also not new in itself.

## 7. Tokenization, cost and inequality

*Established:*
- The same text can differ in token length by up to 15 times between languages, and disparities remain in tokenizers trained for multilingual use [@NEURIPS2023_74bb24dc].
- Speakers of many languages pay more through a commercial API while getting poorer results, across 22 languages [@ahia-etal-2023-languages].
- Language technology performance is systematically unequal across languages [@blasi-etal-2022-systematic].
- Cost-of-pass combines accuracy and inference price into the expected cost of a correct answer [@erol2026costofpasseconomicframeworkevaluating].

*Not established in what we read:* these quantities measured for Afghan Dari and Romanized Dari on the same tasks.

## 8. Evaluation by LLM judges

Strong judges agreed with human preferences over 80% of the time on MT-Bench and Chatbot Arena [@zheng2023judgingllmasajudgemtbenchchatbot]. On Dari trade messages the figure was under half [@sawda-writeup-2026]. The tasks differ, so the numbers are not directly comparable, but agreement clearly has to be shown for Dari before a judge is used.

## 9. Policy and public goods

- Stanford HAI's white paper describes the digital divide in LLM development and recommends strategic investment, participatory research and equitable data ownership [@pava-etal-2025-language-gap].
- The Digital Public Goods Standard sets nine indicators, including open licensing, clear ownership, documentation and privacy [@dpg-standard]. It is a sensible checklist for a DariKit data release.
- One web search found programme and funding pages but **no study comparing the cost-effectiveness of funding open low-resource datasets with buying commercial access**. One search is weak evidence of absence; Phase 5 needs a proper economics search.

## 10. Position

**Established findings we rely on:** script and tokenization disparities exist in other languages; Dari and Iranian Persian are lexically distinguishable in news text; LLM judges were unreliable in one Dari study.

**Hypotheses we will test:** listed in [research_questions.md](research_questions.md). None is assumed true.

**Proposed contributions, not yet delivered:**
1. An open set of practical, mostly document-grounded tasks, each paired across four language conditions.
2. Estimates of success, tokens and cost per successful task on those pairs.
3. The gain and incremental cost of explicit instruction and lexicon-assisted prompting.
4. DariKit: offset-preserving processing with provenance on every lexical entry.

**Not claimed:** priority over other work, a Dari dialect or culture benchmark, a new cost metric, or any linguistic validation.

**Recommended contacts** (for the project author to make): AAII, about complementary scope and shared review; Murtaza Nikzad, about review and the licence of Sawda. No contact has been made and neither is a collaborator.

## 11. Not verified

- Full text of Blasi et al., Ahia et al., Petrov et al., Cost-of-Pass, Shekar, Parsivar, DadmaTools, HELM, SEA-HELM, Global-MMLU, NLLB, the Hazm documentation and the HAI paper.
- Dataset licences for LetHerLearn, PersianEmo, APARSIN and MuBench.
- Availability and licence of the Malmasi–Dras corpus.
- Mozilla Common Voice and UNDP pages: both sites blocked our requests, so they are not cited.
- Ariana Nexus's claims, which come from its own marketing page.
