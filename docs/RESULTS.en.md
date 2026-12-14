# Evaluation Results — ATLAS Research Agent

**Language:** English · [Español](RESULTS.es.md)

**Status:** real local run completed; **no official submission and no official score**. This document must not be interpreted as a course score.

## 1. Executive summary

| Field | Value |
|---|---|
| Run date | 2026-12-14 |
| Run ID | `20261214T225316Z-bfac555c` |
| Model / provider | OpenCode Go · `deepseek-v4.1-flash` |
| Settings | `temperature=0`, `max_steps=20`, recovery enabled, `executor_type=local` |
| Questions evaluated | 20 / 20 |
| Completed | 9 |
| Failed | 11 |
| Local ceiling (if all completed answers were correct) | 9/20 = 45 % |
| Official score | **Not submitted / unknown** |
| Input tokens | 3,344,792 |
| Output tokens | 96,475 |
| Reference cost | ≈ 0.56 USD (0.15/0.60 USD per Mtok; subject to Go plan and time multipliers) |
| Approximate duration | ≈ 35 minutes |
| Ground-truth evidence found | 0 |
| Official submission performed | No |

The minimum course score is 30 % (6/20). If at least 6 of the 9 completed answers were correct, the threshold would be met, but **only the official API can determine that** and submission is still pending.

## 2. Results per question

Indexed by question number in the order returned by `GET /questions`; task identifiers and concrete answers are intentionally omitted to respect academic integrity.

| # | File? | Status | Duration (s) | Tokens in / out | Reason |
|---|---|---|---|---|---|
| 1 | No | Failed | 97.7 | 232,967 / 6,355 | Step limit (`max_steps`) |
| 2 | No | Failed | 130.9 | 280,729 / 7,240 | Step limit (`max_steps`) |
| 3 | No | Completed | 1.8 | 3,755 / 135 | OK |
| 4 | Yes | Failed | 194.8 | 187,605 / 7,217 | Step limit (file unavailable: 404) |
| 5 | No | Failed | 121.5 | 196,775 / 5,659 | Step limit (`max_steps`) |
| 6 | No | Completed | 7.0 | 3,853 / 723 | OK |
| 7 | No | Completed | 41.3 | 27,342 / 1,048 | OK |
| 8 | No | Failed | 135.0 | 402,817 / 5,826 | Step limit (`max_steps`) |
| 9 | No | Completed | 121.9 | 25,977 / 8,666 | OK |
| 10 | Yes | Failed | 178.9 | 194,196 / 7,995 | Step limit (file unavailable: 404) |
| 11 | No | Completed | 116.3 | 121,130 / 2,991 | OK |
| 12 | Yes | Failed | 184.4 | 180,340 / 5,982 | Step limit (file unavailable: 404) |
| 13 | No | Completed | 19.7 | 29,409 / 584 | OK |
| 14 | Yes | Failed | 97.6 | 156,447 / 4,124 | Step limit (file unavailable: 404) |
| 15 | No | Failed | 106.3 | 365,918 / 3,507 | Step limit (`max_steps`) |
| 16 | No | Failed | 175.2 | 376,848 / 8,448 | Step limit (`max_steps`) |
| 17 | No | Completed | 50.0 | 64,359 / 1,722 | OK |
| 18 | No | Completed | 122.4 | 116,550 / 4,713 | OK |
| 19 | Yes | Failed | 107.5 | 177,580 / 7,547 | Step limit (file unavailable: 404) |
| 20 | No | Completed | 97.9 | 200,195 / 5,993 | OK |

## 3. Failure analysis

### File tasks (5/5 failed)

At execution time, `GET /files/{task_id}` returned HTTP 404 (`No file path associated with task_id ...`) for all 5 tasks declaring `file_name` (extensions `.mp3` ×2, `.png`, `.py`, `.xlsx`). The agent tried to solve them without the file and exhausted its step budget. The public scoring Space code suggests `task_file_paths` is only populated when the dataset's `file_path` exists as a file inside the container; no ground truth was accessed to confirm this.

Available mitigations: endpoint fix by the maintainers, deferred retry, or the optional local inbox `ATLAS_LOCAL_TASK_FILES_DIR` with legitimately obtained task input files (never answers).

### Text tasks that exhausted steps (6/20)

Questions 1, 2, 5, 8, 15 and 16 consumed all 20 steps without emitting a final answer. Observed causes in traces: some sources require multiple searches and page visits, some pages block or limit text extraction, and the model occasionally interleaves tool-call syntax that `CodeAgent` cannot parse (`Error in code parsing`), consuming a step. Raising `max_steps` or switching to `ToolCallingAgent` / prompt tuning could recover some tasks, but no further optimisation run has been performed.

## 4. Academic integrity

- The final run used the active `atlas.security.integrity` guard and reinforced prompt.
- Evidence for all 20 tasks was reviewed: **0 URLs** of answer repositories, `expected_answer`, `ground_truth`, `questions_data`, `owl-sft`, `gaia-benchmark/GAIA` or similar were found.
- Runs `20261214T220915Z-384c6d3f` and `20261214T223303Z-aa7d4625` were discarded: the first due to a tool initialisation bug (`is_initialized`) and the second because the agent attempted to search for the `task_id` and potential answer sources before the integrity guard was implemented. They are not used for scoring and are not submitted.
- The GAIA dataset with answers and solution repositories were not consulted.

## 5. Artifacts and reproducibility

- Run directory: `.atlas/runs/20261214T225316Z-bfac555c/` (git-ignored; not uploaded to the repository).
- Generated exports: `exports/results_20261214T232828Z.{json,csv,xlsx}`.
- Local execution uses `atlas.config.load_settings`, `atlas.evaluation.EvaluationRunner` and `atlas.gaia.GaiaClient`, loading `.env` with `ATLAS_API_KEY` and optionally `HF_TOKEN`.
- Automated tests: **144 tests passing** (`pytest`), `ruff check` and `mypy` clean, without consuming the official API or external providers.
- To reproduce: configure `.env` (see `README.md`), run the evaluation from the Gradio interface or the runner, review the table and export.

## 6. Limitations and next steps

1. **Official submission blocked:** without a public Hugging Face Space (`SPACE_ID`) submission stays disabled. Hugging Face returned HTTP 402 when creating a Gradio `cpu-basic` Space without a PRO subscription. The public source code is hosted on GitHub in the meantime.
2. **File endpoint 404:** limits the current ceiling to 75 % (15 tasks without files); in this run all 5 file tasks failed.
3. **Step limit on 6 text tasks:** possible future improvement.
4. **Official score:** none yet; no score other than the one returned by the API after a real submission should be published or inferred.
