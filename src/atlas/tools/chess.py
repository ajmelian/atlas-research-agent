"""Chess position analysis tool backed by python-chess and an optional local Stockfish binary."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from smolagents import Tool

from ..config import Settings
from .common import tool_error, tool_ok

_COMMON_STOCKFISH_PATHS = (
    "/usr/games/stockfish",
    "/usr/local/bin/stockfish",
    "/usr/bin/stockfish",
)


def _find_stockfish(settings: Settings) -> str | None:
    candidates: list[str | None] = [settings.stockfish_path, shutil.which("stockfish"), *_COMMON_STOCKFISH_PATHS]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return candidate
    return None


def analyze_chess_position(settings: Settings, fen: str, *, movetime_ms: int = 2000) -> dict[str, Any]:
    """Validate a FEN and return the best move according to Stockfish when available."""

    import chess
    import chess.engine

    board = chess.Board(fen.strip())
    if not board.is_valid():
        raise ValueError(f"FEN inválido: {board.status()}")
    legal = [board.san(move) for move in board.legal_moves]
    result: dict[str, Any] = {
        "fen": board.fen(),
        "side_to_move": "white" if board.turn == chess.WHITE else "black",
        "legal_moves_count": len(legal),
        "legal_moves": legal,
        "is_check": board.is_check(),
        "is_checkmate": board.is_checkmate(),
    }
    engine_path = _find_stockfish(settings)
    if engine_path is None:
        result["engine"] = None
        result["note"] = (
            "No Stockfish binary configured (set ATLAS_STOCKFISH_PATH); only legality information available"
        )
        return result
    limit = chess.engine.Limit(time=max(0.2, min(movetime_ms, 10000) / 1000.0))
    engine = chess.engine.SimpleEngine.popen_uci([engine_path])
    try:
        analysis = engine.analyse(board, limit)
        info = analysis[0] if isinstance(analysis, list) else analysis
        pv = list(info.get("pv") or [])
        if pv:
            best_move = pv[0]
            result["best_move_uci"] = best_move.uci()
            result["best_move_san"] = board.san(best_move)
            san_pv: list[str] = []
            pv_board = board.copy()
            for move in pv[:6]:
                if move not in pv_board.legal_moves:
                    break
                san_pv.append(pv_board.san(move))
                pv_board.push(move)
            result["principal_variation"] = san_pv
        score = info.get("score")
        if score is not None:
            pov = score.pov(board.turn)
            if pov.is_mate():
                result["score_mate_in"] = pov.mate()
            else:
                result["score_cp"] = pov.score()
        result["engine"] = "stockfish"
    finally:
        engine.quit()
    return result


class ChessAnalyzerTool(Tool):
    name = "chess_analyze"
    description = (
        "Analyze a chess position given as FEN. Validates legality with python-chess and, when a Stockfish engine is "
        "available, returns the best move in algebraic (SAN) and UCI notation with evaluation and principal "
        "variation. Use this after reading a chess diagram carefully and respecting its printed file/rank coordinates "
        "and orientation."
    )
    inputs = {
        "fen": {"type": "string", "description": "FEN string of the position, including side to move."},
    }
    output_type = "string"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        super().__init__()

    def forward(self, fen: str) -> str:
        try:
            result = analyze_chess_position(self.settings, fen)
            return tool_ok(result)
        except Exception as exc:
            return tool_error(exc, error_type="chess_error")
