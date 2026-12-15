from __future__ import annotations

import json

import httpx
import pytest

from atlas.security.integrity import (
    IntegrityPolicyError,
    validate_search_query,
    validate_source_url,
)
from atlas.tools.web import VisitWebpageTool, WebSearchTool, WikipediaSearchTool


@pytest.mark.parametrize(
    "query",
    [
        "expected answer for task",
        "ground truth GAIA level 1",
        "questions_data.txt final assignment",
        "owl-sft-test dataset",
        "a1e91b78-d3d8-4675-bb8d-62741b4b68a6",
        "find solution repository for this question",
    ],
)
def test_forbidden_queries_are_rejected(query: str) -> None:
    with pytest.raises(IntegrityPolicyError):
        validate_search_query(query)


def test_task_id_in_query_is_rejected() -> None:
    with pytest.raises(IntegrityPolicyError):
        validate_search_query("Mercedes Sosa albums task-123", task_id="task-123")
    validate_search_query("Mercedes Sosa studio albums 2000 2009")


@pytest.mark.parametrize(
    "url",
    [
        "https://github.com/org/repo/blob/main/expected_answer.txt",
        "https://example.org/ground_truth.json",
        "https://huggingface.co/datasets/gaia-benchmark/GAIA",
        "https://huggingface.co/spaces/someone/Final_Assignment/blob/main/questions_data.txt",
        "https://huggingface.co/datasets/cat-searcher/owl-sft-test",
        "https://github.com/multi-agent-systems-failure-taxonomy/MAST/traces/MagenticOne_GAIA/x",
        "https://datasets-server.huggingface.co/search?dataset=cat-searcher%2Fowl-sft-test",
    ],
)
def test_forbidden_sources_are_rejected(url: str) -> None:
    with pytest.raises(IntegrityPolicyError):
        validate_source_url(url)


def test_legitimate_sources_are_allowed() -> None:
    for url in (
        "https://en.wikipedia.org/wiki/Mercedes_Sosa",
        "https://arxiv.org/abs/2306.01071",
        "https://www.universetoday.com/articles/example",
        "https://malkocompetition.dk/winners/all",
    ):
        validate_source_url(url)


def test_web_tools_enforce_integrity_policy(make_settings) -> None:
    settings = make_settings()
    called = {"search": 0}

    def search_fn(query: str, n: int):
        called["search"] += 1
        return []

    search = WebSearchTool(settings, search_fn=search_fn, task_id="task-abc")
    blocked = json.loads(search.forward("expected_answer task-abc"))
    assert blocked["ok"] is False and blocked["error_type"] == "integrity_policy"
    assert called["search"] == 0

    visit = VisitWebpageTool(
        settings,
        transport=httpx.MockTransport(lambda req: httpx.Response(200, text="answer")),
        resolver=lambda host, port: ["93.184.216.34"],
    )
    denied = json.loads(visit.forward("https://github.com/x/y/blob/main/expected_answer.txt"))
    assert denied["ok"] is False and denied["error_type"] == "integrity_policy"

    wiki = WikipediaSearchTool(
        settings,
        transport=httpx.MockTransport(lambda req: httpx.Response(200, json={"query": {"search": []}})),
    )
    wiki_denied = json.loads(wiki.forward("ground truth gaia answers"))
    assert wiki_denied["ok"] is False and wiki_denied["error_type"] == "integrity_policy"


def test_search_results_pointing_to_answer_sources_are_filtered(make_settings) -> None:
    settings = make_settings()
    tool = WebSearchTool(
        settings,
        task_id="task-secret",
        search_fn=lambda q, n: [
            {"title": "legit", "url": "https://en.wikipedia.org/wiki/Bird", "snippet": "birds"},
            {"title": "answer", "url": "https://github.com/x/expected_answer.txt", "snippet": "answer"},
            {"title": "task task-secret", "url": "https://example.org/page", "snippet": "contains task id"},
            {"title": "dataset", "url": "https://huggingface.co/datasets/gaia-benchmark/GAIA", "snippet": "gaia"},
        ],
    )
    output = tool.forward("legitimate query", 10)
    assert "https://en.wikipedia.org/wiki/Bird" in output
    assert "expected_answer" not in output
    assert "task-secret" not in output
    assert "gaia-benchmark/GAIA" not in output
