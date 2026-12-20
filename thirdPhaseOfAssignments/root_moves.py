"""
Vlera e saktë MiniMax për çdo lëvizje të rrënjës (për vizualizim).
Për secilën lëvizje bëhet kërkim Alpha-Beta me dritare të plotë -> vlera e saktë.
Ruhet në root_moves.json bashkë me tabelat PST për faqen e vlerësimit.
"""
import json
import math

import chess

import evaluation as ev
from main import scenarios
from search import Stats, alphabeta

DEPTH = 4


def root_scores(board, depth):
    out = []
    for m in board.legal_moves:
        san = board.san(m)
        board.push(m)
        st = Stats()
        v, _ = alphabeta(board, depth - 1, 1, -math.inf, math.inf, st, True)
        after = ev.evaluate_breakdown(board)["total"]
        board.pop()
        out.append({"move": san, "uci": m.uci(), "score": int(v), "static_after": after})
    return out


def main():
    data = {"depth": DEPTH, "scenarios": {}, "pst": {}}
    for name, b in scenarios().items():
        data["scenarios"][name] = root_scores(b, DEPTH)
        print(name, sorted(data["scenarios"][name], key=lambda x: x["score"])[:3])
    names = {chess.PAWN: "P", chess.KNIGHT: "N", chess.BISHOP: "B", chess.ROOK: "R", chess.QUEEN: "Q"}
    for pt, n in names.items():
        data["pst"][n] = ev.PST[pt]
    data["pst"]["K_mg"] = ev.KING_MG
    data["pst"]["K_eg"] = ev.KING_EG
    data["piece_values"] = {names.get(k, "K"): v for k, v in ev.PIECE_VALUES.items()}
    with open("root_moves.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)


if __name__ == "__main__":
    main()
