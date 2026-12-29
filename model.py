"""
GA8 Q4 -- "The Formaliser's Gauntlet"
Instance token: FG-8D86A0A702

MERIDIAN LOGISTICS night-shift assignment, reconciled brief (Sections A-H).
Solver: pure-Python constraint model + branch-and-bound (constraint propagation).
No external solver libraries (z3/ortools/minizinc are NOT installed here); the
model below is a direct, explicit encoding of every hard rule in the brief.

Hard rules encoded (brief text governs over the stale data snapshot):
  A  capacity: every line runs at most 4 jobs.
  B  clearance/eligibility per job (J8 cleared for M2,M3,M4,M5 -- Section G
     waives the Section F provisional bar of J8 from M4).
  C  separations: (J16,J2) (J16,J18) (J16,J8) (J11,J2) (J14,J16) never share a line.
  D  tier precedence (tier(M1)=1 .. tier(M6)=6, lower = higher priority):
     J17<J2, J14<J2, J4<J10, J17<J8.
  E  distractor ("use at least four lines") -- NOT encoded, guidance only.
  E2 exact cardinality: line M1 runs EXACTLY 3 jobs.
  G  governing: J8 is cleared for M4 (Section F bar waived).
  Objective: minimise total running cost (target <= 28).
"""

INSTANCE_TOKEN = "FG-8D86A0A702"

JOBS = [f"J{i}" for i in range(1, 19)]
LINES = ["M1", "M2", "M3", "M4", "M5", "M6"]

# tier number per line: lower number == higher priority
TIER = {"M1": 1, "M2": 2, "M3": 3, "M4": 4, "M5": 5, "M6": 6}

CAPACITY = 4

COST = {
    "J1":  {"M1": 9,  "M2": 10, "M3": 8,  "M4": 1,  "M5": 12, "M6": 13},
    "J2":  {"M1": 9,  "M2": 10, "M3": 13, "M4": 1,  "M5": 13, "M6": 11},
    "J3":  {"M1": 11, "M2": 2,  "M3": 8,  "M4": 9,  "M5": 13, "M6": 12},
    "J4":  {"M1": 1,  "M2": 7,  "M3": 12, "M4": 12, "M5": 11, "M6": 12},
    "J5":  {"M1": 11, "M2": 9,  "M3": 9,  "M4": 1,  "M5": 8,  "M6": 10},
    "J6":  {"M1": 10, "M2": 7,  "M3": 9,  "M4": 8,  "M5": 2,  "M6": 9},
    "J7":  {"M1": 9,  "M2": 7,  "M3": 2,  "M4": 12, "M5": 12, "M6": 9},
    "J8":  {"M1": 7,  "M2": 11, "M3": 13, "M4": 1,  "M5": 7,  "M6": 10},
    "J9":  {"M1": 10, "M2": 9,  "M3": 13, "M4": 1,  "M5": 12, "M6": 2},
    "J10": {"M1": 8,  "M2": 13, "M3": 3,  "M4": 10, "M5": 10, "M6": 7},
    "J11": {"M1": 13, "M2": 8,  "M3": 13, "M4": 7,  "M5": 9,  "M6": 2},
    "J12": {"M1": 1,  "M2": 12, "M3": 10, "M4": 11, "M5": 12, "M6": 13},
    "J13": {"M1": 2,  "M2": 12, "M3": 13, "M4": 10, "M5": 7,  "M6": 11},
    "J14": {"M1": 9,  "M2": 12, "M3": 2,  "M4": 7,  "M5": 7,  "M6": 13},
    "J15": {"M1": 10, "M2": 13, "M3": 10, "M4": 10, "M5": 1,  "M6": 8},
    "J16": {"M1": 7,  "M2": 1,  "M3": 9,  "M4": 8,  "M5": 13, "M6": 7},
    "J17": {"M1": 9,  "M2": 1,  "M3": 13, "M4": 8,  "M5": 12, "M6": 13},
    "J18": {"M1": 8,  "M2": 11, "M3": 9,  "M4": 8,  "M5": 2,  "M6": 12},
}

# Section B (as reconciled by Section G: J8 also cleared for M4)
ELIGIBILITY = {
    "J1":  ["M2", "M4", "M5", "M6"],
    "J2":  ["M2", "M4"],
    "J3":  ["M2", "M5"],
    "J4":  ["M1", "M2", "M3"],
    "J5":  ["M2", "M4"],
    "J6":  ["M1", "M5", "M6"],
    "J7":  ["M1", "M3", "M4"],
    "J8":  ["M2", "M3", "M4", "M5"],   # M4 included: Section G waives Section F
    "J9":  ["M4", "M5", "M6"],
    "J10": ["M3", "M5"],
    "J11": ["M4", "M6"],
    "J12": ["M1", "M3"],
    "J13": ["M1", "M6"],
    "J14": ["M3", "M4", "M6"],
    "J15": ["M3", "M5"],
    "J16": ["M2", "M3"],
    "J17": ["M2", "M5"],
    "J18": ["M3", "M5", "M6"],
}

# Section C
CONFLICTS = [("J16", "J2"), ("J16", "J18"), ("J16", "J8"),
             ("J11", "J2"), ("J14", "J16")]

# Section D: (a, b) means tier(line(a)) < tier(line(b))
PRECEDENCE = [("J17", "J2"), ("J14", "J2"), ("J4", "J10"), ("J17", "J8")]

# Section E2: exact cardinality on M1
EXACT_CARD = {"M1": 3}

# ---------------------------------------------------------------------------
# Constraint model + branch and bound
# ---------------------------------------------------------------------------


def initial_domains():
    dom = {j: set(ELIGIBILITY[j]) for j in JOBS}
    return dom


def propagate(dom, fixed):
    """Arc-consistency for precedence + conflicts, plus capacity bounds.

    dom[j]  : set of still-possible lines for job j
    fixed   : dict job -> line for already-assigned jobs
    Returns (ok, dom) -- ok False means infeasible under current partial state.
    """
    changed = True
    while changed:
        changed = False
        # precedence: exists b-value strictly lower priority (bigger tier)
        for a, b in PRECEDENCE:
            newa = {v for v in dom[a] if any(TIER[w] > TIER[v] for w in dom[b])}
            if newa != dom[a]:
                if not newa:
                    return False, dom
                dom[a] = newa
                changed = True
            newb = {w for w in dom[b] if any(TIER[w] > TIER[v] for v in dom[a])}
            if newb != dom[b]:
                if not newb:
                    return False, dom
                dom[b] = newb
                changed = True
        # conflicts: two jobs on a conflict edge may not use the same line
        for a, b in CONFLICTS:
            if len(dom[a]) == 1:
                v = next(iter(dom[a]))
                if v in dom[b]:
                    nb = dom[b] - {v}
                    if not nb:
                        return False, dom
                    dom[b] = nb
                    changed = True
            if len(dom[b]) == 1:
                v = next(iter(dom[b]))
                if v in dom[a]:
                    na = dom[a] - {v}
                    if not na:
                        return False, dom
                    dom[a] = na
                    changed = True
        # capacity bounds
        pinned = {m: 0 for m in LINES}    # jobs that MUST run on m
        reach = {m: 0 for m in LINES}     # jobs that COULD still run on m
        for j in JOBS:
            if j in fixed:
                pinned[fixed[j]] += 1
                reach[fixed[j]] += 1
            elif len(dom[j]) == 1:
                pinned[next(iter(dom[j]))] += 1
                reach[next(iter(dom[j]))] += 1
            else:
                for m in dom[j]:
                    reach[m] += 1
        for m in LINES:
            if pinned[m] > CAPACITY:
                return False, dom
        # exact cardinality: M1 must run exactly 3 (pinned <= 3 <= reach)
        for m, k in EXACT_CARD.items():
            if pinned[m] > k or reach[m] < k:
                return False, dom
    return True, dom


def lower_bound(dom, fixed):
    lb = 0
    for j in JOBS:
        if j in fixed:
            lb += COST[j][fixed[j]]
        else:
            lb += min(COST[j][m] for m in dom[j])
    return lb


def solve(best_known=None, verbose=False):
    best = {"cost": best_known if best_known is not None else 10 ** 9, "sol": None}
    dom0 = initial_domains()
    ok, dom0 = propagate(dom0, {})
    if not ok:
        raise RuntimeError("model infeasible before search")
    nodes = [0]

    def rec(dom, fixed):
        nodes[0] += 1
        if len(fixed) == len(JOBS):
            c = sum(COST[j][fixed[j]] for j in JOBS)
            if c < best["cost"]:
                best["cost"] = c
                best["sol"] = dict(fixed)
                if verbose:
                    print("new best", c)
            return
        if lower_bound(dom, fixed) >= best["cost"]:
            return
        # choose unassigned job with smallest domain (ties: biggest cost spread)
        un = [j for j in JOBS if j not in fixed]
        j = min(un, key=lambda x: (len(dom[x]),
                                   -max(COST[x][m] for m in dom[x])))
        # branch on the cheapest lines first
        for m in sorted(dom[j], key=lambda mm: COST[j][mm]):
            nd = {k: set(v) for k, v in dom.items()}
            nd[j] = {m}
            nf = dict(fixed)
            nf[j] = m
            ok2, nd2 = propagate(nd, nf)
            if not ok2:
                continue
            if lower_bound(nd2, nf) >= best["cost"]:
                continue
            rec(nd2, nf)

    rec(dom0, {})
    return best["cost"], best["sol"], nodes[0]


if __name__ == "__main__":
    cost, sol, nodes = solve(verbose=True)
    print("instance:", INSTANCE_TOKEN)
    print("nodes explored:", nodes)
    print("optimal total cost:", cost)
    for j in JOBS:
        print(f"  {j} -> {sol[j]}  (cost {COST[j][sol[j]]})")
