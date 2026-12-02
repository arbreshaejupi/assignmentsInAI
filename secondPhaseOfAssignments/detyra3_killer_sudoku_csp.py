"""
Detyra 3 - Killer Sudoku me Constraint Programming (CSP)
========================================================
"""

import itertools
import json
import random
import sys
import time

DIGITS = frozenset(range(1, 10))


class KillerSudokuCSP:
    def __init__(self, cages):
        self.cages = [(s, [tuple(c) for c in cells]) for s, cells in cages]
        self.check_cages()
        self.cell_cage = {}
        for i, (_, cells) in enumerate(self.cages):
            for cell in cells:
                self.cell_cage[cell] = i
        # Fqinjët: qelizat në të njëjtin rresht / kolonë / kuti / kafaz
        self.peers = {}
        for r in range(9):
            for c in range(9):
                p = set()
                p |= {(r, k) for k in range(9)}
                p |= {(k, c) for k in range(9)}
                br, bc = 3 * (r // 3), 3 * (c // 3)
                p |= {(br + i, bc + j) for i in range(3) for j in range(3)}
                p |= set(self.cages[self.cell_cage[(r, c)]][1])
                p.discard((r, c))
                self.peers[(r, c)] = p
        self.nodes = 0

    def check_cages(self):
        cells = [c for _, cs in self.cages for c in cs]
        assert len(cells) == 81 and len(set(cells)) == 81, "Kafazet duhet të mbulojnë 81 qeliza"
        assert sum(s for s, _ in self.cages) == 405, "Shuma e kafazeve duhet të jetë 405"

    # ---- Propagimi i kafazit ------------------------------------------------
    def cage_ok(self, domains, ci):
        """Kontrollon/ngushton domenet e kafazit ci. Kthen False nëse dështon."""
        total, cells = self.cages[ci]
        doms = [domains[c] for c in cells]
        # Gjej të gjitha caktimet e mundshme (kafazet janë të vogla, ≤ 9 qeliza)
        supported = [set() for _ in cells]
        found = False

        def rec(i, used, s):
            nonlocal found
            if s > total:
                return
            if i == len(cells):
                if s == total:
                    found = True
                    for k, v in enumerate(path):
                        supported[k].add(v)
                return
            # krasitje: shuma minimale/maksimale e mbetur
            rest = len(cells) - i
            free = sorted(DIGITS - used)
            if s + sum(free[:rest]) > total or s + sum(free[-rest:]) < total:
                return
            for v in doms[i]:
                if v not in used:
                    path.append(v)
                    rec(i + 1, used | {v}, s + v)
                    path.pop()

        path = []
        rec(0, frozenset(), 0)
        if not found:
            return False
        for k, c in enumerate(cells):
            if supported[k] != domains[c]:
                domains[c] = frozenset(supported[k])
        return True

    # ---- Propagimi i përgjithshëm ------------------------------------------
    def propagate(self, domains, queue):
        """Forward checking + cage consistency deri në pikë fikse."""
        dirty_cages = set(range(len(self.cages))) if queue is None else set()
        queue = list(queue or [])
        while queue or dirty_cages:
            while queue:
                cell = queue.pop()
                v = next(iter(domains[cell]))
                for p in self.peers[cell]:
                    if v in domains[p]:
                        nd = domains[p] - {v}
                        if not nd:
                            return False
                        domains[p] = nd
                        dirty_cages.add(self.cell_cage[p])
                        if len(nd) == 1:
                            queue.append(p)
                dirty_cages.add(self.cell_cage[cell])
            if dirty_cages:
                ci = dirty_cages.pop()
                before = {c: domains[c] for c in self.cages[ci][1]}
                if not self.cage_ok(domains, ci):
                    return False
                for c, d in before.items():
                    if len(domains[c]) == 1 and len(d) > 1:
                        queue.append(c)
        return True

    # ---- Backtracking me MRV ------------------------------------------------
    def search(self, domains, limit, solutions):
        self.nodes += 1
        unassigned = [c for c in domains if len(domains[c]) > 1]
        if not unassigned:
            solutions.append({c: next(iter(d)) for c, d in domains.items()})
            return len(solutions) >= limit
        # MRV, tie-break: më shumë fqinjë të pacaktuar (degree heuristic)
        cell = min(unassigned, key=lambda c: (len(domains[c]),
                                              -sum(len(domains[p]) > 1 for p in self.peers[c])))
        for v in sorted(domains[cell]):
            new = dict(domains)
            new[cell] = frozenset([v])
            if self.propagate(new, [cell]):
                if self.search(new, limit, solutions):
                    return True
        return False

    def solve(self, limit=1):
        domains = {(r, c): DIGITS for r in range(9) for c in range(9)}
        self.nodes = 0
        if not self.propagate(domains, None):
            return []
        # qelizat e caktuara që në fillim propagohen te fqinjët
        singles = [c for c, d in domains.items() if len(d) == 1]
        if not self.propagate(domains, singles):
            return []
        solutions = []
        self.search(domains, limit, solutions)
        return solutions


# ---------------------------------------------------------------------------
# Gjenerimi i një shembulli (zgjidhje e plotë -> ndarje në kafaze)
# ---------------------------------------------------------------------------
def random_solved_grid(rnd):
    base = [[(3 * (r % 3) + r // 3 + c) % 9 + 1 for c in range(9)] for r in range(9)]
    digits = list(range(1, 10))
    rnd.shuffle(digits)
    bands = rnd.sample(range(3), 3)
    rows = [b * 3 + r for b in bands for r in rnd.sample(range(3), 3)]
    stacks = rnd.sample(range(3), 3)
    cols = [s * 3 + c for s in stacks for c in rnd.sample(range(3), 3)]
    return [[digits[base[r][c] - 1] for c in cols] for r in rows]


def random_cages(grid, rnd, max_size=4):
    unassigned = {(r, c) for r in range(9) for c in range(9)}
    cages = []
    while unassigned:
        start = min(unassigned)
        cage = [start]
        used = {grid[start[0]][start[1]]}
        unassigned.discard(start)
        size = rnd.choice([1, 2, 2, 3, 3, 3, 4, 4][: 2 * max_size])
        while len(cage) < size:
            nbrs = [(r + dr, c + dc) for r, c in cage
                    for dr, dc in ((0, 1), (1, 0), (0, -1), (-1, 0))
                    if (r + dr, c + dc) in unassigned and grid[r + dr][c + dc] not in used]
            if not nbrs:
                break
            nxt = rnd.choice(nbrs)
            cage.append(nxt)
            used.add(grid[nxt[0]][nxt[1]])
            unassigned.discard(nxt)
        cages.append([sum(grid[r][c] for r, c in cage), [list(x) for x in cage]])
    return cages


def print_grid(sol):
    for r in range(9):
        if r % 3 == 0 and r:
            print("------+-------+------")
        print(" ".join(str(sol[(r, c)]) + (" |" if c in (2, 5) else "") for c in range(9)))


def verify(sol, cages):
    units = [[(r, c) for c in range(9)] for r in range(9)]
    units += [[(r, c) for r in range(9)] for c in range(9)]
    units += [[(br + i, bc + j) for i in range(3) for j in range(3)]
              for br in (0, 3, 6) for bc in (0, 3, 6)]
    ok = all(sorted(sol[c] for c in u) == list(range(1, 10)) for u in units)
    for s, cells in cages:
        vals = [sol[tuple(c)] for c in cells]
        ok &= sum(vals) == s and len(set(vals)) == len(vals)
    return ok


if __name__ == "__main__":
    if len(sys.argv) > 1:
        with open(sys.argv[1]) as fh:
            cages = json.load(fh)["cages"]
    else:
        # Gjenerojmë puzzle derisa të gjejmë një me zgjidhje unike
        for seed in itertools.count(2026):
            rnd = random.Random(seed)
            grid = random_solved_grid(rnd)
            cages = random_cages(grid, rnd)
            if len(KillerSudokuCSP(cages).solve(limit=2)) == 1:
                break
        with open("killer_shembull.json", "w") as fh:
            json.dump({"cages": cages}, fh)
        print(f"U gjenerua shembull unik (seed={seed}) me {len(cages)} kafaze -> killer_shembull.json")
        for s, cells in cages:
            print(f"  shuma {s:2d}: {[tuple(c) for c in cells]}")

    csp = KillerSudokuCSP(cages)
    t0 = time.time()
    sols = csp.solve(limit=2)       # kërkojmë 2 për të kontrolluar unicitetin
    dt = time.time() - t0
    if not sols:
        print("Nuk ka zgjidhje.")
        sys.exit()
    print(f"Zgjidhja (nyje kërkimi: {csp.nodes}, koha: {dt:.3f}s):")
    print_grid(sols[0])
    print("Verifikimi:", "OK" if verify(sols[0], cages) else "GABIM")
    print("Zgjidhja është", "UNIKE" if len(sols) == 1 else "JO unike (ka > 1 zgjidhje)")
