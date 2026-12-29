# What would count as discovery?

## Reproducible smoke test

Run `python -m paperdetour demo`. The fixture consists of 15 selected titles, empty abstract fields, author-written or AI-assisted summaries and curated English structural terms. Compare IDs in `.detour/demo/report.json`.

| Local check | v0.1 fixture result |
| --- | ---: |
| Direct query terms matched on title / abstract | 8 |
| All three routes matched using title / abstract alone | 11 |
| All three routes with supplied structure | 15 |
| Cards shown | 10 |

These counts measure nonzero matches, **not recall**. The example was constructed with these cases in mind. It includes weak matches. The fixture has no independent relevance judgments. The direct route is disadvantaged by absent abstracts. Do not use these numbers as evidence of improvement. RAFT, for example, can already be retrieved by expanding vocabulary without structural indexing. The ecology case illustrates when an added descriptor changes a match.

The direct baseline is per-query BM25 with deterministic fusion over query results. `bm25_at_budget` is the direct order with explicit reads removed. For the other two comparison lists, shortlisting reserves coverage for distinct questions before filling unused space by score. `no_preferences_at_limit` and `selected` share the same shortlist. Run with `--direct` for the same final selector using only the direct route. Do not mix different online pools for a ranking-only comparison.

## Stronger test to run next

Freeze a dated observation **before a known solution**. Remove answer words, later citations and previous AI suggestions. Reserve several unseen projects. Save an independent list of previously known approaches and the original planned experiment. Freeze the source snapshot, model, query count, cost, cutoff and reading budget across arms.

| Question formation | Preference available during formation | Preference withheld until final ranking |
| --- | --- | --- |
| Plain query rewriting | A | B |
| Competing problem formulations | C | D |

Use independent, fresh contexts for the four plans. The product defaults to late preference and does not silently synthesize an early persona. For the research control, prepare A and C separately with permission. Include a same-budget direct GPT request, the local BM25 comparison and separately executed upstream systems when available. An adapter is not a baseline run.

Blind the reviewer to the arm. Pool and deduplicate all top results, sample below the cutoff and do not count unjudged papers as negatives. Record alternative valid links, incorrect analogies, source coverage and independent evidence for transfer. Report known-positive coverage at 40, useful unfamiliar mechanisms at 10, loss of essential direct work, reading time and cost. Differentiate a plausible link today from a successful application later. Check whether the reader recalls or reuses the idea when facing a new problem.

For time-to-discovery tests, separate the earliest public method date, the documented transfer date and the date the system actually retrieved the paper. Replaying a modern model on older titles risks hindsight leakage. A useful retrospective example does not prove a historical lead. Do not generalize one person's feedback to junior researchers as a group.
