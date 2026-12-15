# ATLAS Research Agent

**Language:** English · [Español](README.es.md)

ATLAS Research Agent is a general-purpose autonomous research assistant built with **smolagents** and **Gradio** for the final assignment of the **Hugging Face AI Agents Course**. It is designed to solve the 20 Level 1 GAIA benchmark questions served by the official course evaluation API, returning concise answers compatible with the API's **Exact Match** scoring.

- **Author:** Aythami Melián Perdomo
- **Organization:** CodeSecure Forge
- **GitHub:** [ajmelian](https://github.com/ajmelian) · **Hugging Face:** [ajmelper](https://huggingface.co/ajmelper)
- **License:** MIT

## Hugging Face Space deployment and GitHub source

**Update 2026-12-15:** the agent is now deployed and running in a public Hugging Face Space using the free **ZeroGPU (`zero-a10g`)** hardware:

- **Space:** https://huggingface.co/spaces/ajmelper/Final_Assignment_Template
- **Runtime URL:** https://ajmelper-final-assignment-template.hf.space
- **Official `agent_code`:** `https://huggingface.co/spaces/ajmelper/Final_Assignment_Template/tree/main`

`zero-a10g` is free but requires at least one function decorated with `@spaces.GPU` at startup; ATLAS runs on CPU, so `app.py` defines a minimal `@spaces.GPU` no-op solely to satisfy that platform check (guarded so local runs do not need the `spaces` package). The standard `cpu-basic` hardware still returned HTTP 402 for Gradio without PRO.

The course instructions suggest deploying the agent as a free Gradio Space on Hugging Face and using that Space URL as the `agent_code` code link. However, when this project was ready to deploy (2026-12-14), Hugging Face returned **HTTP 402 Payment Required** when creating a Gradio (or Docker) Space with the `cpu-basic` hardware:

```text
Static Spaces are free for everyone, but hosting Gradio and Docker Spaces on free cpu-basic requires a PRO subscription.
```

Only **static** Spaces and the free **ZeroGPU (`zero-a10g`)** flavor with a `@spaces.GPU` function could be used without PRO; the default `cpu-basic` Gradio flavor returned HTTP 402. Because the project explicitly avoids contracting paid infrastructure, the deployment uses the free ZeroGPU flavor, while the complete public source code and bilingual documentation are hosted on **GitHub**:

- GitHub repository: `https://github.com/ajmelian/atlas-research-agent`
- Hugging Face Space: `https://huggingface.co/spaces/ajmelper/Final_Assignment_Template`

Consequences:

- The code runs locally, is fully testable, and the Space is live (verified end-to-end with a synthetic question).
- **Official submission completed (2026-12-15):** after a second iteration that recovered 2 more answers, the official API returned **70.0 % (14/20 correct)** for user `ajmelper` with the Space `agent_code` (up from 60.0 % / 12/20 in the first submission). This exceeds the 30 % course threshold and the 60 % technical target. The local run results below come from real executions of the agent.

## What it does

For each question, the agent interprets the goal and required answer format, selects tools dynamically through the `smolagents` ReAct/CodeAct loop, gathers and contrasts evidence, validates the final answer, and returns **only** the requested answer (no explanations, citations, Markdown or `FINAL ANSWER` prefix).

Main capabilities:

- Autonomous `CodeAgent` (with optional `ToolCallingAgent`) using the evaluated English prompt.
- Fourteen tools covering web search, webpages, Wikipedia, task files, PDF, spreadsheets (XLSX/XLS/CSV/TSV), controlled Python calculations, chess analysis, image analysis, public YouTube video analysis, audio transcription, ZIP archives, answer validation and inert text reading.
- Typed client for the official Agent Evaluation API: `GET /questions`, `GET /random-question`, `GET /files/{task_id}`, `POST /submit`.
- Full 20-question evaluation with atomic per-task persistence, resumption after interruption, forced retries, and JSON/CSV/XLSX export.
- Gradio interface with Hugging Face OAuth (when available), non-sensitive model configuration, custom question, random GAIA question, progress, results table, export and a separate official submission button.
- Security controls against prompt injection, SSRF, unsafe code execution, path traversal, ZIP Slip/zip bombs, oversized downloads, secret leakage and benchmark ground-truth retrieval.
- Structured JSON logs, per-task JSONL traces, token accounting and optional cost estimation.

## How it works

```text
Gradio UI (app.py)
  ├── Custom / random question ──► AtlasAgent (smolagents CodeAgent)
  ├── Evaluation (20 questions) ──► EvaluationRunner ──► RunStore (.atlas/runs)
  │                                     │                    ├── run.json
  │                                     │                    ├── tasks/<task_id>.json
  │                                     │                    ├── traces/<task_id>.jsonl
  │                                     │                    └── exports/
  │                                     ▼
  │                              GaiaClient ◄──► Official Evaluation API
  └── Separate "Submit" button ──► build_submission_from_store ──► POST /submit
```

1. The runner fetches the 20 questions from the official API and creates an isolated workspace per task.
2. The agent receives the question, task ID and associated file name (if any). Tools are bound to that task context, so `download_task_file` only accepts the current `task_id`.
3. `CodeAgent` runs the autonomous loop with `max_steps` (default 20) and a per-question time budget. Every tool invocation and error is recorded in the trace.
4. The final candidate is validated conservatively: only outer/redundant whitespace is cleaned; case, punctuation, decimal precision and units are preserved. Explanations, Markdown and the `FINAL ANSWER` prefix are rejected. One bounded recovery attempt is allowed.
5. Evidence (URLs, tools, adjustments) is stored separately from the submitted answer.
6. The task record is written atomically. `running` tasks left by an interruption become `pending` on resume; completed tasks are skipped unless forced.
7. Exporting or running never calls `/submit`; official submission is an independent, explicit action.

### Tools

| Tool | Purpose |
|---|---|
| `web_search` | Search the web (DuckDuckGo via `ddgs` by default) and return title, URL and snippet. |
| `visit_webpage` | Fetch public HTTP(S) pages, clean HTML and return truncated readable text. |
| `wikipedia_search` | Search Wikipedia and return summaries and reference URLs. |
| `download_task_file` | Download the current GAIA task file via `GET /files/{task_id}` with size/type limits and an optional legitimate local inbox fallback. |
| `read_pdf` | Extract text and metadata from PDFs with PyMuPDF. |
| `read_spreadsheet` | Declarative preview/filter/sort/aggregate operations on XLSX, XLS, CSV and TSV files. |
| `python_calculator` | Controlled numeric/statistical calculations in a restricted executor. |
| `analyze_image` | Analyse images with a configurable multimodal model (defaults to the main model). |
| `transcribe_audio` | Transcribe audio through an OpenAI-compatible `/audio/transcriptions` API (default: Hugging Face router with `openai/whisper-large-v3-turbo`). |
| `read_archive` | List/extract ZIP files safely (no ZIP Slip, symlinks, encryption or zip bombs). |
| `validate_answer` | Deterministic validation of formatting constraints and final answer hygiene. |
| `read_text_file` | Auxiliary inert reading of text/code files; `.py` files are never executed. |
| `analyze_video` | Download a public YouTube video (≤5 min, low-res) with yt-dlp, sample up to 30 frames into a contact sheet and analyse it with the vision model. |
| `chess_analyze` | Validate a chess FEN with python-chess and, when a local Stockfish binary is configured (`ATLAS_STOCKFISH_PATH`), return the best move in SAN/UCI. |

## Technical stack

- Python 3.12+ (Ubuntu local).
- `smolagents==1.26.0`, `gradio[oauth]==5.50.0`, `httpx`, `beautifulsoup4`, `pandas`, `openpyxl`, `xlrd`, `pymupdf`, `pillow`, `ddgs`, `python-dotenv`.
- Quality: `pytest`, `ruff`, `mypy`.
- Model: provider-agnostic adapter with `InferenceClientModel` (`hf`), `OpenAIModel` (`openai_compatible`) and optional `LiteLLMModel`. Default: **OpenCode Go / DeepSeek V4.1 Flash** (`https://opencode.ai/inference/go/openai/v1`, model `deepseek-v4.1-flash`) with `x-opencode-session` and custom `User-Agent` headers.
- Persistence: local JSON files with atomic writes (`write temp + os.replace`); no external database or microservices.

## Project structure

```text
.
├── app.py                     # Gradio interface
├── src/atlas/
│   ├── agent.py               # smolagents agent, recovery, task results
│   ├── config.py              # typed environment configuration
│   ├── models.py              # provider-agnostic model factory
│   ├── prompts.py             # evaluated agent instructions + integrity rules
│   ├── validation.py          # Exact Match-oriented conservative validation
│   ├── files.py               # task context, confined workspace, optional inbox
│   ├── multimodal.py          # image analysis and audio transcription APIs
│   ├── gaia/                  # typed API client, schemas and errors
│   ├── tools/                 # agent tools and per-task registry
│   ├── research/web.py        # web search, page extraction, Wikipedia
│   ├── evaluation/            # runner, atomic store, export
│   ├── security/              # SSRF guard, path guard, redaction, executor, integrity
│   └── observability/         # JSON logs, JSONL traces, token/cost usage, optional OTel
├── tests/                     # unit, integration, contract and security tests
├── openspec/                  # specification-driven change and capability specs
├── docs/                      # architecture, security, evaluation, deployment, research
├── requirements.txt
├── pyproject.toml
├── .env.example
└── CHANGELOG.md
```

## Requirements to run it

- **System:** Ubuntu/Linux (or any OS with Python 3.12+), internet access to reach the model endpoint, the GAIA evaluation API, web search/Wikipedia and, optionally, the audio transcription API. No GPU is required.
- **Python dependencies:** installed from `requirements.txt` (smolagents, Gradio, httpx, pandas, PyMuPDF, Pillow, etc.).
- **Local `.env` file (not uploaded to GitHub):** copy `.env.example` to `.env` in the project root and fill in the values. `.env` is listed in `.gitignore` and must never be committed or shared.
  ```bash
  cp .env.example .env
  chmod 600 .env
  ```
- **Required token for the model:** `ATLAS_API_KEY` in `.env` must contain an OpenCode Console API key (`oc_sk_...`) from a workspace with an active **OpenCode Go** subscription or balance. Without it the agent cannot call the model.
- **Audio transcription:** works out of the box on CPU with the local free/open-source `faster-whisper` backend (`ATLAS_AUDIO_BACKEND=local`, model `base`, `int8`; ffmpeg or `imageio-ffmpeg` is used to decode audio). No token is required. Optionally, an OpenAI-compatible `/audio/transcriptions` API can be configured with `ATLAS_AUDIO_BACKEND=openai_compatible` plus `ATLAS_AUDIO_API_KEY` (or `HF_TOKEN`), `ATLAS_AUDIO_API_BASE` and `ATLAS_AUDIO_MODEL`; the Hugging Face router returned HTTP 402 without pre-paid credits/PRO, so the local backend is the default.
- **No keys required for:** the public GAIA evaluation API (`/questions`, `/random-question`, `/files/{task_id}`), Wikipedia, or the default DuckDuckGo search (`ddgs`).
- **Optional variables:** `ATLAS_PRICE_INPUT_PER_MTOK` / `ATLAS_PRICE_OUTPUT_PER_MTOK` for cost estimation; `ATLAS_LOCAL_TASK_FILES_DIR` for legitimately obtained pre-staged task input files; model, limits and endpoint overrides (see `.env.example`).
- **Authentication for the interface / official submission:** `HF_TOKEN` or `hf auth login` enables the local Hugging Face OAuth login button. Official submission additionally needs a public Hugging Face Space `SPACE_ID` (not available in this GitHub-only deployment, so submission is disabled by default).

## Installation and local usage

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt pytest ruff mypy
cp .env.example .env    # fill in tokens and settings locally; never commit .env
chmod 600 .env
python app.py
```

The default model reads `ATLAS_API_KEY` from `.env`; audio transcription reads `HF_TOKEN` (or `ATLAS_AUDIO_API_KEY`) from `.env`.

Run the quality gates:

```bash
pytest -q
ruff check src app.py tests
mypy
```

Tests use synthetic questions and local doubles; real network sockets are blocked during the automated suite and the official evaluation API is never consumed.

## Configuration highlights

| Variable | Default | Purpose |
|---|---|---|
| `ATLAS_MODEL_PROVIDER` | `openai_compatible` | `openai_compatible`, `hf` or `litellm`. |
| `ATLAS_MODEL_ID` | `deepseek-v4.1-flash` | Model identifier. |
| `ATLAS_API_BASE` | `https://opencode.ai/inference/go/openai/v1` | OpenAI-compatible endpoint. |
| `ATLAS_API_KEY` | — (secret) | Provider API key. |
| `ATLAS_MAX_STEPS` | `20` | Maximum agent steps per question. |
| `ATLAS_MAX_QUESTION_TIME_S` | `300` | Per-question budget. |
| `ATLAS_GAIA_API_URL` | `https://agents-course-unit4-scoring.hf.space` | Official evaluation API. |
| `ATLAS_RUN_DIR` | `.atlas/runs` | Persistence directory. |
| `ATLAS_AUDIO_BACKEND` | `local` | `local` (free CPU faster-whisper), `openai_compatible` or `disabled`. |
| `ATLAS_AUDIO_LOCAL_MODEL` | `base` | Local faster-whisper model (`tiny`, `base`, `small`, …). |
| `ATLAS_AUDIO_MODEL` | `openai/whisper-large-v3-turbo` | Model for the optional API backend. |
| `ATLAS_AUDIO_API_BASE` | `https://router.huggingface.co/v1` | Optional audio API base URL. |
| `ATLAS_LOCAL_TASK_FILES_DIR` | empty | Optional inbox for legitimate pre-staged task input files. |
| `ATLAS_PRICE_INPUT_PER_MTOK` / `ATLAS_PRICE_OUTPUT_PER_MTOK` | empty | Optional cost estimation prices. |

Full list and defaults: [`.env.example`](.env.example) and [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

## Evaluation status (official result: 70.0 % — 14/20)

- **Run date:** 2026-12-14 · **Selective retries:** 2026-12-15 · **Run ID:** `20261214T225316Z-bfac555c`
- **Model:** OpenCode Go / DeepSeek V4.1 Flash (CodeAgent; retries with `max_steps=30`, remote PDF reading, local `faster-whisper:base` audio backend).
- **Outcome:** **18 tasks completed and 2 failed** (local ceiling **18/20 = 90 %** if all completed answers were correct). Failures: question 4 (chess-puzzle image, timeout) and question 15 (NASA award paper, step limit).
- **File tasks:** after the owner accepted the access terms of the official gated `gaia-benchmark/GAIA` dataset, only the 5 input files were downloaded to the git-ignored local inbox `.atlas/task_files/` (no parquet/metadata/ground truth). Re-running with `ATLAS_LOCAL_TASK_FILES_DIR` solved 4 of 5 file tasks (2 MP3 with local Whisper, 1 `.py` read as inert text, 1 XLSX); only the chess-puzzle image timed out.
- **Tokens recorded:** 2,359,757 input / 75,167 output in the final state of the last attempts; 10,525,471 / 252,462 across all attempts with data (the timed-out image attempt reported no tokens). Reference cost ≈ 1.73 USD at 0.15/0.60 USD per Mtok, subject to Go plan limits.
- **Official score:** **70.0 % — 14/20 correct** (second submission 2026-12-15T15:05:59Z as `ajmelper` with `agent_code=https://huggingface.co/spaces/ajmelper/Final_Assignment_Template/tree/main`; API message: `High score updated on leaderboard.`). The first submission scored 60.0 % (12/20); recovering questions 2 and 8 added 2 correct answers. The 2 still-failed tasks (4 and 15) were submitted empty.
- **Quality gates:** 146 tests passing, `ruff check` and `mypy` clean.

Detailed results report: [`docs/RESULTS.en.md`](docs/RESULTS.en.md) · [`docs/RESULTS.es.md`](docs/RESULTS.es.md). More details and discarded-run notes: [`docs/EVALUATION.md`](docs/EVALUATION.md).

## Security and academic integrity

- External content is delimited and treated as untrusted data; delimiter injection is neutralised.
- SSRF guard validates scheme, credentials, port, resolved IP and every redirect; blocks private/loopback/link-local/metadata addresses.
- Filesystem access is confined to the task workspace; ZIP extraction is checked before writing.
- Agent code runs in a restricted executor (`LocalPythonExecutor`, minimal imports, no secrets in its environment, no network/filesystem/OS access) with an opt-in Docker executor when available. A list of allowed imports is not considered a complete security boundary.
- Secrets are redacted from logs, traces, errors and exports; `.env` is git-ignored.
- Integrity guard (`atlas.security.integrity`) blocks searches containing task IDs/UUIDs, ground-truth phrases (`expected answer`, `ground truth`, `answer key`, `questions_data`, `owl-sft`, …) and URLs of answer repositories/datasets. The prompt also explicitly forbids using benchmark answers or ground truth.
- No benchmark answers, task IDs or solution lists are embedded in the source code.

See [`docs/SECURITY.md`](docs/SECURITY.md) and [`openspec/changes/build-atlas-research-agent/`](openspec/changes/build-atlas-research-agent/).

## Documentation

- [Spanish README](README.es.md)
- [Results report (English)](docs/RESULTS.en.md) · [Informe de resultados (Español)](docs/RESULTS.es.md)
- [Phase 1 research and constraints](docs/PHASE1_RESEARCH.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Security](docs/SECURITY.md)
- [Evaluation](docs/EVALUATION.md)
- [Deployment](docs/DEPLOYMENT.md)
- [OpenSpec proposal](openspec/changes/build-atlas-research-agent/proposal.md)
- [Changelog](CHANGELOG.md)

## License

MIT © 2026 Aythami Melián Perdomo — CodeSecure Forge. See [LICENSE](LICENSE).
