"""
Detyra 3 – Algoritmet e kërkimit

    * MiniMax                      – kërkim i plotë i pemës së lojës
    * Alpha-Beta Pruning           – MiniMax me prerje (i njëjti rend lëvizjesh)
    * Alpha-Beta + Move Ordering   – (shtesë) Alpha-Beta me renditje të lëvizjeve

Konventa: vlerat janë gjithmonë nga këndvështrimi i të BARDHIT.
I bardhi është lojtari MAX, i ziu është lojtari MIN.
"""

import math
import time
from dataclasses import dataclass, field

import chess

from evaluation import MATE_SCORE, PIECE_VALUES, evaluate


@dataclass
class Stats:
    nodes: int = 0          # të gjitha nyjet e vizituara (përfshirë gjethet)
    leaves: int = 0         # nyjet ku u thirr funksioni i vlerësimit
    cutoffs: int = 0        # sa herë u bë prerje alpha/beta


@dataclass
class SearchResult:
    algorithm: str
    depth: int
    side_to_move: str
    best_move: str
    best_move_uci: str
    score: int
    nodes: int
    leaves: int
    cutoffs: int
    time_ms: float
    pv: list = field(default_factory=list)

    def to_dict(self):
        return self.__dict__.copy()


# ---------------------------------------------------------------------------
# Ndihmëse
# ---------------------------------------------------------------------------
def _leaf_or_terminal(board: chess.Board, depth: int, ply: int, stats: Stats):
    """
    Kthen (vlera, True) nëse nyja është gjethe/përfundimtare, përndryshe (None, False).
    Matja kontrollohet në çdo nyje; në gjethe gjenerohen lëvizjet vetëm kur mbreti
    është në shah (përndryshe pozicioni nuk mund të jetë mat).
    """
    if board.is_insufficient_material() or board.halfmove_clock >= 100:
        stats.leaves += 1
        return 0, True

    if depth == 0:
        if board.is_check() and not any(board.generate_legal_moves()):
            stats.leaves += 1
            return _mate_value(board, ply), True
        stats.leaves += 1
        return evaluate(board), True

    return None, False


def _mate_value(board: chess.Board, ply: int) -> int:
    # Lojtari në radhë është mat. Mati më i shpejtë ka vlerë absolute më të madhe.
    return -(MATE_SCORE - ply) if board.turn == chess.WHITE else (MATE_SCORE - ply)


def _no_moves_value(board: chess.Board, ply: int) -> int:
    return _mate_value(board, ply) if board.is_check() else 0   # mat ose pat


# ---------------------------------------------------------------------------
# 1. MiniMax
# ---------------------------------------------------------------------------
def minimax(board: chess.Board, depth: int, ply: int, stats: Stats):
    """Kthen (vlera, principal_variation)."""
    stats.nodes += 1
    value, is_leaf = _leaf_or_terminal(board, depth, ply, stats)
    if is_leaf:
        return value, []

    moves = list(board.legal_moves)
    if not moves:
        stats.leaves += 1
        return _no_moves_value(board, ply), []

    maximizing = board.turn == chess.WHITE
    best_value = -math.inf if maximizing else math.inf
    best_pv = []

    for move in moves:
        board.push(move)
        value, child_pv = minimax(board, depth - 1, ply + 1, stats)
        board.pop()
        if (maximizing and value > best_value) or (not maximizing and value < best_value):
            best_value = value
            best_pv = [move] + child_pv

    return best_value, best_pv


# ---------------------------------------------------------------------------
# 2. Alpha-Beta Pruning
# ---------------------------------------------------------------------------
def alphabeta(board: chess.Board, depth: int, ply: int, alpha: float, beta: float,
              stats: Stats, order_moves: bool = False):
    """
    MiniMax me prerje Alpha-Beta.
      alpha = vlera më e mirë që MAX (i bardhi) e ka të garantuar deri tani
      beta  = vlera më e mirë që MIN (i ziu) e ka të garantuar deri tani
    Kur alpha >= beta, degët e mbetura nuk mund ta ndryshojnë rezultatin -> prehen.
    """
    stats.nodes += 1
    value, is_leaf = _leaf_or_terminal(board, depth, ply, stats)
    if is_leaf:
        return value, []

    moves = list(board.legal_moves)
    if not moves:
        stats.leaves += 1
        return _no_moves_value(board, ply), []
    if order_moves:
        moves = order(board, moves)

    best_pv = []
    if board.turn == chess.WHITE:                       # MAX
        best_value = -math.inf
        for move in moves:
            board.push(move)
            value, child_pv = alphabeta(board, depth - 1, ply + 1, alpha, beta, stats, order_moves)
            board.pop()
            if value > best_value:
                best_value = value
                best_pv = [move] + child_pv
            alpha = max(alpha, best_value)
            if alpha >= beta:
                stats.cutoffs += 1                      # prerje beta
                break
    else:                                               # MIN
        best_value = math.inf
        for move in moves:
            board.push(move)
            value, child_pv = alphabeta(board, depth - 1, ply + 1, alpha, beta, stats, order_moves)
            board.pop()
            if value < best_value:
                best_value = value
                best_pv = [move] + child_pv
            beta = min(beta, best_value)
            if alpha >= beta:
                stats.cutoffs += 1                      # prerje alpha
                break

    return best_value, best_pv


def order(board: chess.Board, moves):
    """Renditja e lëvizjeve: promovimet, kapjet (MVV-LVA), shahet, pastaj të tjerat."""
    def key(m):
        s = 0
        if m.promotion:
            s += 10_000 + PIECE_VALUES[m.promotion]
        if board.is_capture(m):
            victim = board.piece_type_at(m.to_square) or chess.PAWN   # en passant
            attacker = board.piece_type_at(m.from_square)
            s += 1_000 + 10 * PIECE_VALUES[victim] - PIECE_VALUES[attacker] // 10
        if board.gives_check(m):
            s += 500
        return -s
    return sorted(moves, key=key)


# ---------------------------------------------------------------------------
# Ndërfaqja e përbashkët
# ---------------------------------------------------------------------------
ALGORITHMS = {
    "MiniMax": lambda b, d, st: minimax(b, d, 0, st),
    "Alpha-Beta": lambda b, d, st: alphabeta(b, d, 0, -math.inf, math.inf, st, False),
    "Alpha-Beta + Ordering": lambda b, d, st: alphabeta(b, d, 0, -math.inf, math.inf, st, True),
}


def pv_to_san(board: chess.Board, pv):
    b = board.copy()
    out = []
    for i, m in enumerate(pv):
        san = b.san(m)
        if b.turn == chess.WHITE:
            out.append(f"{b.fullmove_number}. {san}")
        else:
            out.append(f"{b.fullmove_number}... {san}" if i == 0 else san)
        b.push(m)
    return out


def search(board: chess.Board, depth: int, algorithm: str) -> SearchResult:
    stats = Stats()
    b = board.copy()
    t0 = time.perf_counter()
    score, pv = ALGORITHMS[algorithm](b, depth, stats)
    elapsed = (time.perf_counter() - t0) * 1000
    best = pv[0] if pv else None
    return SearchResult(
        algorithm=algorithm,
        depth=depth,
        side_to_move="White" if board.turn == chess.WHITE else "Black",
        best_move=board.san(best) if best else "-",
        best_move_uci=best.uci() if best else "-",
        score=int(score),
        nodes=stats.nodes,
        leaves=stats.leaves,
        cutoffs=stats.cutoffs,
        time_ms=round(elapsed, 2),
        pv=pv_to_san(board, pv),
    )
