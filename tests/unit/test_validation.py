from __future__ import annotations

import json

from atlas.validation import clean_candidate, extract_constraints, make_answer_validator_tool, validate_answer


def test_preserves_case_punctuation_and_decimals() -> None:
    result = validate_answer("What is the acronym and year?", "PhD, 1998")
    assert result.valid
    assert result.normalized_answer == "PhD, 1998"
    assert result.adjustments == ()


def test_only_outer_whitespace_is_removed() -> None:
    result = validate_answer("What is the title?", "  The   Great\tEscape \n")
    assert result.valid
    assert result.normalized_answer == "The Great Escape"
    assert "espacios exteriores eliminados" in result.adjustments


def test_rejects_final_answer_prefix_and_markdown() -> None:
    assert not validate_answer("Q?", "FINAL ANSWER: 42").valid
    assert not validate_answer("Q?", "**42**").valid
    assert not validate_answer("Q?", "```\n42\n```").valid
    assert not validate_answer("Q?", "Here is the answer: 42").valid
    assert not validate_answer("Q?", "   ").valid


def test_comma_separated_list_constraint() -> None:
    question = "List the items as a comma-separated list."
    assert validate_answer(question, "red, green, blue").valid
    result = validate_answer(question, "red green blue")
    assert not result.valid
    assert any("comas" in issue for issue in result.issues)


def test_yes_no_and_decimal_and_lowercase_constraints() -> None:
    assert validate_answer("Answer yes or no.", "Yes").valid
    assert not validate_answer("Answer yes or no.", "Maybe").valid
    assert validate_answer("Give the value rounded to 2 decimal places.", "3.14").valid
    assert not validate_answer("Give the value rounded to 2 decimal places.", "3.1").valid
    assert validate_answer("Answer in lowercase.", "paris").valid
    assert not validate_answer("Answer in lowercase.", "Paris").valid
    assert validate_answer("Give the result as an integer.", "128").valid
    assert not validate_answer("Give the result as an integer.", "128.5").valid


def test_constraint_extraction_is_conservative() -> None:
    constraints = extract_constraints("Who wrote the book?")
    assert not constraints.comma_separated
    assert constraints.decimal_places is None


def test_validator_tool_returns_json() -> None:
    tool = make_answer_validator_tool()
    payload = json.loads(tool.forward("Answer yes or no.", "yes"))
    assert payload["valid"] is True
    assert clean_candidate("  x  ")[0] == "x"
