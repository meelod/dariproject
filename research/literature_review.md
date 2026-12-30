# Literature and software review

Date of review: 2026-12-29. Bracketed `@` keys refer to [related_work.bib](related_work.bib).

**How to read this.** *Established* means a source we opened reports it. *Hypothesis* means we intend to test it. *Proposed contribution* means it is ours to deliver and has not been delivered yet. Unless stated otherwise we read papers' abstracts and repository or dataset pages; full text was read only where marked **(PDF read)**. Items we could not verify are listed at the end.

## 1. Summary

1. **The closest work is AfghanEval**, from the Afghanistan Artificial Intelligence Institute (AAII) [@afghaneval-aaii-2026]. It already covers Afghan Dari QA, instructions, summarisation, translation and dialect. Its v1.0 plan, due to start on 4 January 2027, adds Afghan authenticity, dialect robustness and cultural knowledge, with 3+ annotators. **Dialect fidelity, cultural knowledge and "a native-written Dari benchmark" are therefore not novel contributions of this project.**
2. **A large Dari deficit cannot be assumed.** In AAII's blind baseline, Llama 3.1 8B was rated correct on 90% of its sampled Dari answers and Qwen3-8B on 80%, with mean Afghan-dialect ratings of 4.47 and 4.17 out of 5. That is 30 answers per language per model, and there was no paired English arm for those questions. In the same baseline, English→Dari translation was much weaker than Dari→English.
3. **Evidence elsewhere points to a script effect.** Studies of Indian languages, Urdu and Sinhala report worse results on romanized input (§5). We did not find a public Romanized Dari benchmark; a commercial firm says it offers one as a service [@ariana-nexus-llm-eval].
4. **Cost per correct answer is an established measure**, formalised as *cost-of-pass* [@erol2026costofpasseconomicframeworkevaluating]. Our "cost per successful task" is an application of it, not a new metric.
5. **We ran small tests of our own** (§10), all exploratory. The reading gap between English and Dari ran from about 1 to 35 points depending on the model and set-up. Asked to write Afghan Dari, one model used Iranian Persian vocabulary almost throughout and another did not.
6. **Recommended narrower contribution:** paired measurement of the *same* practical, document-grounded task across `eng_Latn`, `prs_Arab`, `pes_Arab` and `prs_Latn`, reported with cost per successful task and the gain from low-cost interventions.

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

## 10. Ways to look for a language gap, and what is known for Dari

Added 2026-12-29. Web searches with limited recall. We read abstracts and selected tables, not full papers. "None found" describes our search, not the literature.

| Kind of gap | Found elsewhere | Dari |
|---|---|---|
| Token cost | Up to 15× between languages [@NEURIPS2023_74bb24dc] | **Measured here:** 1.49× English (§10.1) |
| Reading a document | Accuracy varies across 122 language varieties [@bandarkar-etal-2024-belebele] | **Measured here** (§10.2); the benchmark itself has no Dari |
| Writing against reading | Not compared here | **Measured here** (§10.3). Gemini 2.5 Flash: chrF 42.7 into Dari and 65.1 out of it, 10 sentences each way [@lian2025lingbenchlinguisticallyinformedbenchmarkreasoning]. AfghanEval reports the same direction (§1) |
| Drift to a standard variety | Models tested in 15 languages, not including Persian, do not always answer in the language asked for [@marchisio2025understandingmitigatinglanguageconfusion] | Drift towards Tehrani Persian reported qualitatively [@arnob-mahi-2026-one]; **measured here**, and it differs sharply between two models (§10.3) |
| Understanding against reasoning | Failure to understand the input explained most of the gap; translating about 20% of inputs raised average accuracy from 81.1 to 88.0 with Qwen3-4B [@kang2026multilingualreasoninggapsemerge] | None found |
| Same answer in every language | Larger models know more but are not more consistent [@qi-etal-2023-cross] | None found |
| Following instructions | 25–35 points between high- and low-resource languages, over 30 languages [@zeng2025marcobenchmifmultilingualinstructionfollowingcapability]; more errors in non-Latin scripts [@he2024multiifbenchmarkingllmsmultiturn] | None found |
| Cultural knowledge | Average model score 79% for the US in English, 51% for Iran in Persian, 12% for Ethiopia in Amharic [@myung2025blendbenchmarkllmseveryday] | Afghanistan is not in that benchmark. AfghanEval plans cultural items |
| Knowing when it is unsure | Instruction tuning made confidence less reliable, most of all in lower-resource languages [@gupta-mitkov-2026-overconfidence; @huang2026investigatingmultilingualcalibrationeffects] | None found |
| Made-up answers | Rate per word showed no link to how much of a language is online, across 30 languages [@islam2026llmshallucinatelanguagesrealistic] | None found |
| Usefulness of real help | Asylum scenarios: 3.86 of 5 in English, 2.92 averaged over Arabic, Farsi, Pashto and Kurdish [@pakzad-2026-salt] | Dari was not included |
| Safety | Harmful requests passed GPT-4's filter 79% of the time with low-resource languages combined, under 1% in English [@yong2024lowresourcelanguagesjailbreakgpt4]. Transliteration is a separate weakness [@ifebi2026minionesecomprehensivebenchmarkmechanistic] | None found |
| Harmful-content detection | Zero-shot offensive-language F1 68–82 in Persian and 57–72 in Pashto [@bokaei-etal-2026-benchmarking] | One Dari misinformation dataset: 9,224 videos, best accuracy 76.6% with a fine-tuned encoder [@baktash2026darimisharmawaremodelingdari]. A 2022 report argues moderation errors are more likely in Dari and Pashto, without measuring them [@khan-2022-dari-pashto] |
| Speech recognition | Zero-shot Whisper word error rate of 90–297% on Pashto [@rahman2026benchmarkingmultilingualspeechmodels] | No published Dari benchmark found. Omnilingual ASR lists Persian; we found no separate Dari entry in its text [@omnilingualasrteam2025omnilingualasropensourcemultilingual] |
| Search and citation | Retrieval prefers high-resource languages and the language of the question [@park2025investigatinglanguagepreferencemultilingual] | None found |
| Political framing | Prompt language explained about five times more variation than choice of model, over 16 languages [@amayuelas2026clashlanguagespoliticalneutrality] | None found |
| Text to learn from | HPLT 2.0 has 2.86 trillion English words and 88.6 billion Iranian Persian words [@hplt2-cleaned] | 1.84 billion words: about 1 for every 48 Iranian Persian words. Automatic language labels may put some Dari under Persian |

**Evidence against assuming a gap.** One study found a gap in multilingual maths, then showed that it mostly disappeared after correcting translation errors and answer extraction [@peter2026mindgapnottranslation]. GPT-4.1 scored 83.1% in Persian and 80.7% in English on Iranian medical exams [@kalahroodi2026persianmedqaevaluatinglargelanguage]. Some small models translated Dari better than Iranian Persian, which the authors attribute to easier test sentences [@arnob-mahi-2026-one].

### Studies of other languages that suggest what to expect

| Study | Languages | Finding | What it suggests for Dari |
|---|---|---|---|
| TALIM [@rashidov-etal-2026-talim] | Tajik, a close relative of Dari written in Cyrillic | 9,136 native exam questions. Translating to English helped open models by 1.4 to 14.3 points; converting to Persian script changed scores by about 1 point | The bottleneck may be understanding, not script |
| Left Behind [@beibitkhan2026leftbehindcrosslingualtransfer] | Kazakh, Mongolian | 13.8 to 16.7 points below English, while the text stayed fluent; 50 questions | Fluent Dari is no sign of a correct answer |
| TUMLU [@isbarov2025tumluunifiednativelanguage] | Nine Turkic languages, including Uzbek | Native school questions, with results compared across alphabets | A model for native Dari exam questions |
| IrokoBench [@adelani2025irokobenchnewbenchmarkafrican] | 17 African languages | Large gap to English and French; translating to English first helped larger English-centred models | Test translate-first (§10.2) |
| AfroBench [@ojo2025afrobenchgoodlargelanguage] | 64 African languages | Gaps on most tasks, varying with how much text a language has | Compare with the web-text row above |
| AL-QASIDA [@robinson2025alqasidaanalyzingllmquality] | Eight Arabic dialects | Models understand dialects better than they produce them, and answer in Modern Standard Arabic instead | Dari may be pulled towards Iranian Persian in the same way (§10.3) |
| IndicGenBench [@singh2024indicgenbenchmultilingualbenchmarkevaluate], MILU [@verma2025milumultitaskindiclanguage] | 29 and 11 Indian languages | Every language behind English when writing; weakest on local law, arts and culture | Test Afghan-specific knowledge separately |
| Comprehension in 12 languages [@moskvina2026multilinguallargelanguagemodels] | 12 languages | English was not the best language: several Romance languages beat it | English is a comparison point, not a ceiling |

### 10.1 Token cost, measured
300 professionally translated FLORES-200 devtest sentences, in batches of 15, counted by `qwen3.6:35b-a3b`. Dari used 12,663 tokens against 8,507 in English, **1.49×** (batches 1.36 to 1.65). Iranian Persian used 1.55×. The pilot's own prompts gave 1.39× and 1.38×, so the gap is not a product of the pilot's wording. One tokenizer only. Script: `scripts/token_check.py`.

**Tokens per correct answer.** On 450 reading questions in batches of 30 (§10.2), the same model used 225 tokens per correct answer with Dari passages and 172 with English ones, 31% more. Questions, options and instructions were in English both times, so a fully Dari task could differ. These are tokens, not prices.

### 10.2 Reading Dari, measured
Belebele has no Dari version, but its passages are FLORES-200 sentences, which have professional Dari translations. We rebuilt all 488 passages in Dari. As a check, the same method reproduced the official Iranian Persian passage for all 900 questions. Questions and options stay in English, so only the passage language changes. Scripts: `scripts/reading_check.py`, `scripts/reading_stats.py`. Answers: `experiments/reading/`.

**Qwen 3.6 35B, 900 questions, one at a time**

| Passage | Correct |
|---|---|
| English | 95.0% |
| Iranian Persian | 91.8% |
| Afghan Dari | 91.2% |
| No passage | 62.7% |

| Comparison | Difference in points (95% interval) | Exact McNemar p |
|---|---|---|
| English minus Dari | 3.8 (2.1 to 5.5) | 0.00002 |
| English minus Iranian Persian | 3.2 (1.7 to 4.8) | 0.00006 |
| Iranian Persian minus Dari | 0.6 (−1.0 to 2.2) | 0.58 |

- **The gap is between English and Persian, not specific to Dari**, as far as this test can tell.
- **Translating first did not clearly help.** On a random 450 questions, having the model translate the Dari passage into English moved it from 402 to 406 correct (21 fixed, 17 broken, p = 0.63).
- **Most of the gap is the model, not the translation.** Qwen got 49 questions right in English and wrong in Dari. A separate model, Claude Opus 5.6, answered 47 of the 49 correctly from the Dari passage alone.
- **But the Dari translation has errors.** In at least five of the 49 the fact needed is missing or wrong: "trespassing rather than vandalism" became being investigated for vandalism, a funding crunch was dropped, and "smoothies" became something soothing. A model found these and no Dari speaker has confirmed them. Leaving those five out, the gap would be 3.2 points.

**A smaller, older model: Phi-3 Mini, the same 900 questions and prompt**

| Passage | Phi-3 Mini | Qwen 3.6 35B |
|---|---|---|
| English | 86.9% | 95.0% |
| Afghan Dari | 52.1% | 91.2% |
| Iranian Persian | 51.1% | 91.8% |
| No passage | 49.2% | 62.7% |

Phi-3's gap between English and Dari was 34.8 points (31.6 to 38.1), 31.0 points wider than Qwen's (27.3 to 34.7). With a Dari passage it did little better than with no passage at all (469 against 443 correct, p = 0.10). So the size of the reading gap depends on the model. These two differ in size, age and training, so this does not show which of those matters.

**Two stronger models under matched conditions: 450 questions in batches of 30, near-identical instructions**

| Model | English | Afghan Dari | Gap in points (95% interval) | p |
|---|---|---|---|---|
| Claude Opus 5.6 | 97.1% | 96.0% | 1.1 (0.0 to 2.3) | 0.12 |
| Qwen 3.6 35B | 94.9% | 93.1% | 1.8 (−0.2 to 3.8) | 0.13 |

- **We cannot tell these two gaps apart**: the difference is 0.7 points (−1.7 to 3.1).
- **The set-up matters.** On the same 450 questions asked one at a time, Qwen's gap was 4.0 points (1.4 to 6.6).
- Claude also answered 150 of these with Iranian Persian passages: 145 correct, the same as with Dari.
- Claude ran as an agent that read the questions from files; Qwen was called directly.

**Dari among 16 languages.** Qwen, a random 450 of the same questions, one at a time.

| Passage | Correct (%) | Dari minus this language, points (95% interval) |
|---|---|---|
| English | 93.6 | −4.0 (−6.6 to −1.4) |
| French | 92.7 | −3.1 (−5.6 to −0.7) |
| Arabic | 92.0 | −2.4 (−4.9 to −0.2) |
| Urdu | 91.1 | −1.6 (−4.3 to 1.1) |
| Tajik | 91.1 | −1.6 (−4.3 to 1.1) |
| Iranian Persian | 90.9 | −1.3 (−3.7 to 1.1) |
| Uzbek | 90.9 | −1.3 (−4.2 to 1.4) |
| Turkish | 90.7 | −1.1 (−3.6 to 1.5) |
| Hindi | 90.0 | −0.4 (−3.3 to 2.2) |
| Turkmen | 90.0 | −0.4 (−3.1 to 2.1) |
| Swahili | 89.8 | −0.2 (−3.0 to 2.4) |
| **Afghan Dari** | **89.6** |  |
| Amharic | 88.9 | 0.7 (−2.0 to 3.3) |
| Sorani Kurdish | 88.2 | 1.3 (−1.6 to 4.3) |
| Southern Pashto | 85.8 | 3.8 (0.4 to 7.1) |
| Hausa | 85.6 | 4.0 (0.9 to 7.2) |

Most languages are too close to rank. Dari sat below English, French and Arabic, and above Pashto and Hausa. With 15 comparisons and no correction, the smaller differences could be chance. Tajik, written in Cyrillic, scored no worse than Dari.

**Limits.** Belebele is public, so models may have seen the English version. The high no-passage score means many questions can be guessed or remembered, which hides part of any reading problem. This was exploratory: it was not planned in the [analysis plan](statistical_analysis_plan.md), and p values are not corrected for the number of comparisons.

### 10.3 Writing Dari, measured
`qwen3.6:35b-a3b` translated 100 FLORES-200 sentences each way. Scores are chrF, a measure of overlapping letter sequences from 0 to 100. Script: `scripts/translation_check.py`.

| Asked for | Against the Dari translation | Against the Iranian Persian translation |
|---|---|---|
| Afghan Dari | 49.8 | 52.9 |
| Iranian Persian | 48.6 | 53.7 |

- **Text requested in Dari was closer to the Iranian Persian translation**, by 3.1 (95% interval 0.5 to 5.7). Asking for Dari moved the output towards Dari by only 2.0 (0.8 to 3.3).
- This matches what AL-QASIDA found for Arabic dialects.
- Translating out of Dari scored 64.0, and out of Iranian Persian 63.3. Scores into and out of a language are not directly comparable.
- chrF is indirect evidence. The Iranian reference may simply use more common wording. The next test is more direct.

**Which word does the model choose?** We took the 239 cases, across 214 FLORES-200 sentences and 45 words, where the professional Dari translation uses a word from DariKit's lexicon and the professional Iranian Persian translation uses its listed equivalent. Each model translated the same English sentences. Script: `scripts/word_choice.py`. Counts: `experiments/writing/`.

| Model and request | Dari word | Iranian word | Both or neither |
|---|---|---|---|
| Qwen, asked for Afghan Dari | 4 (2%) | 221 (92%) | 14 (6%) |
| Qwen, also told to use Afghanistan's vocabulary, not Iran's | 5 (2%) | 218 (91%) | 16 (7%) |
| Qwen, asked for Iranian Persian | 2 (1%) | 218 (91%) | 19 (8%) |
| Claude, asked for Afghan Dari | 227 (95%) | 1 (0%) | 11 (5%) |

**A check that does not use our lexicon.** We learned 59 Dari and 29 Iranian marker words from the professional translations of *other* FLORES-200 sentences, after merging spelling and spacing variants and removing every lexicon word. Script: `scripts/marker_words.py`.

| Text, same 214 sentences | Dari markers | Iranian markers | Dari share |
|---|---|---|---|
| Professional Dari | 91 | 10 | 90% |
| Professional Iranian Persian | 9 | 44 | 17% |
| Claude, asked for Afghan Dari | 46 | 1 | 98% |
| Qwen, asked for Afghan Dari | 5 | 23 | 18% |
| Qwen, with the clearer instruction | 7 | 22 | 24% |

- **Asked for Dari, Qwen wrote Iranian Persian vocabulary; Claude wrote Dari vocabulary.** Both tests agree. Yet the two were close at *reading* Dari, so a reading score alone would have missed this.
- **Telling Qwen to avoid Iranian vocabulary barely helped.** We tried one instruction and no word list.
- **This measures vocabulary, not quality.** It does not show whether the Dari is accurate, natural or easy to understand. Many readers know both words, and some pairs, such as the words for computer and hotel, differ only in spelling. Claude's share is above the professionals', which could mean it overuses markers.
- **The conditions were not identical.** Qwen translated one sentence at a time; Claude translated all 214 in one session. The sentences were also chosen because the professional translations differ, so these rates do not describe ordinary text.
- No Dari speaker has checked the outputs or the lexicon.

## 11. Position

**Established findings we rely on:** script and tokenization disparities exist in other languages; Dari and Iranian Persian are lexically distinguishable in news text; LLM judges were unreliable in one Dari study.

**Hypotheses we will test:** listed in [research_questions.md](research_questions.md). None is assumed true.

**Proposed contributions, not yet delivered:**
1. An open set of practical, mostly document-grounded tasks, each paired across four language conditions.
2. Estimates of success, tokens and cost per successful task on those pairs.
3. The gain and incremental cost of explicit instruction and lexicon-assisted prompting.
4. DariKit: offset-preserving processing with provenance on every lexical entry.

**Not claimed:** priority over other work, a Dari dialect or culture benchmark, a new cost metric, or any linguistic validation.

**Recommended contacts** (for the project author to make): AAII, about complementary scope and shared review; Murtaza Nikzad, about review and the licence of Sawda. No contact has been made and neither is a collaborator.

## 12. Not verified

- Full text of Blasi et al., Ahia et al., Petrov et al., Cost-of-Pass, Shekar, Parsivar, DadmaTools, HELM, SEA-HELM, Global-MMLU, NLLB, the Hazm documentation and the HAI paper.
- Dataset licences for LetHerLearn, PersianEmo, APARSIN and MuBench.
- Availability and licence of the Malmasi–Dras corpus.
- Mozilla Common Voice and UNDP pages: both sites blocked our requests, so they are not cited.
- Ariana Nexus's claims, which come from its own marketing page.
- *Towards Inclusive NLP* (OpenReview `WeHfpYOJMi`), which appears to cover Farsi and Dari. The site blocked our request, so we have not read it and do not rely on it.
