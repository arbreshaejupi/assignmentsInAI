"""
Detyra 3 – Teoria e Lojërave: MiniMax me Alpha-Beta Pruning

Ekzekutimi:
    pip install chess
    python main.py              # thellësitë 1..4
    python main.py --max-depth 5

Rezultatet printohen në terminal dhe ruhen në results.json.
"""

import argparse
import json
import platform

import chess

from evaluation import evaluate_breakdown
from search import ALGORITHMS, search

START_FEN = "8/5pk1/6p1/3q4/3P4/5Q2/5PK1/8 w - - 0 1"


def scenarios():
    white = chess.Board(START_FEN)
    black = chess.Board(START_FEN)
    black.turn = chess.BLACK
    return {"White to Move": white, "Black to Move": black}


def print_table(name, rows):
    print(f"\n=== {name} ===")
    print(f"{'Depth':>5} | {'Algorithm':<22} | {'Nodes':>10} | {'Time (ms)':>11} | "
          f"{'Best':>6} | {'Score':>6} | PV")
    print("-" * 110)
    for r in rows:
        print(f"{r['depth']:>5} | {r['algorithm']:<22} | {r['nodes']:>10,} | "
              f"{r['time_ms']:>11,.1f} | {r['best_move']:>6} | {r['score']:>6} | "
              f"{' '.join(r['pv'])}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-depth", type=int, default=4)
    ap.add_argument("--out", default="results.json")
    args = ap.parse_args()

    output = {
        "fen": START_FEN,
        "python": platform.python_version(),
        "machine": platform.machine(),
        "scenarios": {},
    }

    for name, board in scenarios().items():
        print(f"\n{board}\nFEN: {board.fen()}")
        rows = []
        for depth in range(1, args.max_depth + 1):
            for algo in ALGORITHMS:
                r = search(board, depth, algo).to_dict()
                rows.append(r)
                print(f"  [{name}] depth {depth} {algo:<22} -> {r['best_move']:>6} "
                      f"score {r['score']:>6}  nodes {r['nodes']:>9,}  {r['time_ms']:>10,.1f} ms",
                      flush=True)

            # Verifikim: Alpha-Beta duhet të japë të njëjtin rezultat si MiniMax
            mm = next(x for x in rows if x["depth"] == depth and x["algorithm"] == "MiniMax")
            ab = next(x for x in rows if x["depth"] == depth and x["algorithm"] == "Alpha-Beta")
            assert mm["score"] == ab["score"], "Alpha-Beta ndryshoi vlerën!"
            assert mm["best_move"] == ab["best_move"], "Alpha-Beta ndryshoi lëvizjen!"

        print_table(name, rows)
        output["scenarios"][name] = {
            "fen": board.fen(),
            "evaluation": evaluate_breakdown(board),
            "results": rows,
        }

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    print(f"\nRezultatet u ruajtën në {args.out}")


if __name__ == "__main__":
    main()
