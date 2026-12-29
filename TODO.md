# To do

## Needs a person
- [ ] Find at least two Dari reviewers; send them forms made with `dariaccess review-export`
- [ ] Decide whether ethics review is needed before recruiting ([RESEARCH_ETHICS.md](RESEARCH_ETHICS.md))
- [ ] Consider contacting AAII (AfghanEval) and the author of Sawda

## Pilot design
- [ ] Write harder tasks: a 35B local model scored 17 to 18 of 18 in every condition, which leaves no room to see a difference
- [ ] Collect natural Romanized Dari typed by several people, instead of one AI-chosen spelling
- [ ] The lexicon experiment changes nothing on tasks where no term matches (8 of 20 in `prs_Arab`). Choose vocabulary-bearing tasks, or report matched tasks separately
- [ ] Vocabulary notes can still hint at an answer; check this whenever a vocabulary question is added
- [ ] Pilot the rubrics with raters

## Software
- [ ] Import human ratings of model outputs, with blinding and randomized order
- [ ] Resume an interrupted run
- [ ] Anthropic, Gemini and Transformers adapters (Phase 4)
- [ ] Economic simulation (Phase 5)
- [ ] Test the review form with a screen reader; translate its interface into Dari with a reviewer
- [ ] Linux has only been configured in CI, not run
