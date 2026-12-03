"""
Detyra 4 - Torso Decompositions me algoritëm NEUROEVOLUTIV
==========================================================

Përdorimi:
    python detyra4_neuroevolution.py                    # easy, 60 s
    python detyra4_neuroevolution.py medium --time 180 --pop 16
"""

import argparse
import heapq
import math
import random
import time

from detyra4_torso_common import (Archive, base_args, evaluate, problem_name,
                          read_graph, report_and_save, resolve_graph)

N_IN, N_HID = 4, 6
N_WEIGHTS = N_IN * N_HID + N_HID + N_HID + 1          # 37 pesha


# ---------------------------------------------------------------------------
# Rrjeti neuronal (pa numpy)
# ---------------------------------------------------------------------------
class MLP:
    def __init__(self, w):
        k = 0
        self.W1 = [w[k + i * N_IN: k + (i + 1) * N_IN] for i in range(N_HID)]
        k += N_IN * N_HID
        self.b1 = w[k:k + N_HID]
        k += N_HID
        self.W2 = w[k:k + N_HID]
        k += N_HID
        self.b2 = w[k]

    def __call__(self, x):
        out = self.b2
        for i in range(N_HID):
            row = self.W1[i]
            s = self.b1[i] + row[0] * x[0] + row[1] * x[1] + row[2] * x[2] + row[3] * x[3]
            out += self.W2[i] * math.tanh(s)
        return out


# ---------------------------------------------------------------------------
# Ndërtimi i permutacionit me rrjetin
# ---------------------------------------------------------------------------
class Constructor:
    def __init__(self, n, adj):
        self.n = n
        self.adj = adj
        self.deg0 = [len(a) for a in adj]
        self.dmax = max(self.deg0) or 1
        self.nbavg = [(sum(self.deg0[w] for w in a) / len(a)) if a else 0.0 for a in adj]
        self.nb0 = [0] * n
        for v in range(n):
            for w in adj[v]:
                self.nb0[v] |= 1 << w

    def features(self, v, d):
        D = self.dmax
        return (d / D, self.deg0[v] / D, self.nbavg[v] / D, (d - self.deg0[v]) / D)

    def build(self, net):
        """Eliminim i udhëhequr nga rrjeti: nxirr nyjen me notë minimale."""
        n = self.n
        nb = list(self.nb0)
        alive = (1 << n) - 1
        deg = list(self.deg0)
        heap = [(net(self.features(v, deg[v])), v, deg[v]) for v in range(n)]
        heapq.heapify(heap)
        done = [False] * n
        order = []
        while heap:
            _, v, d = heapq.heappop(heap)
            if done[v] or d != deg[v]:
                continue                       # hyrje e vjetëruar
            done[v] = True
            order.append(v)
            alive &= ~(1 << v)
            N = nb[v] & alive
            h = N
            while h:                           # fqinjët bëhen klikë
                low = h & -h
                w = low.bit_length() - 1
                nb[w] = (nb[w] | N) & ~low & alive
                nd = nb[w].bit_count()
                if nd != deg[w]:
                    deg[w] = nd
                    heapq.heappush(heap, (net(self.features(w, nd)), w, nd))
                h ^= low
        return order


# ---------------------------------------------------------------------------
# Algoritmi gjenetik mbi peshat
# ---------------------------------------------------------------------------
def neuroevolution(n, adj, archive, rnd, deadline, pop_size=12, elite=3, sigma=0.3,
                   patience=10):
    """Ndalet vetë kur `patience` gjenerata radhazi nuk e përmirësojnë rrjetin
    më të mirë (konvergjencë), ose kur kalon `deadline` (nëse jepet)."""
    cons = Constructor(n, adj)

    def fitness(w):
        order = cons.build(MLP(w))
        W, hv = evaluate(order, adj)
        archive.update(order, W)
        return hv

    population = [[rnd.gauss(0, 1) for _ in range(N_WEIGHTS)] for _ in range(pop_size)]
    # "Seeding": një individ është rregulli min-degree (nota = tanh(shkalla aktuale)).
    # Kështu evolucioni nis të paktën aq mirë sa heuristika greedy.
    seed_w = [0.0] * N_WEIGHTS
    seed_w[0] = 1.0                          # W1[0][0]: neuroni 0 sheh x1 (shkallën)
    seed_w[N_IN * N_HID + N_HID] = 1.0       # W2[0]: dalja = tanh(x1)
    population[0] = seed_w
    scored = []
    for w in population:
        if time.time() > deadline and scored:
            break
        scored.append((fitness(w), w))
    scored.sort(key=lambda s: -s[0])
    print(f"  gjenerata   0: HV më i mirë={scored[0][0]:.5f}  mesatarja="
          f"{sum(s[0] for s in scored) / len(scored):.5f}")

    gen = 0
    history = [scored[0][0]]
    no_improve = 0
    while time.time() < deadline and no_improve < patience:
        gen += 1
        prev_best = scored[0][0]
        parents = scored[:elite]                          # elitizëm
        children = []
        while len(children) < pop_size - elite:
            a = rnd.choice(parents)[1]
            b = rnd.choice(parents)[1]
            child = [a[i] if rnd.random() < 0.5 else b[i] for i in range(N_WEIGHTS)]  # kryqëzim
            child = [x + rnd.gauss(0, sigma) for x in child]                           # mutacion
            children.append(child)
        new_scored = list(parents)
        for w in children:
            if time.time() > deadline:
                break
            new_scored.append((fitness(w), w))
        scored = sorted(new_scored, key=lambda s: -s[0])
        history.append(scored[0][0])
        no_improve = 0 if scored[0][0] > prev_best + 1e-7 else no_improve + 1
        print(f"  gjenerata {gen:3d}: HV më i mirë={scored[0][0]:.5f}  mesatarja="
              f"{sum(s[0] for s in scored) / len(scored):.5f}  pa përmirësim={no_improve}/{patience}")
    return scored[0], gen, history


def main():
    ap = base_args(argparse.ArgumentParser(description="Torso me neuroevolucion"))
    ap.add_argument("--pop", type=int, default=12, help="madhësia e popullatës")
    ap.add_argument("--elite", type=int, default=3)
    ap.add_argument("--sigma", type=float, default=0.3, help="forca e mutacionit")
    ap.add_argument("--patience", type=int, default=10,
                    help="ndalo pas kaq gjeneratave radhazi pa përmirësim")
    args = ap.parse_args()
    problem = problem_name(args)

    rnd = random.Random(args.seed)
    n, adj = read_graph(resolve_graph(args.graph))
    print(f"Grafi: n={n}, m={sum(map(len, adj)) // 2}")
    print(f"Rrjeti: MLP {N_IN}-{N_HID}-1 ({N_WEIGHTS} pesha), popullata={args.pop}, elitë={args.elite}")
    t_start = time.time()
    archive = Archive(n)

    deadline = t_start + args.time if args.time else float("inf")
    (best_hv, best_w), gens, _ = neuroevolution(n, adj, archive, rnd, deadline,
                                                args.pop, args.elite, args.sigma, args.patience)
    elapsed = time.time() - t_start
    reason = "kufiri i kohës" if time.time() >= deadline else "konvergjoi (s'ka më përmirësim)"
    print(f"Neuroevolucioni: {gens} gjenerata, HV i rrjetit më të mirë={best_hv:.5f}  "
          f"(arkivi: {archive.hv():.5f})")
    print(f"U ndal sepse: {reason}.  Koha e ekzekutimit: {elapsed:.1f} s ({elapsed / 60:.1f} min)")
    print("Peshat e rrjetit më të mirë:", [round(x, 3) for x in best_w])

    report_and_save(archive, adj, problem,
                    args.out or f"submission_ne_{problem}.json", t_start)


if __name__ == "__main__":
    main()
