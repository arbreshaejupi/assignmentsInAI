"""
Detyra 3 – Evaluation Function (Funksioni i vlerësimit)

Vlerëson një pozicion shahu dhe kthen një numër në centipawns (1 ushtar = 100)
gjithmonë nga këndvështrimi i të BARDHIT:
    > 0  -> pozicioni favorizon të bardhin
    < 0  -> pozicioni favorizon të ziun

Elementet që merren parasysh (siç kërkohet në detyrë):
    1. Vlera materiale e figurave
    2. Pozicioni i figurave në tabelë (Piece-Square Tables)
    3. Siguria e mbretit
    4. Avantazhi pozicional (lëvizshmëria, ushtarët e lirë, struktura e ushtarëve)
"""

import chess

# ---------------------------------------------------------------------------
# 1. Vlera materiale
# ---------------------------------------------------------------------------
PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 0,
}

# ---------------------------------------------------------------------------
# 2. Piece-Square Tables (nga këndvështrimi i të bardhit, a1 = indeksi 0).
#    Tabelat shkruhen vizualisht me rreshtin e 8-të lart, prandaj i kthejmë.
# ---------------------------------------------------------------------------
def _flip_visual(table):
    """Tabelat janë shkruar me rankun 8 në krye; i kthejmë në rendin a1..h8."""
    rows = [table[i * 8:(i + 1) * 8] for i in range(8)]
    return [v for row in reversed(rows) for v in row]


PST = {
    chess.PAWN: _flip_visual([
         0,   0,   0,   0,   0,   0,   0,   0,
        50,  50,  50,  50,  50,  50,  50,  50,
        10,  10,  20,  30,  30,  20,  10,  10,
         5,   5,  10,  25,  25,  10,   5,   5,
         0,   0,   0,  20,  20,   0,   0,   0,
         5,  -5, -10,   0,   0, -10,  -5,   5,
         5,  10,  10, -20, -20,  10,  10,   5,
         0,   0,   0,   0,   0,   0,   0,   0,
    ]),
    chess.KNIGHT: _flip_visual([
        -50, -40, -30, -30, -30, -30, -40, -50,
        -40, -20,   0,   0,   0,   0, -20, -40,
        -30,   0,  10,  15,  15,  10,   0, -30,
        -30,   5,  15,  20,  20,  15,   5, -30,
        -30,   0,  15,  20,  20,  15,   0, -30,
        -30,   5,  10,  15,  15,  10,   5, -30,
        -40, -20,   0,   5,   5,   0, -20, -40,
        -50, -40, -30, -30, -30, -30, -40, -50,
    ]),
    chess.BISHOP: _flip_visual([
        -20, -10, -10, -10, -10, -10, -10, -20,
        -10,   0,   0,   0,   0,   0,   0, -10,
        -10,   0,   5,  10,  10,   5,   0, -10,
        -10,   5,   5,  10,  10,   5,   5, -10,
        -10,   0,  10,  10,  10,  10,   0, -10,
        -10,  10,  10,  10,  10,  10,  10, -10,
        -10,   5,   0,   0,   0,   0,   5, -10,
        -20, -10, -10, -10, -10, -10, -10, -20,
    ]),
    chess.ROOK: _flip_visual([
         0,   0,   0,   0,   0,   0,   0,   0,
         5,  10,  10,  10,  10,  10,  10,   5,
        -5,   0,   0,   0,   0,   0,   0,  -5,
        -5,   0,   0,   0,   0,   0,   0,  -5,
        -5,   0,   0,   0,   0,   0,   0,  -5,
        -5,   0,   0,   0,   0,   0,   0,  -5,
        -5,   0,   0,   0,   0,   0,   0,  -5,
         0,   0,   0,   5,   5,   0,   0,   0,
    ]),
    chess.QUEEN: _flip_visual([
        -20, -10, -10,  -5,  -5, -10, -10, -20,
        -10,   0,   0,   0,   0,   0,   0, -10,
        -10,   0,   5,   5,   5,   5,   0, -10,
         -5,   0,   5,   5,   5,   5,   0,  -5,
          0,   0,   5,   5,   5,   5,   0,  -5,
        -10,   5,   5,   5,   5,   5,   0, -10,
        -10,   0,   5,   0,   0,   0,   0, -10,
        -20, -10, -10,  -5,  -5, -10, -10, -20,
    ]),
}

# Mbreti ka dy tabela: në mesloje fshihet, në fundlojë centralizohet.
KING_MG = _flip_visual([
    -30, -40, -40, -50, -50, -40, -40, -30,
    -30, -40, -40, -50, -50, -40, -40, -30,
    -30, -40, -40, -50, -50, -40, -40, -30,
    -30, -40, -40, -50, -50, -40, -40, -30,
    -20, -30, -30, -40, -40, -30, -30, -20,
    -10, -20, -20, -20, -20, -20, -20, -10,
     20,  20,   0,   0,   0,   0,  20,  20,
     20,  30,  10,   0,   0,  10,  30,  20,
])
KING_EG = _flip_visual([
    -50, -40, -30, -20, -20, -30, -40, -50,
    -30, -20, -10,   0,   0, -10, -20, -30,
    -30, -10,  20,  30,  30,  20, -10, -30,
    -30, -10,  30,  40,  40,  30, -10, -30,
    -30, -10,  30,  40,  40,  30, -10, -30,
    -30, -10,  20,  30,  30,  20, -10, -30,
    -30, -30,   0,   0,   0,   0, -30, -30,
    -50, -30, -30, -30, -30, -30, -30, -50,
])

# Faza e lojës: 24 = mesloje e plotë, 0 = vetëm mbretër + ushtarë.
PHASE_WEIGHTS = {chess.KNIGHT: 1, chess.BISHOP: 1, chess.ROOK: 2, chess.QUEEN: 4}
MAX_PHASE = 24

# Bonuset pozicionale
MOBILITY_WEIGHT = {chess.KNIGHT: 4, chess.BISHOP: 4, chess.ROOK: 2, chess.QUEEN: 1}
PASSED_PAWN_BONUS = [0, 10, 15, 25, 40, 60, 90, 0]   # sipas rankut relativ (0..7)
DOUBLED_PAWN_PENALTY = 15
ISOLATED_PAWN_PENALTY = 12

MATE_SCORE = 100_000


def game_phase(board: chess.Board) -> int:
    phase = 0
    for pt, w in PHASE_WEIGHTS.items():
        phase += w * (len(board.pieces(pt, chess.WHITE)) + len(board.pieces(pt, chess.BLACK)))
    return min(phase, MAX_PHASE)


def _pst_square(square: int, color: bool) -> int:
    """Tabelat janë për të bardhin; për të ziun pasqyrojmë katrorin vertikalisht."""
    return square if color == chess.WHITE else chess.square_mirror(square)


# ---------------------------------------------------------------------------
# 3. Siguria e mbretit
# ---------------------------------------------------------------------------
def king_safety(board: chess.Board, color: bool, phase: int) -> int:
    """
    Vlerë pozitive = mbreti i sigurt, negative = mbreti i rrezikuar.
      * mburoja e ushtarëve (ushtarët e vet përpara mbretit)
      * sulmet e kundërshtarit në zonën rreth mbretit
      * kollonat e hapura pranë mbretit
      * shahu aktual
    Pesha e këtyre faktorëve rritet kur kundërshtari ka ende mbretëreshë.
    """
    king_sq = board.king(color)
    if king_sq is None:
        return 0
    enemy = not color
    score = 0
    kf, kr = chess.square_file(king_sq), chess.square_rank(king_sq)
    forward = 1 if color == chess.WHITE else -1

    # Mburoja e ushtarëve (1 dhe 2 ranqe përpara, kollonat f-1..f+1)
    own_pawns = board.pieces(chess.PAWN, color)
    shield = 0
    for df in (-1, 0, 1):
        f = kf + df
        if not 0 <= f <= 7:
            continue
        for dist, bonus in ((1, 12), (2, 6)):
            r = kr + forward * dist
            if 0 <= r <= 7 and chess.square(f, r) in own_pawns:
                shield += bonus
                break
        else:
            shield -= 8                       # asnjë ushtar mbrojtës në këtë kollonë
    score += shield

    # Kollonat e hapura (pa asnjë ushtar) pranë mbretit
    all_pawns = own_pawns | board.pieces(chess.PAWN, enemy)
    for df in (-1, 0, 1):
        f = kf + df
        if 0 <= f <= 7 and not (all_pawns & chess.BB_FILES[f]):
            score -= 10

    # Sulmet e kundërshtarit në zonën e mbretit (8 katrorët përreth + vetë katrori)
    zone = chess.SquareSet(chess.BB_KING_ATTACKS[king_sq]) | chess.SquareSet.from_square(king_sq)
    attack_units = 0
    for sq in zone:
        for attacker in board.attackers(enemy, sq):
            pt = board.piece_type_at(attacker)
            attack_units += {chess.QUEEN: 4, chess.ROOK: 3, chess.BISHOP: 2,
                             chess.KNIGHT: 2, chess.PAWN: 1}.get(pt, 0)
    score -= 3 * attack_units

    # Afërsia e mbretëreshës kundërshtare (distanca Chebyshev)
    for q in board.pieces(chess.QUEEN, enemy):
        dist = chess.square_distance(q, king_sq)
        score -= max(0, 5 - dist) * 6

    if board.is_check() and board.turn == color:
        score -= 20

    # Siguria ka më shumë rëndësi kur ka ende figura të rënda në tabelë
    enemy_has_queen = bool(board.pieces(chess.QUEEN, enemy))
    weight = 1.0 if enemy_has_queen else 0.4
    weight *= 0.5 + 0.5 * phase / MAX_PHASE
    return int(score * weight)


# ---------------------------------------------------------------------------
# 4. Avantazhi pozicional
# ---------------------------------------------------------------------------
def mobility(board: chess.Board, color: bool) -> int:
    own = board.occupied_co[color]
    total = 0
    for pt, w in MOBILITY_WEIGHT.items():
        for sq in board.pieces(pt, color):
            total += w * chess.popcount(board.attacks_mask(sq) & ~own)
    return total


def pawn_structure(board: chess.Board, color: bool) -> int:
    own = board.pieces(chess.PAWN, color)
    enemy = board.pieces(chess.PAWN, not color)
    score = 0
    for f in range(8):
        n = chess.popcount(int(own) & chess.BB_FILES[f])
        if n > 1:
            score -= DOUBLED_PAWN_PENALTY * (n - 1)
    for sq in own:
        f, r = chess.square_file(sq), chess.square_rank(sq)
        # i izoluar
        neigh = 0
        if f > 0:
            neigh |= chess.BB_FILES[f - 1]
        if f < 7:
            neigh |= chess.BB_FILES[f + 1]
        if not (int(own) & neigh):
            score -= ISOLATED_PAWN_PENALTY
        # i lirë (passed): asnjë ushtar kundërshtar përpara në kollonat f-1..f+1
        files = chess.BB_FILES[f] | neigh
        if color == chess.WHITE:
            ahead = files & ~((1 << (8 * (r + 1))) - 1)
            rel = r
        else:
            ahead = files & ((1 << (8 * r)) - 1)
            rel = 7 - r
        if not (int(enemy) & ahead):
            score += PASSED_PAWN_BONUS[rel]
    return score


# ---------------------------------------------------------------------------
# Funksioni kryesor
# ---------------------------------------------------------------------------
def evaluate_breakdown(board: chess.Board) -> dict:
    """Kthen të gjitha komponentet veç e veç (për raportim/vizualizim)."""
    phase = game_phase(board)
    comp = {}
    for color, name in ((chess.WHITE, "white"), (chess.BLACK, "black")):
        material = 0
        pst = 0
        for pt in (chess.PAWN, chess.KNIGHT, chess.BISHOP, chess.ROOK, chess.QUEEN):
            for sq in board.pieces(pt, color):
                material += PIECE_VALUES[pt]
                pst += PST[pt][_pst_square(sq, color)]
        ksq = board.king(color)
        if ksq is not None:
            s = _pst_square(ksq, color)
            pst += (KING_MG[s] * phase + KING_EG[s] * (MAX_PHASE - phase)) // MAX_PHASE
        comp[name] = {
            "material": material,
            "position": pst,
            "king_safety": king_safety(board, color, phase),
            "mobility": mobility(board, color),
            "pawn_structure": pawn_structure(board, color),
        }
    tempo = 10 if board.turn == chess.WHITE else -10
    total = sum(comp["white"].values()) - sum(comp["black"].values()) + tempo
    comp["phase"] = phase
    comp["tempo"] = tempo
    comp["total"] = total
    return comp


def evaluate(board: chess.Board) -> int:
    """Vlerësimi statik në centipawns nga këndvështrimi i të bardhit."""
    return evaluate_breakdown(board)["total"]


def terminal_score(board: chess.Board, ply: int):
    """
    Nëse pozicioni është përfundimtar kthen vlerën, përndryshe None.
    Matet me ply që mati më i shpejtë të preferohet.
    """
    if board.is_checkmate():
        return -(MATE_SCORE - ply) if board.turn == chess.WHITE else (MATE_SCORE - ply)
    if board.is_stalemate() or board.is_insufficient_material() or board.halfmove_clock >= 100:
        return 0
    return None
