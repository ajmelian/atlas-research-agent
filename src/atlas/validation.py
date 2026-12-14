"""Conservative answer validation compatible with Exact Match evaluation."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass

_FORBIDDEN_PREFIXES = ("final answer", "answer:", "the answer is", "respuesta:", "la respuesta es")
_EXPLANATION_MARKERS = ("\n\n", "here is", "here's", "therefore, the answer", "explanation:")


@dataclass(frozen=True)
class Constraints:
    requires_list: bool = False
    comma_separated: bool = False
    ordered: bool = False
    decimal_places: int | None = None
    yes_no: bool = False
    integer: bool = False
    lowercase: bool = False


@dataclass(frozen=True)
class ValidationResult:
    valid: bool
    issues: tuple[str, ...]
    constraints: Constraints
    original: str
    normalized_answer: str
    adjustments: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "valid": self.valid,
            "issues": list(self.issues),
            "constraints": asdict(self.constraints),
            "original": self.original,
            "normalized_answer": self.normalized_answer,
            "adjustments": list(self.adjustments),
        }


def extract_constraints(question: str) -> Constraints:
    """Detect explicit formatting constraints conservatively."""

    q = question.lower()
    comma = (
        ("comma-separated" in q)
        or ("comma separated" in q)
        or ("separated by commas" in q)
        or ("separated by a comma" in q)
    )
    ordered = any(
        marker in q
        for marker in (
            "in order",
            "ordered",
            "in chronological order",
            "chronological order",
            "clockwise order",
            "alphabetical order",
            "from oldest to newest",
            "from newest to oldest",
            "in increasing order",
            "in decreasing order",
        )
    )
    requires_list = comma or any(
        marker in q for marker in ("list the", "list all", "list of", "give the items as a", "enumerate")
    )
    decimal_places: int | None = None
    match = re.search(r"(\d+)\s+decimal\s+places?", q)
    if match:
        decimal_places = int(match.group(1))
    else:
        match = re.search(r"(?:rounded|round)\s+to\s+(\d+)\s+decimal", q)
        if match:
            decimal_places = int(match.group(1))
    yes_no = any(
        marker in q for marker in ("yes or no", "answer yes or no", "answer with yes or no", "reply yes or no")
    )
    integer = any(marker in q for marker in ("whole number", "as an integer", "give the integer"))
    lowercase = any(marker in q for marker in ("lowercase", "lower case", "all lowercase", "in lowercase"))
    return Constraints(
        requires_list=requires_list,
        comma_separated=comma,
        ordered=ordered,
        decimal_places=decimal_places,
        yes_no=yes_no,
        integer=integer,
        lowercase=lowercase,
    )


def clean_candidate(raw: str) -> tuple[str, tuple[str, ...]]:
    """Apply only minimal whitespace cleanup; never change case or punctuation."""

    if not isinstance(raw, str):
        return "", ("la salida del agente no es una cadena",)
    stripped = raw.strip()
    collapsed = re.sub(r"[\t\r\n ]+", " ", stripped)
    adjustments: list[str] = []
    if stripped != raw:
        adjustments.append("espacios exteriores eliminados")
    if collapsed != stripped:
        adjustments.append("espacios interiores redundantes normalizados")
    return collapsed, tuple(adjustments)


def validate_answer(question: str, answer: str) -> ValidationResult:
    constraints = extract_constraints(question)
    original = answer if isinstance(answer, str) else str(answer)
    normalized, adjustments = clean_candidate(original)
    issues: list[str] = []

    if not normalized:
        issues.append("la respuesta está vacía")
        return ValidationResult(False, tuple(issues), constraints, original, normalized, adjustments)

    lowered = normalized.lower()
    if lowered.startswith("final answer"):
        issues.append("la respuesta contiene el prefijo prohibido FINAL ANSWER")
    for prefix in _FORBIDDEN_PREFIXES[1:]:
        if lowered.startswith(prefix):
            issues.append("la respuesta contiene texto introductorio")
            break
    if "```" in normalized or "**" in normalized or normalized.startswith("#"):
        issues.append("la respuesta contiene formato Markdown")
    if any(marker in lowered for marker in _EXPLANATION_MARKERS):
        issues.append("la respuesta contiene una explicación o texto adicional")

    if constraints.yes_no and lowered not in {"yes", "no"}:
        issues.append("la pregunta exige responder yes o no")
    if constraints.lowercase and normalized != lowered:
        issues.append("la pregunta exige minúsculas")
    if constraints.decimal_places is not None:
        pattern = rf"^[+-]?\d+\.\d{{{constraints.decimal_places}}}$"
        if constraints.decimal_places == 0:
            pattern = r"^[+-]?\d+$"
        if not re.match(pattern, normalized):
            issues.append(f"la respuesta debe tener exactamente {constraints.decimal_places} decimales")
    elif constraints.integer and not re.match(r"^[+-]?\d+$", normalized):
        issues.append("la respuesta debe ser un número entero")
    if constraints.comma_separated:
        parts = [part.strip() for part in normalized.split(",")]
        if len(parts) < 2 or any(not part for part in parts):
            issues.append("la respuesta debe ser una lista separada por comas")
    elif (
        constraints.requires_list
        and "," not in normalized
        and ";" not in normalized
        and not re.search(r"\band\b", lowered)
    ):
        # Only flag clearly non-list answers; list separators can be commas, semicolons or prose.
        if len(normalized.split()) > 12:
            issues.append("la pregunta pide una lista y la respuesta no parece una lista")

    return ValidationResult(
        valid=not issues,
        issues=tuple(issues),
        constraints=constraints,
        original=original,
        normalized_answer=normalized,
        adjustments=adjustments,
    )


def make_answer_validator_tool() -> object:
    """Build the smolagents Tool wrapper lazily so validation stays importable without smolagents."""

    from smolagents import Tool

    class AnswerValidatorTool(Tool):
        name = "validate_answer"
        description = (
            "Validate a candidate final answer against the formatting constraints explicitly requested in the "
            "question (lists, separators, decimals, yes/no, lowercase, Markdown, explanations, FINAL ANSWER prefix). "
            "It never changes valid answers and returns JSON with valid, issues, normalized_answer and adjustments. "
            "The normalized_answer only strips outer whitespace and collapses redundant whitespace."
        )
        inputs = {
            "question": {"type": "string", "description": "The original question text."},
            "answer": {"type": "string", "description": "The candidate final answer to validate."},
        }
        output_type = "string"

        def forward(self, question: str, answer: str) -> str:
            return json.dumps(validate_answer(question, answer).to_dict(), ensure_ascii=False)

    return AnswerValidatorTool()
