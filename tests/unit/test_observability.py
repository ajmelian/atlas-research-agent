from __future__ import annotations

import json
from types import SimpleNamespace

from atlas.observability.tracing import RunTracer
from atlas.observability.usage import NO_DATA, estimate_cost, extract_token_usage, format_cost
from atlas.security.redaction import REDACTED, redact_text, redact_value


def test_redact_text_masks_tokens_and_headers() -> None:
    raw = "Authorization: Bearer hf_abcdefghijklmnop api_key=secret123 oc_sk_1234567890"
    redacted = redact_text(raw)
    assert "hf_abcdefghijklmnop" not in redacted
    assert "secret123" not in redacted
    assert "oc_sk_1234567890" not in redacted
    assert REDACTED in redacted
    assert "hf_abcdefghijklmnop" not in redact_text("x hf_abcdefghijklmnop", secrets=["hf_abcdefghijklmnop"])


def test_redact_value_by_key() -> None:
    data = {"api_key": "abc", "nested": {"Authorization": "Bearer xyz", "name": "hf_abcdefghijklmno"}}
    redacted = redact_value(data)
    assert redacted["api_key"] == REDACTED
    assert redacted["nested"]["Authorization"] == REDACTED
    assert redacted["nested"]["name"] == REDACTED


def test_token_usage_and_cost() -> None:
    result = SimpleNamespace(token_usage=SimpleNamespace(input_tokens=1000, output_tokens=500))
    assert extract_token_usage(result) == (1000, 500)
    assert extract_token_usage(SimpleNamespace(token_usage=None)) == (None, None)
    assert estimate_cost(1_000_000, 1_000_000, 0.15, 0.60) == 0.75
    assert estimate_cost(1000, 500, None, None) is None
    assert estimate_cost(None, None, 0.15, 0.60) is None
    assert format_cost(None) == NO_DATA
    assert format_cost(0.5) == "$0.5000"


def test_tracer_persists_redacted_jsonl(tmp_path) -> None:
    path = tmp_path / "trace.jsonl"
    tracer = RunTracer(path, run_id="r1", task_id="t1")
    tracer.record("step", message="Authorization: Bearer hf_abcdefghijklmnop", token="oc_sk_secretvalue")
    lines = path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    entry = json.loads(lines[0])
    assert entry["event"] == "step"
    assert "hf_abcdefghijklmnop" not in json.dumps(entry)
    assert "oc_sk_secretvalue" not in json.dumps(entry)
