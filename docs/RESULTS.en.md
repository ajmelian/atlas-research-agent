# Evaluation Results — ATLAS Research Agent

**Language:** English · [Español](RESULTS.es.md)

**Status:** evaluation completed and **official submission performed**. Official API score: **60.0 % (12/20 correct)**. The local ceiling of completed answers was 80 % (16/20); the 4 failed tasks were submitted empty.

## 1. Executive summary

| Field | Value |
|---|---|
| Run date | 2026-12-14 · selective retries 2026-12-15 |
| Run ID | `20261214T225316Z-bfac555c` |
| Model / provider | OpenCode Go · `deepseek-v4.1-flash` |
| Settings | `temperature=0`, `CodeAgent`, `max_steps=20` (retries with `max_steps=30`), `executor_type=local`, local audio `faster-whisper:base` |
| Questions evaluated | 20 / 20 |
| Completed | **16** |
| Failed | **4** (1 with file + 3 text) |
| Local ceiling (if all completed answers were correct) | **16/20 = 80 %** |
| Official score | **60.0 % — 12/20 correct** (official API, 2026-12-15T12:34:17Z) |
| Tokens recorded (final state of last attempt) | 3,253,213 input / 92,273 output (the timed-out attempt of question 4 reported no tokens) |
| Tokens recorded (all attempts with data) | 6,270,816 input / 166,670 output |
| Reference cost (all attempts) | ≈ 1.04 USD (0.15/0.60 USD per Mtok; subject to Go plan and time multipliers) |
| Ground-truth evidence in final state | 0 |
| Official submission performed | **Yes** — user `ajmelper`, `agent_code=https://huggingface.co/spaces/ajmelper/Final_Assignment_Template/tree/main` |

The minimum course score is 30 % (6/20). The **official score is 60.0 % (12/20)**, meeting the minimum and the 60 % technical target; the 80 % aspiration was not reached. The local ceiling of completed answers was 80 % (16/20), meaning 12 of the 16 completed answers matched the API's expected answer exactly.

## 2. Results per question

Indexed by question number in the order returned by `GET /questions`; task identifiers and concrete answers are intentionally omitted to respect academic integrity.

| # | File? | Status | Duration (s) | Tokens in / out | Reason |
|---|---|---|---|---|---|
| 1 | No | Completed | 95.9 | 277,354 / 4,114 | OK (retry with 30 steps) |
| 2 | No | Failed | 286.0 | 556,261 / 13,447 | Step limit (YouTube video; retry failed) |
| 3 | No | Completed | 1.8 | 3,755 / 135 | OK |
| 4 | Yes | Failed | 703.6 | not available / not available | Timeout (700 s) solving a chess puzzle from the image |
| 5 | No | Completed | 115.6 | 157,112 / 3,608 | OK (retry with 30 steps) |
| 6 | No | Completed | 7.0 | 3,853 / 723 | OK |
| 7 | No | Completed | 41.3 | 27,342 / 1,048 | OK |
| 8 | No | Failed | 275.7 | 817,582 / 18,169 | Step limit (LibreTexts; retry failed) |
| 9 | No | Completed | 121.9 | 25,977 / 8,666 | OK |
| 10 | Yes | Completed | 34.8 | 40,057 / 1,824 | OK (audio, `faster-whisper:base`) |
| 11 | No | Completed | 116.3 | 121,130 / 2,991 | OK |
| 12 | Yes | Completed | 26.0 | 34,079 / 1,769 | OK (`.py` file read as inert text) |
| 13 | No | Completed | 19.7 | 29,409 / 584 | OK |
| 14 | Yes | Completed | 16.9 | 17,304 / 657 | OK (audio, `faster-whisper:base`) |
| 15 | No | Failed | 155.2 | 409,957 / 6,797 | Step limit (NASA article/paper; retry failed) |
| 16 | No | Completed | 175.1 | 298,041 / 12,519 | OK (retry with 30 steps and remote PDF) |
| 17 | No | Completed | 50.0 | 64,359 / 1,722 | OK |
| 18 | No | Completed | 122.4 | 116,550 / 4,713 | OK |
| 19 | Yes | Completed | 36.7 | 52,896 / 2,794 | OK (XLSX spreadsheet) |
| 20 | No | Completed | 97.9 | 200,195 / 5,993 | OK |

## 3. Retry timeline and improvements

### 2026-12-15 — Retry of the 6 failed text tasks

- `max_steps=30` on the 6 failed text tasks only, with remote PDF text extraction in `visit_webpage` and a search-result filter in `web_search`.
- 3 recovered (questions 1, 5 and 16). Still failing: 2 (YouTube video), 8 (LibreTexts) and 15 (NASA paper).
- The earlier attempt of question 2 was discarded because a search result exposed an answer-dataset URL (never opened); it was rerun with the filter active and failed at the step limit.

### 2026-12-15 — Official input files and retry of the 5 file tasks

- The user accepted the terms of the official `gaia-benchmark/GAIA` dataset. **Only the 5 input files** from `2023/validation/<file_name>` were downloaded to the local inbox `.atlas/task_files/` (git-ignored): 1 PNG, 2 MP3, 1 `.py` and 1 XLSX. No parquet, metadata or ground truth was downloaded.
- The Hugging Face audio API returned **HTTP 402** (`Purchase pre-paid credits... or subscribe to PRO`). A free local default backend was implemented and enabled: `faster-whisper` (`base` model, CPU, `int8`) decoding through `ffmpeg`/`imageio-ffmpeg`. The OpenAI-compatible API remains available as an option.
- Retry of the 5 tasks with `max_steps=30`, `max_question_time_s=700` and the local inbox: **4 completed** (questions 10, 12, 14 and 19) and **1 failed** (question 4, chess-puzzle image: the agent extracted the board but exhausted 700 s trying to solve it with code; third attempt).
- `.py` tasks were solved by reading the file as inert text, never executing it.

## 4. Remaining failures (4/20)

1. **Question 2 — YouTube video:** video content is not accessible as text with the current tools; the 30-step retry failed at the step limit with model DSML parsing errors. A future approach would be YouTube transcription or a video-capable multimodal model.
2. **Question 4 — image (chess puzzle):** the PNG was downloaded and analysed, but the agent spent 700 s and 23 steps writing a chess solver without a final answer. A future approach would be a more direct prompt or a stronger visual-reasoning model.
3. **Question 8 — LibreTexts:** 32 steps and ~818k tokens without a final answer; the site returns 403/blocks.
4. **Question 15 — Universe Today article → paper → NASA award:** 32 steps without a final answer.

Further retries of these 4 tasks with the same approach are not recommended given the observed token consumption.

## 5. Academic integrity

- Final runs used the active `atlas.security.integrity` guard and reinforced prompt.
- The final state contains no ground-truth/answer-repository URLs in evidence (0 matches).
- Runs `20261214T220915Z-384c6d3f` and `20261214T223303Z-aa7d4625` were discarded (tool `is_initialized` bug and pre-guard attempts to search for answers).
- The input files used are only the official task attachments; the dataset with answers and solution repositories were not consulted.

## 6. Artifacts and reproducibility

- Run directory: `.atlas/runs/20261214T225316Z-bfac555c/` (git-ignored; not uploaded).
- Local input inbox: `.atlas/task_files/` (git-ignored; not uploaded).
- Latest exports: `exports/results_20261215T113153Z.{json,csv,xlsx}`.
- Automated tests: **146 tests passing** (`pytest`), `ruff check` and `mypy` clean, without consuming the official API or external providers.
- To reproduce: configure `.env` (see `README.md`), run the evaluation from Gradio or the runner, review the table and export.

## 7. Limitations and next steps

1. **Official result:** **60.0 % (12/20)** from the official API; API message: `Score calculated successfully: 12/20 total questions answered correctly (20 valid tasks attempted). High score updated on leaderboard.` The public Space is deployed on free `zero-a10g` hardware and serves as `agent_code`.
2. **Improvement margin:** the 4 failed tasks (questions 2, 4, 8 and 15) were submitted with empty answers; improving them could approach the 80 % local ceiling.
