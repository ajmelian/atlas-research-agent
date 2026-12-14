from __future__ import annotations

import json

import httpx
import pytest

from atlas.gaia import (
    AnswerItem,
    GaiaAccessDeniedError,
    GaiaClient,
    GaiaConnectionError,
    GaiaFileTooLargeError,
    GaiaNotFoundError,
    GaiaRetriesExhausted,
    GaiaTimeoutError,
    GaiaValidationError,
    Question,
    SubmissionRequest,
    build_agent_code,
    build_submission,
)


def _question(task_id: str = "synthetic-1") -> dict:
    return {"task_id": task_id, "question": "Synthetic question?", "Level": "1", "file_name": ""}


def _client(handler, **kwargs) -> GaiaClient:
    sleeps: list[float] = []
    return GaiaClient(
        "https://scoring.example",
        transport=httpx.MockTransport(handler),
        max_retries=kwargs.pop("max_retries", 2),
        sleep=sleeps.append,
        **kwargs,
    )


def test_questions_and_random_question_contract() -> None:
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(f"{request.method} {request.url.path}")
        if request.url.path == "/questions":
            return httpx.Response(200, json=[_question("a"), _question("b")])
        if request.url.path == "/random-question":
            return httpx.Response(200, json=_question("random-1"))
        return httpx.Response(404, json={"detail": "not found"})

    client = _client(handler)
    questions = client.get_questions()
    assert [q.task_id for q in questions] == ["a", "b"]
    assert all(isinstance(q, Question) and q.level == "1" for q in questions)
    random_q = client.get_random_question()
    assert random_q.task_id == "random-1"
    assert seen == ["GET /questions", "GET /random-question"]
    client.close()


def test_invalid_question_schema_is_rejected() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=[{"task_id": "x", "Level": "1"}])

    client = _client(handler)
    with pytest.raises(GaiaValidationError):
        client.get_questions()
    client.close()


def test_submit_payload_matches_openapi_contract() -> None:
    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["method"] = request.method
        captured["path"] = request.url.path
        captured["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                "username": "alice",
                "score": 65.0,
                "correct_count": 13,
                "total_attempted": 20,
                "message": "ok",
                "timestamp": "2026-12-14T00:00:00Z",
            },
        )

    client = _client(handler)
    payload = SubmissionRequest(
        username="alice",
        agent_code=build_agent_code("alice/ATLAS-Space"),
        answers=[AnswerItem(task_id="a", submitted_answer="42")],
    )
    score = client.submit(payload)
    assert captured["method"] == "POST" and captured["path"] == "/submit"
    assert set(captured["body"]) == {"username", "agent_code", "answers"}
    assert captured["body"]["agent_code"] == "https://huggingface.co/spaces/alice/ATLAS-Space/tree/main"
    assert captured["body"]["answers"] == [{"task_id": "a", "submitted_answer": "42"}]
    assert score.score == 65.0 and score.correct_count == 13 and score.total_attempted == 20
    client.close()


def test_submission_requires_username_and_space_id() -> None:
    with pytest.raises(ValueError):
        build_submission(None, "alice/space", [AnswerItem("a", "1")])
    with pytest.raises(ValueError):
        build_submission("alice", None, [AnswerItem("a", "1")])
    with pytest.raises(ValueError):
        build_agent_code("../evil")
    with pytest.raises(ValueError):
        build_submission("alice", "alice/space", [])


def test_file_download_and_errors() -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if request.url.path == "/files/ok-task":
            return httpx.Response(200, content=b"abc123", headers={"content-type": "image/png"})
        if request.url.path == "/files/missing":
            return httpx.Response(404, json={"detail": "No file path associated with task_id missing."})
        if request.url.path == "/files/forbidden":
            return httpx.Response(403, json={"detail": "File access denied."})
        return httpx.Response(500, json={"detail": "boom"})

    client = _client(handler)
    dest = client.download_file_to(
        "ok-task", __import__("pathlib").Path("/tmp/opencode/contract-ok.png"), max_bytes=100
    )
    assert dest.path.read_bytes() == b"abc123"
    assert dest.content_type == "image/png"
    dest.path.unlink()

    with pytest.raises(GaiaNotFoundError):
        client.download_file_to(
            "missing", __import__("pathlib").Path("/tmp/opencode/contract-missing.bin"), max_bytes=100
        )
    assert calls.count("/files/missing") == 1  # 404 is not retried

    with pytest.raises(GaiaAccessDeniedError):
        client.download_file_to(
            "forbidden", __import__("pathlib").Path("/tmp/opencode/contract-forbidden.bin"), max_bytes=100
        )
    assert calls.count("/files/forbidden") == 1

    with pytest.raises(GaiaValidationError):
        client.download_file_to("../etc/passwd", __import__("pathlib").Path("/tmp/opencode/x"), max_bytes=100)
    client.close()


def test_file_size_limits(tmp_path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/files/announced":
            return httpx.Response(200, content=b"x" * 50, headers={"content-length": "50"})
        return httpx.Response(200, content=b"x" * 50)

    client = _client(handler)
    for task_id in ("announced", "streamed"):
        dest = tmp_path / f"{task_id}.bin"
        with pytest.raises(GaiaFileTooLargeError):
            client.download_file_to(task_id, dest, max_bytes=10)
        assert not dest.exists()
        assert not list(tmp_path.glob("*.part"))
    client.close()


def test_retry_transient_errors_then_succeed() -> None:
    attempts = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        attempts["n"] += 1
        if attempts["n"] < 3:
            return httpx.Response(503, json={"detail": "unavailable"})
        return httpx.Response(200, json=[_question()])

    sleeps: list[float] = []
    client = GaiaClient(
        "https://scoring.example", transport=httpx.MockTransport(handler), max_retries=2, sleep=sleeps.append
    )
    questions = client.get_questions()
    assert len(questions) == 1
    assert attempts["n"] == 3
    assert len(sleeps) == 2 and sleeps[0] < sleeps[1]
    client.close()


def test_retries_exhausted_and_connection_errors() -> None:
    attempts = {"n": 0}

    def unavailable(request: httpx.Request) -> httpx.Response:
        attempts["n"] += 1
        return httpx.Response(503, json={"detail": "down"})

    client = _client(unavailable, max_retries=2)
    with pytest.raises(GaiaRetriesExhausted) as exc_info:
        client.get_questions()
    assert exc_info.value.attempts == 3
    assert attempts["n"] == 3
    client.close()

    def timeout(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=request)

    client = _client(timeout, max_retries=1)
    with pytest.raises(GaiaTimeoutError):
        client.get_questions()
    client.close()

    def connect_error(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    client = _client(connect_error, max_retries=0)
    with pytest.raises(GaiaConnectionError):
        client.get_questions()
    client.close()


def test_422_submit_is_not_retried() -> None:
    attempts = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        attempts["n"] += 1
        return httpx.Response(422, json={"detail": [{"msg": "invalid"}]})

    client = _client(handler)
    with pytest.raises(GaiaValidationError):
        client.submit(SubmissionRequest("alice", "https://huggingface.co/spaces/a/b/tree/main", [AnswerItem("a", "1")]))
    assert attempts["n"] == 1
    client.close()
