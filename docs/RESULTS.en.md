# Evaluation Results — ATLAS Research Agent

**Language:** English · [Español](RESULTS.es.md)

**Status:** real local run with selective retry completed; **no official submission and no official score**. This document must not be interpreted as a course score.

## 1. Executive summary

| Field | Value |
|---|---|
| Run date | 2026-12-14 (selective retry 2026-12-15) |
| Run ID | `20261214T225316Z-bfac555c` |
| Model / provider | OpenCode Go · `deepseek-v4.1-flash` |
| Settings | `temperature=0`, `max_steps=20` (retry with `max_steps=30`), recovery enabled, `executor_type=local` |
| Questions evaluated | 20 / 20 |
| Completed | 12 |
| Failed | 8 (5 with files + 3 text) |
| Local ceiling (if all completed answers were correct) | 12/20 = 60 % |
| Official score | **Not submitted / unknown** |
| Tokens (final run state) | 4,005,045 input / 118,094 output |
| Tokens (including all attempts and retries) | 6,126,480 input / 159,626 output |
| Reference cost (including retries) | ≈ 1.01 USD (0.15/0.60 USD per Mtok; subject to Go plan and time multipliers) |
| Ground-truth evidence in final state | 0 |
| Official submission performed | No |

The minimum course score is 30 % (6/20). The local completion ceiling is 60 % (12/20), but **only the official API can determine the actual score** and submission is still pending.

## 2. Results per question

Indexed by question number in the order returned by `GET /questions`; task identifiers and concrete answers are intentionally omitted to respect academic integrity.

| # | File? | Status | Duration (s) | Tokens in / out | Reason |
|---|---|---|---|---|---|
| 1 | No | Completed | 95.9 | 277,354 / 4,114 | OK (retry with 30 steps) |
| 2 | No | Failed | 286.0 | 556,261 / 13,447 | Step limit (YouTube video; retry failed) |
| 3 | No | Completed | 1.8 | 3,755 / 135 | OK |
| 4 | Yes | Failed | 194.8 | 187,605 / 7,217 | Step limit (file unavailable: 404) |
| 5 | No | Completed | 115.6 | 157,112 / 3,608 | OK (retry with 30 steps) |
| 6 | No | Completed | 7.0 | 3,853 / 723 | OK |
| 7 | No | Completed | 41.3 | 27,342 / 1,048 | OK |
| 8 | No | Failed | 275.7 | 817,582 / 18,169 | Step limit (LibreTexts; retry failed) |
| 9 | No | Completed | 121.9 | 25,977 / 8,666 | OK |
| 10 | Yes | Failed | 178.9 | 194,196 / 7,995 | Step limit (file unavailable: 404) |
| 11 | No | Completed | 116.3 | 121,130 / 2,991 | OK |
| 12 | Yes | Failed | 184.4 | 180,340 / 5,982 | Step limit (file unavailable: 404) |
| 13 | No | Completed | 19.7 | 29,409 / 584 | OK |
| 14 | Yes | Failed | 97.6 | 156,447 / 4,124 | Step limit (file unavailable: 404) |
| 15 | No | Failed | 155.2 | 409,957 / 6,797 | Step limit (NASA article/paper; retry failed) |
| 16 | No | Completed | 175.1 | 298,041 / 12,519 | OK (retry with 30 steps and remote PDF reading) |
| 17 | No | Completed | 50.0 | 64,359 / 1,722 | OK |
| 18 | No | Completed | 122.4 | 116,550 / 4,713 | OK |
| 19 | Yes | Failed | 107.5 | 177,580 / 7,547 | Step limit (file unavailable: 404) |
| 20 | No | Completed | 97.9 | 200,195 / 5,993 | OK |

## 3. Selective retry and improvements (2026-12-15)

Only the 6 previously failed text tasks were retried with `max_steps=30` and new support for extracting text from remote PDFs in `visit_webpage`:

- **Recovered (3):** questions 1, 5 and 16 became `completed`.
- **Still failing (3):**
  - Question 2 (YouTube video): retry with `max_steps=30` failed again at the step limit with model DSML tool-call parsing errors; the earlier attempt was discarded because search results exposed an answer-dataset URL (now filtered by the integrity policy and never opened).
  - Question 8 (LibreTexts): 32 steps and ~818k input tokens without a final answer; the site returns 403/blocks.
  - Question 15 (Universe Today article → paper → NASA award): 32 steps without a final answer.
- **Search-result integrity filter:** `web_search` now drops hits whose URL points to answer repositories/datasets or whose title/URL/snippet contains the task ID, in addition to blocking forbidden queries and visits.

Further retries of these 3 tasks are not recommended without a different approach (for example, YouTube transcription or a stronger model), given the observed token consumption.

## 4. File tasks (5/5 failed) and recovery option

`GET /files/{task_id}` still returns HTTP 404 for all 5 tasks with files (`.mp3` ×2, `.png`, `.py`, `.xlsx`). We attempted to obtain the input files from the official `gaia-benchmark/GAIA` dataset (`2023/validation/<file_name>`), but Hugging Face returned **403**: the dataset is `gated` and the account must accept its access conditions at https://huggingface.co/datasets/gaia-benchmark/GAIA. No parquet, metadata or ground truth was accessed.

Existing preparation: once the user accepts dataset access and downloads the 5 input files (only the input files, never answers) into `ATLAS_LOCAL_TASK_FILES_DIR` named `<task_id>__<file_name>`, `download_task_file` uses them as a fallback and the 5 tasks can be forced to rerun. With them, the potential ceiling would be 17/20 = 85 % if everything else were correct.

## 5. Academic integrity

- Final runs used the active `atlas.security.integrity` guard and reinforced prompt.
- The final state contains no ground-truth/answer-repository URLs in evidence (0 matches). The previous attempt of question 2 showed such a URL only in a search result, never opened; it was discarded and rerun with the result filter active.
- Runs `20261214T220915Z-384c6d3f` and `20261214T223303Z-aa7d4625` were discarded (tool `is_initialized` bug and pre-guard attempts to search for answers).
- The GAIA dataset with answers and solution repositories were not consulted.

## 6. Artifacts and reproducibility

- Run directory: `.atlas/runs/20261214T225316Z-bfac555c/` (git-ignored; not uploaded).
- Latest exports: `exports/results_20261215T002948Z.{json,csv,xlsx}`.
- Automated tests: **145 tests passing** (`pytest`), `ruff check` and `mypy` clean, without consuming the official API or external providers.
- To reproduce: configure `.env` (see `README.md`), run the evaluation from Gradio or the runner, review the table and export.

## 7. Limitations and next steps

1. **Official submission blocked:** without a public Hugging Face Space (`SPACE_ID`) submission stays disabled. Hugging Face returned HTTP 402 when creating a Gradio `cpu-basic` Space without a PRO subscription. Public source code is on GitHub.
2. **File 404 + gated dataset:** accepting the `gaia-benchmark/GAIA` terms and placing the 5 input files in the local inbox would allow rerunning those tasks.
3. **Questions 2, 8 and 15:** failed after retry; not worth retrying without a different approach.
4. **Official score:** none yet; no score other than the one returned by the API after a real submission should be published or inferred.
