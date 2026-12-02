"""
Detyra 2 - SAT: Vendosja e 100 mysafirëve në 10 tavolina me nga 10 karrige
==========================================================================
"""

import itertools
import random

N_GUESTS = 100
N_TABLES = 10
SEATS = 10
MAX_GENDER_DIFF = 3


class CNF:
    def __init__(self):
        self.n_vars = 0
        self.clauses = []

    def new_var(self):
        self.n_vars += 1
        return self.n_vars

    def add(self, clause):
        self.clauses.append(list(clause))

    # ---- Sequential counter (Sinz 2005): Σ lits ≤ k -----------------------
    def at_most_k(self, lits, k):
        n = len(lits)
        if k >= n:
            return
        if k == 0:
            for l in lits:
                self.add([-l])
            return
        # s[i][j] = "ndër i+1 literalet e para, të paktën j+1 janë TRUE"
        s = [[self.new_var() for _ in range(k)] for _ in range(n - 1)]
        self.add([-lits[0], s[0][0]])
        for j in range(1, k):
            self.add([-s[0][j]])
        for i in range(1, n - 1):
            self.add([-lits[i], s[i][0]])
            self.add([-s[i - 1][0], s[i][0]])
            for j in range(1, k):
                self.add([-lits[i], -s[i - 1][j - 1], s[i][j]])
                self.add([-s[i - 1][j], s[i][j]])
            self.add([-lits[i], -s[i - 1][k - 1]])
        self.add([-lits[n - 1], -s[n - 2][k - 1]])

    def at_least_k(self, lits, k):
        # Σ lits ≥ k  <=>  Σ ¬lits ≤ n − k
        self.at_most_k([-l for l in lits], len(lits) - k)

    def to_dimacs(self):
        out = [f"p cnf {self.n_vars} {len(self.clauses)}"]
        out += [" ".join(map(str, c)) + " 0" for c in self.clauses]
        return "\n".join(out) + "\n"


def build_formula(gender, forbidden, together, symmetry_breaking=True):
    """gender[g] ∈ {'M','F'}; forbidden/together: lista çiftesh (0-based)."""
    cnf = CNF()
    x = [[cnf.new_var() for _ in range(N_TABLES)] for _ in range(N_GUESTS)]

    # C1 + C2: çdo mysafir saktë në një tavolinë
    for g in range(N_GUESTS):
        cnf.add(x[g])
        for t1, t2 in itertools.combinations(range(N_TABLES), 2):
            cnf.add([-x[g][t1], -x[g][t2]])

    # C3: kapaciteti i tavolinës
    for t in range(N_TABLES):
        cnf.at_most_k([x[g][t] for g in range(N_GUESTS)], SEATS)

    # C4: nuk mund të ulen bashkë
    for a, b in forbidden:
        for t in range(N_TABLES):
            cnf.add([-x[a][t], -x[b][t]])

    # C5: duhet të ulen bashkë
    for a, b in together:
        for t in range(N_TABLES):
            cnf.add([-x[a][t], x[b][t]])
            cnf.add([x[a][t], -x[b][t]])

    # C6: balanca gjinore  |M - F| ≤ 3
    lo = (SEATS - MAX_GENDER_DIFF + 1) // 2          # 4
    hi = (SEATS + MAX_GENDER_DIFF) // 2              # 6
    men = [g for g in range(N_GUESTS) if gender[g] == "M"]
    for t in range(N_TABLES):
        lits = [x[g][t] for g in men]
        cnf.at_least_k(lits, lo)
        cnf.at_most_k(lits, hi)

    if symmetry_breaking:
        cnf.add([x[0][0]])

    return cnf, x, (lo, hi)


def make_instance(seed=42, n_forbidden=150, n_together=30):
    rnd = random.Random(seed)
    gender = ["M"] * 50 + ["F"] * 50
    rnd.shuffle(gender)
    pairs = list(itertools.combinations(range(N_GUESTS), 2))
    rnd.shuffle(pairs)
    together = pairs[:n_together]
    tset = set(together)
    forbidden = [p for p in pairs[n_together:] if p not in tset][:n_forbidden]
    return gender, forbidden, together


def decode(model, x):
    true = set(l for l in model if l > 0)
    return [next(t for t in range(N_TABLES) if x[g][t] in true)
            for g in range(N_GUESTS)]


def verify(assign, gender, forbidden, together, lo, hi):
    ok = True
    for t in range(N_TABLES):
        members = [g for g in range(N_GUESTS) if assign[g] == t]
        m = sum(gender[g] == "M" for g in members)
        if len(members) != SEATS or not (lo <= m <= hi):
            ok = False
    ok &= all(assign[a] != assign[b] for a, b in forbidden)
    ok &= all(assign[a] == assign[b] for a, b in together)
    return ok


if __name__ == "__main__":
    gender, forbidden, together = make_instance()
    cnf, x, (lo, hi) = build_formula(gender, forbidden, together)
    print(f"Variabla: {cnf.n_vars}  (prej tyre {N_GUESTS * N_TABLES} x[g][t]), "
          f"klauzola: {len(cnf.clauses)}")
    print(f"Kufiri gjinor: {lo} ≤ meshkuj ≤ {hi} për tavolinë")

    with open("ahengu.cnf", "w") as fh:
        fh.write(cnf.to_dimacs())
    print("Formula u ruajt në ahengu.cnf (DIMACS)")

    try:
        from pysat.solvers import Cadical153 as Solver
    except ImportError:
        print("PySAT mungon: pip install python-sat  (ose përdor ahengu.cnf me minisat)")
        raise SystemExit

    with Solver(bootstrap_with=cnf.clauses) as s:
        if not s.solve():
            print("UNSAT - nuk ka vendosje që plotëson kushtet")
            raise SystemExit
        assign = decode(s.get_model(), x)

    for t in range(N_TABLES):
        members = [g for g in range(N_GUESTS) if assign[g] == t]
        m = sum(gender[g] == "M" for g in members)
        names = ", ".join(f"M{g + 1}{gender[g]}" for g in members)
        print(f"Tavolina {t + 1:2d} ({m}M/{SEATS - m}F): {names}")
    print("Verifikimi:", "OK" if verify(assign, gender, forbidden, together, lo, hi) else "GABIM")
