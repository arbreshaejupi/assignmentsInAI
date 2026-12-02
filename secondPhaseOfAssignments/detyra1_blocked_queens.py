"""
Detyra 1 - Blocked N-Queens me algoritmin A*
============================================

Problemi: Në një tabelë N x N vendosen N mbretëresha ashtu që asnjë çift
të mos sulmohet (rresht, kolonë, diagonale) dhe asnjë mbretëreshë të mos
vendoset në një fushë të bllokuar (block(i,j)).
"""

import heapq
import itertools
import random
import re
import sys
import time

INF = float("inf")


# ---------------------------------------------------------------------------
# Leximi i instancës (formati i ASP competition)
# ---------------------------------------------------------------------------
def parse_instance(text):
    """Kthen (N, set_of_blocked) me indekse 0-based."""
    nums = [int(x) for x in re.findall(r"num\((\d+)\)", text)]
    blocks = {(int(i) - 1, int(j) - 1)
              for i, j in re.findall(r"block\((\d+)\s*,\s*(\d+)\)", text)}
    return max(nums), blocks


# ---------------------------------------------------------------------------
# Funksione ndihmëse
# ---------------------------------------------------------------------------
def is_safe(state, row, col):
    for r, c in enumerate(state):
        if c == col or abs(c - col) == abs(r - row):
            return False
    return True


def valid_cols(state, row, n, blocked):
    """Kolonat ku mund të vendoset mbretëresha në rreshtin `row`."""
    return [c for c in range(n)
            if (row, c) not in blocked and is_safe(state, row, c)]


def remaining_options(state, n, blocked):
    """Për çdo rresht të mbetur: lista e kolonave ende të vlefshme."""
    return [valid_cols(state, r, n, blocked) for r in range(len(state), n)]


# ---------------------------------------------------------------------------
# Heuristikat
# ---------------------------------------------------------------------------
def h1_remaining(state, n, blocked):
    """h1: numri i mbretëreshave që duhet ende të vendosen (admissible)."""
    return n - len(state)


def h2_attacked(state, n, blocked):
    """h2: sa fusha të rreshtave të mbetur janë 'të humbura' (të sulmuara ose
    të bllokuara). Sa më shumë fusha të humbura, aq më e vështirë gjendja.
    Mbivlerëson -> NUK është admissible."""
    k = len(state)
    lost = 0
    for r in range(k, n):
        for c in range(n):
            if (r, c) in blocked or not is_safe(state, r, c):
                lost += 1
    return (n - k) + lost / n


def h3_mrv(state, n, blocked):
    """h3: e frymëzuar nga MRV (Minimum Remaining Values). Rreshti me më pak
    opsione e bën gjendjen 'më të rrezikshme'. NUK është admissible."""
    k = len(state)
    if k == n:
        return 0
    opts = remaining_options(state, n, blocked)
    m = min(len(o) for o in opts)
    if m == 0:
        return INF
    return (n - k) + (n - m) / n * (n - k)


def h4_admissible(state, n, blocked):
    k = len(state)
    if k == n:
        return 0
    opts = remaining_options(state, n, blocked)
    if any(len(o) == 0 for o in opts):
        return INF
    usable_cols = set(itertools.chain.from_iterable(opts))
    if len(usable_cols) < n - k:
        return INF
    return n - k


HEURISTICS = {
    "h1 (rreshtat e mbetur)": h1_remaining,
    "h2 (fushat e sulmuara)": h2_attacked,
    "h3 (MRV)": h3_mrv,
    "h4 (admissible e propozuar)": h4_admissible,
}


# ---------------------------------------------------------------------------
# A*
# ---------------------------------------------------------------------------
def a_star(n, blocked, h, time_limit=30.0):
    """Kthen (zgjidhja ose None, nyjet e zgjeruara, nyjet e gjeneruara)."""
    start = ()
    counter = itertools.count()               # tie-breaker për heap-in
    h0 = h(start, n, blocked)
    # (f, -g, id, state)  -> për f të barabartë preferohet g më e madhe (më thellë)
    open_heap = [(h0, 0, next(counter), start)]
    closed = set()
    expanded = generated = 0
    t0 = time.time()

    while open_heap:
        if time.time() - t0 > time_limit:
            return None, expanded, generated, True
        f, neg_g, _, state = heapq.heappop(open_heap)
        if f == INF:
            break
        if state in closed:
            continue
        closed.add(state)
        if len(state) == n:
            return state, expanded, generated, False
        expanded += 1
        row = len(state)
        g_new = row + 1
        for col in valid_cols(state, row, n, blocked):
            child = state + (col,)
            generated += 1
            hc = h(child, n, blocked)
            if hc == INF:
                continue                         # gjendje pa dalje -> krasitje
            heapq.heappush(open_heap, (g_new + hc, -g_new, next(counter), child))
    return None, expanded, generated, False


# ---------------------------------------------------------------------------
# Verifikimi dhe shfaqja
# ---------------------------------------------------------------------------
def verify(sol, n, blocked):
    if sol is None or len(sol) != n:
        return False
    for r, c in enumerate(sol):
        if (r, c) in blocked:
            return False
    for (r1, c1), (r2, c2) in itertools.combinations(enumerate(sol), 2):
        if c1 == c2 or abs(c1 - c2) == abs(r1 - r2):
            return False
    return True


def board_str(sol, n, blocked):
    lines = []
    for r in range(n):
        row = []
        for c in range(n):
            if sol is not None and sol[r] == c:
                row.append("Q")
            elif (r, c) in blocked:
                row.append("#")
            else:
                row.append(".")
        lines.append(" ".join(row))
    return "\n".join(lines)


def to_asp(sol):
    return " ".join(f"queen({r + 1},{c + 1})." for r, c in enumerate(sol))


def random_instance(n, n_blocked, seed):
    rnd = random.Random(seed)
    cells = [(r, c) for r in range(n) for c in range(n)]
    return set(rnd.sample(cells, n_blocked))


def run_all(n, blocked, title, time_limit=30.0):
    print(f"\n=== {title}: N={n}, fusha të bllokuara={len(blocked)} ===")
    print(f"{'Heuristika':30s} {'zgjeruara':>10s} {'gjeneruara':>11s} {'koha(s)':>8s}  rezultati")
    best = None
    for name, h in HEURISTICS.items():
        t0 = time.time()
        sol, exp, gen, timeout = a_star(n, blocked, h, time_limit)
        dt = time.time() - t0
        status = "TIMEOUT" if timeout else ("OK" if verify(sol, n, blocked) else "pa zgjidhje")
        print(f"{name:30s} {exp:10d} {gen:11d} {dt:8.3f}  {status}")
        if sol is not None and best is None:
            best = sol
    if best is not None:
        print(board_str(best, n, blocked))
        print("Output ASP:", to_asp(best))
    return best


if __name__ == "__main__":
    if len(sys.argv) > 1:
        with open(sys.argv[1]) as fh:
            n, blocked = parse_instance(fh.read())
        run_all(n, blocked, sys.argv[1])
        sys.exit()

    # Shembulli nga faqja e ASP competition
    example = "num(1). num(2). num(3). num(4). block(1,1). block(2,2). block(4,3)."
    n, blocked = parse_instance(example)
    run_all(n, blocked, "Shembulli zyrtar")

    # Instanca të rastësishme për krahasimin e heuristikave
    for n, nb, seed in [(8, 10, 1), (12, 20, 2), (16, 30, 3), (20, 40, 4)]:
        run_all(n, random_instance(n, nb, seed), f"Rastësore seed={seed}", time_limit=20)

    # Instancë pa zgjidhje (bllokohet e gjithë kolona e parë)
    n = 6
    blocked = {(r, 0) for r in range(n)}
    run_all(n, blocked, "Pa zgjidhje (kolona 1 e bllokuar)")
