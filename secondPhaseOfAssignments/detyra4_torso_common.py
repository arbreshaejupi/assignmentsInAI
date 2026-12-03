"""
Pjesët e përbashkëta për Detyrën 4 (Torso Decompositions, ESA SpOC-3).
Përdoret nga:
    detyra4_hill_climbing.py
    detyra4_neuroevolution.py
"""

import json
import os
import time
import urllib.request

WIDTH_CAP = 501
GRAPH_NAMES = ("easy", "medium", "hard")
GRAPH_URL = ("https://raw.githubusercontent.com/esa/SpOC3/main/"
             "Challenge%201%20Torso%20Decompositions/data/{}.gr")


# ---------------------------------------------------------------------------
# Grafi
# ---------------------------------------------------------------------------
def resolve_graph(arg):
    """Pranon 'easy'/'medium'/'hard' ose një shteg. Nëse grafi mungon,
    e shkarkon nga GitHub-i i ESA në data/ pranë skriptës."""
    if os.path.exists(arg):
        return arg
    stem = os.path.splitext(os.path.basename(arg))[0]
    if stem not in GRAPH_NAMES:
        raise SystemExit(f"Grafi '{arg}' nuk u gjet. Përdor easy / medium / hard "
                         f"ose jep shtegun e saktë te një file .gr")
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "data", f"{stem}.gr")
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        print(f"Po shkarkoj {stem}.gr nga ESA SpOC3 ...")
        urllib.request.urlretrieve(GRAPH_URL.format(stem), path)
    return path


def read_graph(path):
    edges, n = [], 0
    with open(path) as fh:
        for line in fh:
            parts = line.split()
            if len(parts) < 2 or not parts[0].isdigit():
                continue
            u, v = int(parts[0]), int(parts[1])
            if u != v:
                edges.append((u, v))
                n = max(n, u + 1, v + 1)
    adj = [set() for _ in range(n)]
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)
    return n, [sorted(a) for a in adj]


def outdegrees(order, adj):
    """Outdegree i çdo pozicioni pas eliminimit me fill-in (bitset me int)."""
    n = len(order)
    pos = [0] * n
    for i, v in enumerate(order):
        pos[v] = i
    nb = [0] * n                       # nb[i] = bitmask i pozicioneve fqinje
    for i, v in enumerate(order):
        m = 0
        for w in adj[v]:
            m |= 1 << pos[w]
        nb[i] = m
    out = [0] * n
    for i in range(n):
        higher = nb[i] >> (i + 1) << (i + 1)       # vetëm pozicionet > i
        d = higher.bit_count()
        out[i] = d
        if d > 1:
            h = higher
            while h:                                # fqinjët dalës bëhen klikë
                low = h & -h
                nb[low.bit_length() - 1] |= higher
                h ^= low
    return out


def front_from_outdeg(out):
    """W[t] = max outdeg në pozicionet t..n-1 (me kufi 501)."""
    W = [0] * len(out)
    m = 0
    for i in range(len(out) - 1, -1, -1):
        m = max(m, out[i])
        W[i] = min(m, WIDTH_CAP)
    return W


def hypervolume(points, n):
    """HV i normalizuar (minimizim i t dhe w), pika referimi (n, 501)."""
    nd, best_w = [], WIDTH_CAP
    for t, w in sorted(points):
        if w < best_w:
            nd.append((t, w))
            best_w = w
    hv = 0.0
    for k, (t, w) in enumerate(nd):
        t_next = nd[k + 1][0] if k + 1 < len(nd) else n
        hv += (t_next - t) * (WIDTH_CAP - w)
    return hv / (n * WIDTH_CAP)


# Pika e referimit për gjerësinë te score-i zyrtar.
# None -> përdoret n (numri i nyjeve): ref = (0, n). Ndryshohet me --ref-width.
REF_WIDTH = None


def pygmo_score(points, n, ref_w=None):
    """Score sipas konventës së pygmo/ESA (gjithçka minimizohet):
         f1 = -(n - t)   -> -madhësia e torsos
         f2 = w          -> gjerësia
       pika e referimit = (0, ref_w).  Score = -HV (pa normalizim),
       pra NEGATIV, dhe sa më i vogël (më negativ) aq më mirë."""
    if ref_w is None:
        ref_w = REF_WIDTH if REF_WIDTH is not None else n
    nd, best_w = [], ref_w
    for t, w in sorted(points):
        if w < best_w:
            nd.append((t, w))
            best_w = w
    hv = 0
    for k, (t, w) in enumerate(nd):
        t_next = nd[k + 1][0] if k + 1 < len(nd) else n
        hv += (t_next - t) * (ref_w - w)
    return -hv


def evaluate(order, adj):
    """Kthen (W, hv) për një permutacion."""
    W = front_from_outdeg(outdegrees(order, adj))
    return W, hypervolume(list(enumerate(W)), len(W))


# ---------------------------------------------------------------------------
# Arkivi Pareto (gjerësia më e mirë për çdo t, nga të gjitha zgjidhjet)
# ---------------------------------------------------------------------------
class Archive:
    def __init__(self, n):
        self.n = n
        self.best_w = [WIDTH_CAP + 1] * n
        self.best_perm = [None] * n

    def update(self, order, W):
        tup = None
        for t in range(self.n):
            if W[t] < self.best_w[t]:
                if tup is None:
                    tup = tuple(order)
                self.best_w[t] = W[t]
                self.best_perm[t] = tup

    def hv(self):
        return hypervolume([(t, w) for t, w in enumerate(self.best_w) if w <= WIDTH_CAP], self.n)

    def select(self, k=20):
        """Zgjedh ≤ k pika me kontribut maksimal në HV (greedy)."""
        nd, bw = [], WIDTH_CAP + 1
        for t, w in enumerate(self.best_w):
            if w < bw and w <= WIDTH_CAP:
                nd.append((t, w))
                bw = w
        chosen = []
        while nd and len(chosen) < k:
            base = hypervolume(chosen, self.n) if chosen else 0.0
            best = max(nd, key=lambda p: hypervolume(chosen + [p], self.n) - base)
            chosen.append(best)
            nd.remove(best)
        return sorted(chosen)

def report_and_save(archive, adj, problem, out_path, t_start):
    n = archive.n
    chosen = archive.select(20)
    print(f"\nFronti final (≤20 pika), HV i normalizuar={hypervolume(chosen, n):.5f}")
    print(f"Score (pygmo/ESA) = -HV = {pygmo_score(chosen, n)}   "
          f"[objektivat: f1 = -madhësia, f2 = gjerësia; "
          f"ref = (0, {REF_WIDTH if REF_WIDTH is not None else n})]")
    print(f"{'t':>6} {'madhësia':>9} {'gjerësia':>9} {'f1=-madh.':>10}")
    for t, w in chosen:
        print(f"{t:6d} {n - t:9d} {w:9d} {-(n - t):10d}")

    vectors = []
    for t, w in chosen:                     # verifikim i pavarur
        perm = list(archive.best_perm[t])
        assert sorted(perm) == list(range(n))
        assert min(max(outdegrees(perm, adj)[t:]), WIDTH_CAP) == w
        vectors.append(perm + [t])
    sub = [{"decisionVector": vectors,
            "problem": problem,
            "challenge": "spoc-3-torso-decompositions"}]
    with open(out_path, "w") as fh:
        json.dump(sub, fh)
    print(f"Submission u ruajt në {out_path}  (koha totale {time.time() - t_start:.1f}s)")


def base_args(parser):
    parser.add_argument("graph", nargs="?", default="easy",
                        help="easy / medium / hard ose shtegu te një file .gr (default: easy)")
    parser.add_argument("--time", type=float, default=None,
                        help="kufi kohe në sekonda (opsional). Pa të, algoritmi ndalet vetë "
                             "kur nuk përmirësohet më (konvergjencë)")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--problem", default=None, help="id e problemit për submission")
    parser.add_argument("--out", default=None)
    parser.add_argument("--ref-width", type=int, default=None,
                        help="gjerësia e pikës së referimit për score-in -HV (default: n, numri i nyjeve)")
    return parser


def problem_name(args):
    global REF_WIDTH
    REF_WIDTH = args.ref_width            # pika e referimit për score-in final
    if args.problem:
        return args.problem
    stem = os.path.splitext(os.path.basename(args.graph))[0]
    return stem if stem in GRAPH_NAMES else "easy"
