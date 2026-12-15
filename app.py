"""ATLAS Research Agent — Gradio interface.

Run locally with ``python app.py``. On Hugging Face Spaces the OAuth profile is
injected by Gradio when a handler declares ``profile: gr.OAuthProfile | None``.
"""

from __future__ import annotations

import os
import sys
import uuid
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import gradio as gr
from dotenv import load_dotenv

_ROOT = Path(__file__).resolve().parent
if str(_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(_ROOT / "src"))

load_dotenv(_ROOT / ".env")

# ZeroGPU Spaces require at least one @spaces.GPU function at startup. ATLAS runs
# on CPU; this no-op exists only to satisfy that platform check when `spaces` is installed.
try:
    import spaces
except ImportError:
    spaces = None

if spaces is not None:

    @spaces.GPU
    def atlas_gpu_startup_noop() -> str:
        return "ok"


from atlas.agent import AtlasAgent, TaskResult  # noqa: E402
from atlas.config import (  # noqa: E402
    SUPPORTED_PROVIDERS,
    ConfigError,
    Settings,
    load_settings,
    redacted_summary,
    require_model_ready,
    with_overrides,
)
from atlas.evaluation import (  # noqa: E402
    EvaluationRunner,
    RunStore,
    build_submission_from_store,
    export_results,
    load_run_snapshot,
)
from atlas.gaia import GaiaClient  # noqa: E402
from atlas.gaia.errors import GaiaError  # noqa: E402
from atlas.observability.logging import configure_logging, get_logger  # noqa: E402
from atlas.observability.usage import format_cost  # noqa: E402

logger = get_logger("atlas.app")
TABLE_HEADERS = [
    "Task ID",
    "Estado",
    "Respuesta",
    "Herramientas",
    "Duración (s)",
    "Pasos",
    "Errores/Reintentos",
    "Tokens (in/out)",
    "Coste (USD)",
]


def profile_username(profile: Any) -> str | None:
    if profile is None:
        return None
    if isinstance(profile, dict):
        value = profile.get("username") or profile.get("name")
    else:
        value = getattr(profile, "username", None) or getattr(profile, "name", None)
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def format_tokens(tokens_in: int | None, tokens_out: int | None) -> str:
    if tokens_in is None and tokens_out is None:
        return "no disponible"
    return f"{tokens_in if tokens_in is not None else '?'} / {tokens_out if tokens_out is not None else '?'}"


def table_rows(records: list[dict[str, Any]]) -> list[list[Any]]:
    rows: list[list[Any]] = []
    for record in records:
        duration = record.get("duration_s")
        error_text = " | ".join(record.get("errors") or [])
        rows.append(
            [
                record.get("task_id", ""),
                record.get("status", ""),
                record.get("answer", ""),
                ", ".join(record.get("tools_used") or []),
                "—" if duration is None else f"{float(duration):.1f}",
                record.get("steps", 0),
                f"{error_text} (reintentos: {record.get('retries', 0)})"
                if error_text
                else f"reintentos: {record.get('retries', 0)}",
                format_tokens(record.get("tokens_input"), record.get("tokens_output")),
                format_cost(record.get("cost_usd")),
            ]
        )
    return rows


def task_detail(result: TaskResult) -> str:
    lines = [
        f"**Estado:** {result.status}",
        f"**Respuesta:** {result.answer if result.answer else '—'}",
        f"**Herramientas:** {', '.join(result.tools_used) if result.tools_used else 'ninguna'}",
        f"**Duración:** {result.duration_s:.1f} s · **Pasos:** {result.steps} · **Reintentos/errores de herramienta:** {result.retries}",
        f"**Tokens:** {format_tokens(result.tokens_input, result.tokens_output)} · **Coste:** {format_cost(result.cost_usd)}",
    ]
    if result.error:
        lines.append(f"**Error:** {result.error}")
    if result.validation_issues:
        lines.append(f"**Problemas de formato:** {'; '.join(result.validation_issues)}")
    return "\n\n".join(lines)


def effective_settings(
    base: Settings,
    provider: str,
    model_id: str,
    api_base: str,
    temperature: float,
    max_steps: int,
    max_tokens: int,
) -> Settings:
    return with_overrides(
        base,
        model_provider=(provider or "").strip().lower(),
        model_id=(model_id or "").strip(),
        api_base=(api_base or "").strip() or None,
        temperature=float(temperature),
        max_steps=int(max_steps),
        max_tokens=int(max_tokens),
    )


def config_summary_markdown(settings: Settings) -> str:
    summary = redacted_summary(settings)
    ready = "sí" if summary["api_key_configured"] else "no (configura el secreto en el entorno o en el Space)"
    return (
        "**Configuración activa (sin secretos)**\n\n"
        f"- Proveedor: `{summary['model_provider']}` · Modelo: `{summary['model_id']}`\n"
        f"- Endpoint: `{summary['api_base']}`\n"
        f"- Credencial configurada: {ready}\n"
        f"- Temperatura: {summary['temperature']} · max_tokens: {summary['max_tokens']} · max_steps: {summary['max_steps']}\n"
        f"- Visión: `{summary['vision_model']}` · Audio: `{summary['audio_model']}` "
        f"(credencial: {'sí' if summary['audio_key_configured'] else 'no'})\n"
        f"- Precios configurados: {'sí' if summary['price_configured'] else 'no'}"
    )


def run_single(
    settings: Settings,
    *,
    question: str | None = None,
    random_question: bool = False,
) -> dict[str, Any]:
    """Run one custom or random GAIA question without calling /submit."""

    try:
        require_model_ready(settings)
    except ConfigError as exc:
        return {"ok": False, "question": question or "", "answer": "", "detail": f"Configuración incompleta: {exc}"}
    client = GaiaClient(settings.gaia_api_url, timeout=settings.gaia_timeout_s, max_retries=settings.gaia_max_retries)
    try:
        file_name = ""
        task_id = f"manual-{uuid.uuid4().hex[:8]}"
        text = (question or "").strip()
        if random_question:
            question_obj = client.get_random_question()
            task_id = question_obj.task_id
            text = question_obj.question
            file_name = question_obj.file_name
        if not text:
            return {"ok": False, "question": "", "answer": "", "detail": "Introduce una pregunta."}
        result = AtlasAgent(settings, client).run(
            task_id, text, file_name=file_name, run_id=f"manual-{uuid.uuid4().hex[:8]}"
        )
        return {
            "ok": result.status == "completed",
            "question": text,
            "answer": result.answer,
            "detail": task_detail(result),
        }
    except GaiaError as exc:
        return {"ok": False, "question": question or "", "answer": "", "detail": f"Error de la API GAIA: {exc}"}
    except Exception as exc:
        return {"ok": False, "question": question or "", "answer": "", "detail": f"Error: {type(exc).__name__}: {exc}"}
    finally:
        client.close()


def evaluation_progress(
    settings: Settings,
    run_id: str | None = None,
    *,
    force: bool = False,
) -> Iterator[tuple[str, list[list[Any]], str | None]]:
    """Yield (progress message, table rows, run_id) after each runner event."""

    client = GaiaClient(settings.gaia_api_url, timeout=settings.gaia_timeout_s, max_retries=settings.gaia_max_retries)
    store = RunStore(settings.run_dir)
    runner = EvaluationRunner(settings, client, store)
    current_run_id = run_id
    try:
        for event in runner.iter_run(run_id=run_id, force=force):
            current_run_id = str(event["run_id"])
            _, records = load_run_snapshot(store, current_run_id)
            rows = table_rows(records)
            if event["event"] == "run_finished":
                message = (
                    f"Evaluación terminada — completadas: {event.get('completed', 0)}, "
                    f"fallidas: {event.get('failed', 0)}, total: {event.get('total', 0)}. "
                    "Revisa la tabla y exporta antes de enviar. El envío oficial es un botón independiente."
                )
            elif event["event"] == "task_skipped":
                message = f"[{event['index']}/{event['total']}] Tarea {event['task_id']} ya completada; se reutiliza."
            elif event["event"] == "task_started":
                message = f"[{event['index']}/{event['total']}] Ejecutando tarea {event['task_id']}..."
            else:
                message = (
                    f"[{event['index']}/{event['total']}] Tarea {event['task_id']} finalizada con estado "
                    f"{event.get('task_status', '?')}."
                )
            yield message, rows, current_run_id
    except Exception as exc:
        yield f"Error durante la evaluación: {type(exc).__name__}: {exc}", [], current_run_id
    finally:
        client.close()


def run_export(settings: Settings, fmt: str, run_id: str | None) -> tuple[str, str | None]:
    store = RunStore(settings.run_dir)
    selected = run_id or store.latest_run_id()
    if not selected:
        return "No hay ninguna ejecución para exportar.", None
    try:
        path = export_results(store, selected, fmt or "json")
        return f"Exportado: {path.name}", str(path)
    except Exception as exc:
        return f"Error al exportar: {exc}", None


def submit_official(
    settings: Settings,
    profile: Any,
    run_id: str | None,
    allow_incomplete: bool = False,
) -> str:
    """Independent official submission: uses persisted answers and never recalculates the score."""

    username = profile_username(profile)
    if not username:
        return "Debes iniciar sesión con Hugging Face para enviar la evaluación oficial."
    store = RunStore(settings.run_dir)
    selected = run_id or store.latest_run_id()
    if not selected:
        return "No hay ninguna evaluación registrada para enviar."
    space_id = os.getenv("SPACE_ID")
    try:
        payload = build_submission_from_store(
            store,
            selected,
            username=username,
            space_id=space_id,
            allow_incomplete=bool(allow_incomplete),
        )
    except ValueError as exc:
        return f"Envío no realizado: {exc}"
    client = GaiaClient(settings.gaia_api_url, timeout=settings.gaia_timeout_s, max_retries=settings.gaia_max_retries)
    try:
        score = client.submit(payload)
        return (
            f"Envío realizado correctamente.\n\n"
            f"- Usuario: {score.username}\n"
            f"- Puntuación oficial: {score.score} %\n"
            f"- Aciertos: {score.correct_count}/{score.total_attempted}\n"
            f"- Mensaje: {score.message}\n"
            f"- Fecha: {score.timestamp}"
        )
    except GaiaError as exc:
        return f"Error al enviar la evaluación oficial: {exc}. Los resultados locales se conservan; puedes reintentar."
    except Exception as exc:
        return f"Error inesperado al enviar: {type(exc).__name__}: {exc}. Los resultados locales se conservan."
    finally:
        client.close()


def oauth_enabled() -> bool:
    """OAuth needs a Hugging Face Space or a local HF login; allow explicit override."""

    override = os.getenv("ATLAS_ENABLE_OAUTH")
    if override is not None:
        return override.strip().lower() in {"1", "true", "yes", "on"}
    if os.getenv("SPACE_ID") or os.getenv("HF_TOKEN"):
        return True
    try:
        from huggingface_hub import get_token

        return bool(get_token())
    except Exception:
        return False


def build_demo(settings: Settings | None = None) -> gr.Blocks:
    base_settings = settings or load_settings()
    use_oauth = oauth_enabled()

    def show_session(profile: gr.OAuthProfile | None) -> str:
        username = profile_username(profile)
        if username:
            return f"**Sesión:** `{username}` (autenticado con Hugging Face)"
        return "**Sesión:** no autenticado. Inicia sesión con Hugging Face para poder enviar la evaluación oficial."

    def _effective_or_error(
        provider: str, model_id: str, api_base: str, temperature: float, max_steps: int, max_tokens: int
    ) -> tuple[Settings | None, str]:
        try:
            return (
                effective_settings(base_settings, provider, model_id, api_base, temperature, max_steps, max_tokens),
                "",
            )
        except ConfigError as exc:
            return None, f"Configuración inválida: {exc}"

    with gr.Blocks(title="ATLAS Research Agent") as demo:
        gr.Markdown(
            "# ATLAS Research Agent\n"
            "Agente autónomo de investigación (smolagents + Gradio) para el proyecto final del AI Agents Course. "
            "Ejecutar la evaluación, exportar resultados y enviar la puntuación oficial son acciones separadas."
        )
        if use_oauth:
            gr.LoginButton()
            session_md = gr.Markdown()
            demo.load(show_session, inputs=None, outputs=session_md)
        else:
            gr.Markdown(
                "**Sesión:** inicio de sesión OAuth deshabilitado en local (requiere Hugging Face Space o "
                "`HF_TOKEN`). La pregunta personalizada, la aleatoria y la evaluación funcionan; el envío oficial "
                "permanecerá deshabilitado."
            )

        with gr.Accordion("Configuración del modelo (sin secretos)", open=False):
            with gr.Row():
                provider = gr.Dropdown(
                    label="Proveedor", choices=list(SUPPORTED_PROVIDERS), value=base_settings.model_provider
                )
                model_id = gr.Textbox(label="Modelo", value=base_settings.model_id)
                api_base = gr.Textbox(label="Endpoint / API base", value=base_settings.api_base or "")
            with gr.Row():
                temperature = gr.Slider(
                    label="Temperatura", minimum=0.0, maximum=2.0, step=0.05, value=base_settings.temperature
                )
                max_steps = gr.Slider(
                    label="Pasos máximos", minimum=1, maximum=40, step=1, value=base_settings.max_steps
                )
                max_tokens = gr.Number(label="max_tokens", value=base_settings.max_tokens, precision=0)
            config_md = gr.Markdown(config_summary_markdown(base_settings))

            def refresh_summary(prov: str, mid: str, base: str, temp: float, steps: int, tokens: int) -> str:
                conf, error = _effective_or_error(prov, mid, base, temp, steps, tokens)
                return error if conf is None else config_summary_markdown(conf)

            refresh_btn = gr.Button("Aplicar y revisar configuración")
            refresh_btn.click(
                refresh_summary,
                inputs=[provider, model_id, api_base, temperature, max_steps, max_tokens],
                outputs=config_md,
            )

        config_inputs = [provider, model_id, api_base, temperature, max_steps, max_tokens]

        with gr.Tab("Pregunta personalizada"):
            custom_question = gr.Textbox(label="Pregunta", lines=4, placeholder="Escribe una pregunta de prueba...")
            custom_btn = gr.Button("Ejecutar pregunta personalizada", variant="primary")
            custom_answer = gr.Textbox(label="Respuesta final", interactive=False)
            custom_detail = gr.Markdown()

            def custom_handler(question: str, prov: str, mid: str, base: str, temp: float, steps: int, tokens: int):
                conf, error = _effective_or_error(prov, mid, base, temp, steps, tokens)
                if conf is None:
                    return "", error
                outcome = run_single(conf, question=question)
                return outcome["answer"], outcome["detail"]

            custom_btn.click(
                custom_handler,
                inputs=[custom_question, *config_inputs],
                outputs=[custom_answer, custom_detail],
            )

        with gr.Tab("Pregunta aleatoria de GAIA"):
            random_btn = gr.Button("Obtener y ejecutar pregunta aleatoria", variant="primary")
            random_question_box = gr.Textbox(label="Pregunta recibida", lines=4, interactive=False)
            random_answer = gr.Textbox(label="Respuesta final", interactive=False)
            random_detail = gr.Markdown()

            def random_handler(prov: str, mid: str, base: str, temp: float, steps: int, tokens: int):
                conf, error = _effective_or_error(prov, mid, base, temp, steps, tokens)
                if conf is None:
                    return "", "", error
                outcome = run_single(conf, random_question=True)
                return outcome["question"], outcome["answer"], outcome["detail"]

            random_btn.click(
                random_handler,
                inputs=config_inputs,
                outputs=[random_question_box, random_answer, random_detail],
            )

        with gr.Tab("Evaluación (20 preguntas)"):
            with gr.Row():
                start_btn = gr.Button("Iniciar evaluación nueva", variant="primary")
                resume_btn = gr.Button("Reanudar última ejecución")
                force_btn = gr.Button("Repetir todas (forzar)")
            progress_md = gr.Markdown("Sin evaluación en curso.")
            results_table = gr.DataFrame(
                headers=TABLE_HEADERS,
                label="Resultados por pregunta",
                interactive=False,
                wrap=True,
            )
            run_state = gr.State(None)

            def _make_eval_handler(resume: bool, force: bool):
                def handler(
                    prov: str,
                    mid: str,
                    base: str,
                    temp: float,
                    steps: int,
                    tokens: int,
                    current_run: str | None,
                ):
                    conf, error = _effective_or_error(prov, mid, base, temp, steps, tokens)
                    if conf is None:
                        yield error, [], current_run
                        return
                    try:
                        require_model_ready(conf)
                    except ConfigError as exc:
                        yield f"Configuración incompleta: {exc}", [], current_run
                        return
                    selected_run = current_run if (resume or force) else None
                    if (resume or force) and not selected_run:
                        selected_run = RunStore(conf.run_dir).latest_run_id()
                        if not selected_run:
                            yield "No hay ninguna ejecución previa que reanudar o repetir.", [], current_run
                            return
                    yield from evaluation_progress(conf, selected_run, force=force)

                return handler

            start_btn.click(
                _make_eval_handler(resume=False, force=False),
                inputs=[*config_inputs, run_state],
                outputs=[progress_md, results_table, run_state],
            )
            resume_btn.click(
                _make_eval_handler(resume=True, force=False),
                inputs=[*config_inputs, run_state],
                outputs=[progress_md, results_table, run_state],
            )
            force_btn.click(
                _make_eval_handler(resume=True, force=True),
                inputs=[*config_inputs, run_state],
                outputs=[progress_md, results_table, run_state],
            )

            with gr.Row():
                export_format = gr.Dropdown(
                    label="Formato de exportación", choices=["json", "csv", "xlsx"], value="json"
                )
                export_btn = gr.Button("Exportar resultados")
            export_status = gr.Markdown()
            export_file = gr.File(label="Archivo exportado")

            def export_handler(fmt: str, current_run: str | None):
                message, path = run_export(base_settings, fmt, current_run)
                return message, path

            export_btn.click(export_handler, inputs=[export_format, run_state], outputs=[export_status, export_file])

        with gr.Tab("Envío oficial"):
            gr.Markdown(
                "El envío oficial usa exclusivamente las respuestas guardadas de la última ejecución y la puntuación "
                "devuelta por la API. Requiere sesión de Hugging Face y `SPACE_ID`."
            )
            allow_incomplete = gr.Checkbox(
                label="Confirmo el envío aunque haya tareas pendientes o fallidas (se enviarán vacías si no tienen respuesta)",
                value=False,
            )
            submit_btn = gr.Button("Enviar evaluación oficial", variant="stop")
            submit_status = gr.Markdown()

            def submit_handler(
                current_run: str | None,
                allow: bool,
                profile: gr.OAuthProfile | None = None,
            ):
                return submit_official(base_settings, profile, current_run, bool(allow))

            submit_btn.click(submit_handler, inputs=[run_state, allow_incomplete], outputs=submit_status)

    demo.queue(default_concurrency_limit=1)
    return demo


def main() -> None:
    settings = load_settings()
    configure_logging(settings.log_level)
    print("ATLAS Research Agent — configuración no sensible:")
    for key, value in redacted_summary(settings).items():
        print(f"  {key}: {value}")
    demo = build_demo(settings)
    demo.launch(
        server_name=os.getenv("GRADIO_SERVER_NAME", "0.0.0.0"),
        server_port=int(os.getenv("GRADIO_SERVER_PORT", os.getenv("PORT", "7860"))),
    )


if __name__ == "__main__":
    main()
