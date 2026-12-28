"""Fail loudly if an episode shows an illegal move or a puzzle with no unique solution.

    python3 check.py            # check every episode
    python3 check.py some_id    # check one
"""
import sys

import chess

from episodes import EPISODES


def forces_mate(board, n):
    """True if the side that has just moved forces mate with n-1 further moves."""
    if board.is_checkmate():
        return True
    if n == 1 or board.is_game_over():
        return False
    for reply in list(board.legal_moves):
        board.push(reply)
        ok = any(_try(board, m, n - 1) for m in list(board.legal_moves))
        board.pop()
        if not ok:
            return False
    return True


def _try(board, move, n):
    board.push(move)
    ok = forces_mate(board, n)
    board.pop()
    return ok


for ep in EPISODES:
    if sys.argv[1:] and ep["id"] not in sys.argv[1:]:
        continue
    if "setup" in ep:
        board = chess.Board()
        for san in ep["setup"].split():
            board.push_san(san)
    elif "start_fen" in ep:
        board = chess.Board(ep["start_fen"])
        assert board.is_valid(), f"{ep['id']}: impossible position"
    else:
        continue
    start = board.copy()
    moves = [s["move"] for s in ep["steps"] if "move" in s]
    for san in moves:
        board.push_san(san)
    if "mate_in" in ep:
        n = ep["mate_in"]
        keys = [m for m in start.legal_moves if _try(start, m, n)]
        assert keys == [start.parse_san(moves[0])], f"{ep['id']}: solutions {[start.san(m) for m in keys]}"
        assert board.is_checkmate(), f"{ep['id']}: line does not end in mate"
    print("ok", ep["id"])
