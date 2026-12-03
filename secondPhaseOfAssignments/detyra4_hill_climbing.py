"""
Detyra 4 - Torso Decompositions me HILL CLIMBING
================================================

Përdorimi:
    python detyra4_hill_climbing.py                     # easy, 60 s
    python detyra4_hill_climbing.py medium --time 120
"""

import argparse
import heapq
import random
import time

from detyra4_torso_common import (Archive, base_args, evaluate, problem_name,
                          read_graph, report_and_save, resolve_graph)


def min_degree_order(n, adj):
    """Zgjidhja fillestare greedy: elimino nyjen me shkallë minimale
    në grafin aktual (me brinjët fill-in)."""
    nb = [0] * n
    for v in range(n):
        for w in adj[v]:
            nb[v] |= 1 << w
    alive = (1 << n) - 1
    deg = [nb[v].bit_count() for v in range(n)]
    heap = [(deg[v], v) for v in range(n)]
    heapq.heapify(heap)
    done = [False] * n
    order = []
    while heap:
        d, v = heapq.heappop(heap)
        if done[v] or d != deg[v]:
            continue
        done[v] = True
        order.append(v)
        alive &= ~(1 << v)
        N = nb[v] & alive
        h = N
        while h:
            low = h & -h
            w = low.bit_length() - 1
            nb[w] = (nb[w] | N) & ~low & alive
            deg[w] = nb[w].bit_count()
            heapq.heappush(heap, (deg[w], w))
            h ^= low
    return order


def neighbour(order, rnd):
    """Një lëvizje e vogël: insertion ose swap."""
    n = len(order)
    new = list(order)
    i = rnd.randrange(n)
    j = min(n - 1, max(0, i + rnd.randint(-30, 30)))
    if rnd.random() < 0.6:
        new.insert(j, new.pop(i))
    else:
        new[i], new[j] = new[j], new[i]
    return new


def perturb(order, rnd, k):
    new = list(order)
    for _ in range(k):
        i, j = rnd.randrange(len(new)), rnd.randrange(len(new))
        new[i], new[j] = new[j], new[i]
    return new


def hill_climbing(start, adj, archive, rnd, deadline, patience=1500, max_restarts=3):
    """Ndalet vetë kur pas `max_restarts` rifillimeve radhazi zgjidhja më e mirë
    nuk përmirësohet më (konvergjencë), ose kur kalon `deadline` (nëse jepet)."""
    cur = list(start)
    W, cur_hv = evaluate(cur, adj)
    archive.update(cur, W)
    best, best_hv = cur, cur_hv
    stuck = iters = restarts = 0
    restarts_since_best = 0
    last_print = time.time()

    while time.time() < deadline and restarts_since_best < max_restarts:
        cand = neighbour(cur, rnd)
        W, hv = evaluate(cand, adj)
        archive.update(cand, W)
        iters += 1
        if hv >= cur_hv:                      # pranojmë vetëm jo-përkeqësim
            stuck = 0 if hv > cur_hv else stuck + 1
            cur, cur_hv = cand, hv
            if hv > best_hv + 1e-7:
                best, best_hv = cand, hv
                restarts_since_best = 0
        else:
            stuck += 1
        if stuck >= patience:                 # ngecëm në maksimum lokal -> rifillo
            restarts += 1
            restarts_since_best += 1
            cur = perturb(best, rnd, k=10)
            _, cur_hv = evaluate(cur, adj)
            stuck = 0
        if time.time() - last_print > 5:
            print(f"  iter {iters:6d}  HV aktual={cur_hv:.5f}  HV më i mirë={best_hv:.5f}  rifillime={restarts}")
            last_print = time.time()
    return best, best_hv, iters, restarts


def main():
    ap = base_args(argparse.ArgumentParser(description="Torso me Hill Climbing"))
    ap.add_argument("--init", choices=["greedy", "random"], default="greedy")
    ap.add_argument("--patience", type=int, default=1500,
                    help="hapa pa përmirësim para një rifillimi")
    ap.add_argument("--max-restarts", type=int, default=3,
                    help="ndalo pas kaq rifillimeve radhazi pa përmirësim")
    args = ap.parse_args()
    problem = problem_name(args)

    rnd = random.Random(args.seed)
    n, adj = read_graph(resolve_graph(args.graph))
    print(f"Grafi: n={n}, m={sum(map(len, adj)) // 2}")
    t_start = time.time()
    archive = Archive(n)

    if args.init == "greedy":
        start = min_degree_order(n, adj)
    else:
        start = list(range(n))
        rnd.shuffle(start)
    _, hv0 = evaluate(start, adj)
    print(f"Zgjidhja fillestare ({args.init}): HV={hv0:.5f}")

    deadline = t_start + args.time if args.time else float("inf")
    best, best_hv, iters, restarts = hill_climbing(start, adj, archive, rnd, deadline,
                                                   args.patience, args.max_restarts)
    elapsed = time.time() - t_start
    reason = "kufiri i kohës" if time.time() >= deadline else "konvergjoi (s'ka më përmirësim)"
    print(f"Hill Climbing: {iters} iteracione, {restarts} rifillime, "
          f"HV {hv0:.5f} -> {best_hv:.5f}  (arkivi: {archive.hv():.5f})")
    print(f"U ndal sepse: {reason}.  Koha e ekzekutimit: {elapsed:.1f} s ({elapsed / 60:.1f} min)")

    report_and_save(archive, adj, problem,
                    args.out or f"submission_hc_{problem}.json", t_start)


if __name__ == "__main__":
    main()
