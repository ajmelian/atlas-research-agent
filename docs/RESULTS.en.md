# Evaluation Results — ATLAS Research Agent

**Language:** English · [Español](RESULTS.es.md)

**Status:** evaluation completed and **official submission performed**. Official API score: **70.0 % (14/20 correct)**, with **18/20 tasks completed** (local ceiling 90 %). The 2 failed tasks (questions 4 and 15) were submitted empty.

## 1. Executive summary

| Field | Value |
|---|---|
| Run date | 2026-12-14 · selective retries 2026-12-15 |
| Run ID | `20261214T225316Z-bfac555c` |
| Models | OpenCode Go · `deepseek-v4.1-flash` (primary) and `qwen3.8-flash` (text retries, vision and video) |
| Settings | `temperature=0`, `CodeAgent`, `max_steps=20`–`35` depending on attempt, local audio `faster-whisper:base`, `ATLAS_CODE_TIMEOUT_S=180` |
| Questions evaluated | 20 / 20 |
| Completed | **18** |
| Failed | **2** (questions 4 and 15) |
| Local ceiling (if all completed answers were correct) | **18/20 = 90 %** |
| Official score | **70.0 % — 14/20 correct** (official API, 2026-12-15T15:05:59Z) |
| Official submission performed | **Yes** — user `ajmelper`, `agent_code=https://huggingface.co/spaces/ajmelper/Final_Assignment_Template/tree/main` |
| Tokens recorded (final state of last attempts) | 2,359,757 input / 75,167 output |
| Tokens recorded (all attempts with data) | 10,525,471 input / 252,462 output |
| Reference cost (all attempts) | ≈ 1.73 USD (0.15/0.60 USD per Mtok; subject to Go plan and time multipliers) |
| Ground-truth evidence in final state | 0 |

The minimum course score is 30 % (6/20). The **official score is 70.0 % (14/20)**, above the minimum and the 60 % technical target; the 80 % aspiration was not reached. Of the 18 completed answers, 14 matched the API's expected answer exactly.

## 2. Results per question

Indexed by question number in the order returned by `GET /questions`; task identifiers and concrete answers are intentionally omitted to respect academic integrity.

| # | File? | Status | Duration (s) | Tokens in / out | Notes |
|---|---|---|---|---|---|
| 1 | No | Completed | 95.9 | 277,354 / 4,114 | OK (retry with 30 steps) |
| 2 | No | Completed | 285.6 | 101,874 / 4,017 | OK (`analyze_video` tool, `qwen3.8-flash`) |
| 3 | No | Completed | 1.8 | 3,755 / 135 | OK |
| 4 | Yes | Failed | 626.0 | not available / not available | Chess image; timeout on final attempt |
| 5 | No | Completed | 115.6 | 157,112 / 3,608 | OK (retry with 30 steps) |
| 6 | No | Completed | 7.0 | 3,853 / 723 | OK |
| 7 | No | Completed | 41.3 | 27,342 / 1,048 | OK |
| 8 | No | Completed | 250.8 | 385,682 / 8,951 | OK (browser headers for LibreTexts) |
| 9 | No | Completed | 121.9 | 25,977 / 8,666 | OK |
| 10 | Yes | Completed | 34.8 | 40,057 / 1,824 | OK (audio, `faster-whisper:base`) |
| 11 | No | Completed | 116.3 | 121,130 / 2,991 | OK |
| 12 | Yes | Completed | 26.0 | 34,079 / 1,769 | OK (`.py` file read as inert text) |
| 13 | No | Completed | 19.7 | 29,409 / 584 | OK |
| 14 | Yes | Completed | 16.9 | 17,304 / 657 | OK (audio, `faster-whisper:base`) |
| 15 | No | Failed | 176.5 | 402,788 / 8,339 | NASA paper; exhausted steps on final attempt |
| 16 | No | Completed | 175.1 | 298,041 / 12,519 | OK (retry with 30 steps and remote PDF) |
| 17 | No | Completed | 50.0 | 64,359 / 1,722 | OK |
| 18 | No | Completed | 122.4 | 116,550 / 4,713 | OK |
| 19 | Yes | Completed | 36.7 | 52,896 / 2,794 | OK (XLSX spreadsheet) |
| 20 | No | Completed | 97.9 | 200,195 / 5,993 | OK |

## 3. Official submission history

| Date (UTC) | Local state | Official score | Correct |
|---|---|---|---|
| 2026-12-15T12:34:17Z | 16 completed / 4 empty | **60.0 %** | 12/20 |
| 2026-12-15T15:05:59Z | 18 completed / 2 empty | **70.0 %** | 14/20 |

The second submission kept the previous 16 answers and replaced questions 2 and 8 (previously empty) with new answers from the improved agent; both matched the expected answer (+2 correct). API message: `Score calculated successfully: 14/20 total questions answered correctly (20 valid tasks attempted). High score updated on leaderboard.`

## 4. Third-iteration improvements (2026-12-15)

- `visit_webpage`: realistic browser headers (`User-Agent`, `Accept`, `Accept-Language`) that unlock sites with basic blocking such as LibreTexts.
- Tools return clean JSON with `untrusted: true` and the prompt requires `json.loads(...)` plus checking `ok` before indexing.
- New `analyze_video` tool: downloads public YouTube videos with `yt-dlp`, samples up to 30 frames with ffmpeg into a contact sheet and analyses it with the configured vision model (`qwen3.8-flash`). It answered question 2 (highest simultaneous bird species count: 3).
- New `chess_analyze` tool: validates FEN with `python-chess` and uses local Stockfish (`ATLAS_STOCKFISH_PATH`) to return the best move; `chess` was added to the allowed imports.
- Configurable `ATLAS_CODE_TIMEOUT_S=180` to allow slow tools (video analysis) while keeping the per-question budget bounded.
- Alternative model `qwen3.8-flash` for text and vision retries (faster vision, fewer parse errors).
- Tests: **157 tests passing**.

## 5. Remaining failures (2/20)

1. **Question 4 — chess puzzle image:** the PNG was downloaded and analysed; the agent tried to solve it with its own search and timed out. `chess_analyze` with Stockfish was added and verified: with the correct FEN (respecting the rotated board coordinates) Stockfish returns a best move, but the agent still does not reliably complete the board transcription and tool call within the available time.
2. **Question 15 — Universe Today article → paper → NASA award:** it was solved once in a direct `qwen3.8-flash` run, but later retries exhausted steps and it was not consolidated into the submitted run; it was submitted empty for transparency and reproducibility.

## 6. Academic integrity

- Final runs used the active `atlas.security.integrity` guard and reinforced prompt.
- The final state contains no ground-truth/answer-repository URLs in evidence (0 matches).
- The input files used are only the official task attachments (`gaia-benchmark/GAIA` after accepting its terms); the dataset with answers and solution repositories were not consulted.
- Improvements are general tools and prompts (video, remote PDF, web headers, chess analysis); no answers were hardcoded and the score was not used to pick answers.

## 7. Artifacts and reproducibility

- Run directory: `.atlas/runs/20261214T225316Z-bfac555c/` (git-ignored; not uploaded).
- Local input inbox: `.atlas/task_files/` (git-ignored; not uploaded).
- Latest exports: `exports/results_20261215T142700Z.{json,csv,xlsx}` (and later exports in the same directory).
- Automated tests: **157 tests passing** (`pytest`), `ruff check` and `mypy` clean, without consuming the official API or external providers.
- Public Space: `https://huggingface.co/spaces/ajmelper/Final_Assignment_Template` (free `zero-a10g` hardware), used as `agent_code`.

## 8. Limitations and next steps

1. **Official result:** **70.0 % (14/20)**. It meets the 30 % minimum and the 60 % target; the local ceiling of completed answers is 90 % (18/20).
2. **Improvement margin:** reliably solving questions 4 and 15 and reviewing possible mistakes among the 4 completed answers that did not match. Any future submission must come from real agent runs and recorded answers.
