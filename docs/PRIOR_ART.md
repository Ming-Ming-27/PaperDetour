# Prior work and implementation boundaries

PaperDetour asks whether a reader can encounter an unfamiliar, useful method before knowing its name. The design combines ideas from the four projects below. **No code, prompt files or benchmark datasets from these projects are bundled here.** The [local importers](../paperdetour/adapters.py) read selected fields from files you provide. They do not start upstream programs, contact their services or grant rights to redistribute imported material.

## What runs here

The [retriever](../paperdetour/core.py) reads an explicit question bank. Direct queries use BM25 over titles and abstracts. Problem and mechanism queries also search supplied problem descriptions, mechanisms and fingerprints. A weighted combination of rank and relative score preserves a trace of each match. The local retriever cannot infer missing mechanisms on its own.

The shortlist favors coverage of distinct questions and can exclude explicitly read papers. Free-text preferences and feedback on interest, expected value and actual learning affect final selection. Repeated matches to one question receive diminishing priority. A question written around a favorite method can still bias the first search. The separation of inputs makes that choice easier to inspect.

## Idea-Catalyst

Kargupta et al., [Sparking Scientific Creativity via LLM-Driven Interdisciplinary Inspiration](https://arxiv.org/html/2603.12226v1), sections 3.2–3.4. [Author repository](https://github.com/pkargupta/idea_catalyst).

Idea-Catalyst decomposes a goal, checks progress in the target field and searches other fields for unresolved challenges. PaperDetour keeps both concrete and abstract query terms. An adjacent-field query can stay active even after a usable solution exists. The reader can inspect the source paper before revealing a proposed connection.

`catalyst(path)` reads one JSON result from the upstream [save_results routine](https://github.com/pkargupta/idea_catalyst/blob/main/inspiration_pred.py). It takes cited titles from target and cross-domain evidence. The resulting title IDs and Semantic Scholar search links are provisional. Snippets are not abstracts. The importer omits snippets, project questions, rankings, assessments and ground truth. We found no software license in the repository and independently implemented the reader.

## Same Problem, Different Field

Kulikowski, [Same Problem, Different Field](https://arxiv.org/html/2609.07595v2). [Reproduction package](https://github.com/ErykKul/same-problem-different-field).

The paper compares computational structure across fields. On the author's curated **109-paper** benchmark, 210 of 5,812 cross-field pairs shared the labeled computational core. The author reports average precision of **0.222** for abstract TF-IDF, **0.513** for mechanism-only TF-IDF and **0.557** for full fingerprint TF-IDF. These are upstream pair-ranking results. They do not estimate how many of ten PaperDetour recommendations a reader will find useful.

`fingerprints(path)` accepts the checkout root, its `data/` directory or `manifest.jsonl`. It joins bibliographic metadata to the `MECHANISM` line in `skeletons_faceted_haiku/<id>.md`. It excludes field, family and role labels. The project licenses [code under Apache-2.0](https://github.com/ErykKul/same-problem-different-field/blob/main/LICENSE) and [derived artifacts under CC BY 4.0](https://github.com/ErykKul/same-problem-different-field/blob/main/LICENSE-DATA). Third-party texts keep their own terms. Preserve attribution if sharing derived data.

## PaperFlow

Wang et al., [PaperFlow](https://arxiv.org/abs/2606.07454). [Author repository](https://github.com/OpenRaiser/PaperFlow), [MIT license](https://github.com/OpenRaiser/PaperFlow/blob/main/LICENSE).

PaperFlow maintains a scholarly profile and adapts recommendations across daily streams. PaperDetour borrows the feedback loop and separates expected learning from reported learning. Its local scoring rules do not reproduce PaperFlow's profile inference or drift model.

`paperflow(path)` opens a PaperFlow SQLite file such as `data/paperflow.db` in read-only mode. It selects title, DOI, arXiv ID, publication date, abstract and venue from the [papers table](https://github.com/OpenRaiser/PaperFlow/blob/main/skills/storage-helper/scripts/db_ops.py). It skips entries without a recognizable DOI or arXiv ID and never queries profiles or behavior logs. An identifier alone does not verify the content or its publication status.

## Omakase

Siangliulue et al., [Omakase](https://arxiv.org/html/2604.08898v1), section 4 and appendix C.

Omakase infers changing project needs from documents, prioritizes questions and suppresses suggestions that repeat plans or earlier suggestions. PaperDetour uses explicit questions, read flags and a repetition penalty. It does not monitor documents or infer abandoned plans. We could not verify an official code release or software license. This is a conceptual reference only.

## What remains to test

Compare direct search and expanded search on a time-frozen corpus, holding the candidate and reading budgets constant. Separately vary when preferences become visible. Record useful missed mechanisms, invalid analogies, duplicates and evidence the reader later used. A successful import checks format compatibility. It cannot establish that delaying preferences improves independent thinking, that an analogy transfers, or that this project outperforms the systems above.
