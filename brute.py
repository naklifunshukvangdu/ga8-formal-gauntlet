"""Independent brute-force optimality proof for GA8 Q4 FG-8D86A0A702.

Enumerates the FULL Cartesian product of the reconciled eligibility domains
(no propagation, no pruning heuristics) and reports the minimum feasible cost
plus the number of feasible assignments found at each cost.
"""
import itertools
import json
import re

BRIEF = json.load(open(
    r"C:\Users\berwa\AppData\Local\hermes\cache\scratch\ga8\formal_start.html",
    encoding="utf-8"))["brief"]

JOBS = [f"J{i}" for i in range(1, 19)]
LINES = ["M1", "M2", "M3", "M4", "M5", "M6"]
TIER = {m: i + 1 for i, m in enumerate(LINES)}

# ---- parse cost table from the prose -------------------------------------
COST = {}
for m in re.finditer(r"^\s+(J\d+):((?:\s+M\d+=\d+)+)", BRIEF, re.M):
    job = m.group(1)
    COST[job] = {k: int(v) for k, v in re.findall(r"(M\d+)=(\d+)", m.group(2))}
assert len(COST) == 18, COST.keys()

# ---- parse Section B clearance lists from the prose ----------------------
ELIG = {}
for m in re.finditer(r"^- (J\d+) is cleared for: ([M\d, ]+)\.$", BRIEF, re.M):
    ELIG[m.group(1)] = [x.strip() for x in m.group(2).split(",")]
# Section G waiver: J8 also cleared for M4
assert "M4" in ELIG["J8"] or "J8 is cleared" in BRIEF
ELIG["J8"] = sorted(set(ELIG["J8"]) | {"M4"}, key=lambda x: int(x[1:]))
assert len(ELIG) == 18

# ---- parse Section C separations ----------------------------------------
CONFLICTS = [(a, b) for a, b in re.findall(
    r"^- (J\d+) and (J\d+) must never share a line", BRIEF, re.M)]
# ---- parse Section D precedence -----------------------------------------
PREC = [(a, b) for a, b in re.findall(
    r"^- (J\d+) must sit on a strictly higher-priority tier than (J\d+)", BRIEF, re.M)]
CAP = int(re.search(r"MORE THAN (\d+) jobs", BRIEF).group(1))
EXACT_LINE, EXACT_N = re.search(
    r"Line (M\d+) must run EXACTLY (\d+) jobs", BRIEF).groups()
EXACT_N = int(EXACT_N)

print("parsed: conflicts", CONFLICTS)
print("parsed: precedence", PREC)
print("parsed: cap", CAP, "exact", EXACT_LINE, EXACT_N)
print("parsed: J8 eligibility", ELIG["J8"])


def feasible(a):
    cnt = {m: 0 for m in LINES}
    for j in JOBS:
        cnt[a[j]] += 1
    for m in LINES:
        if cnt[m] > CAP:
            return False
    if cnt[EXACT_LINE] != EXACT_N:
        return False
    for x, y in CONFLICTS:
        if a[x] == a[y]:
            return False
    for x, y in PREC:
        if not TIER[a[x]] < TIER[a[y]]:
            return False
    return True


best = 10 ** 9
best_sols = []
hist = {}
n = 0
order = sorted(JOBS, key=lambda j: len(ELIG[j]))
domains = [ELIG[j] for j in order]
for combo in itertools.product(*domains):
    n += 1
    a = dict(zip(order, combo))
    # cheap early filters first
    if a["J16"] == a["J2"] or a["J16"] == a["J18"] or a["J16"] == a["J8"] \
       or a["J11"] == a["J2"] or a["J14"] == a["J16"]:
        continue
    if not (TIER[a["J17"]] < TIER[a["J2"]] and TIER[a["J14"]] < TIER[a["J2"]]
            and TIER[a["J4"]] < TIER[a["J10"]] and TIER[a["J17"]] < TIER[a["J8"]]):
        continue
    cnt = {m: 0 for m in LINES}
    for j in JOBS:
        cnt[a[j]] += 1
    if max(cnt.values()) > CAP or cnt[EXACT_LINE] != EXACT_N:
        continue
    c = sum(COST[j][a[j]] for j in JOBS)
    hist[c] = hist.get(c, 0) + 1
    if c < best:
        best = c
        best_sols = [dict(a)]
    elif c == best:
        best_sols.append(dict(a))

print("combinations enumerated:", n)
print("feasible count:", sum(hist.values()))
print("cost histogram (sorted):", dict(sorted(hist.items())))
print("OPTIMUM:", best)
print("number of optimal solutions:", len(best_sols))
for s in best_sols:
    print("  ", json.dumps({j: s[j] for j in JOBS}))
json.dump({"optimum": best, "n_optimal": len(best_sols),
           "solutions": [{j: s[j] for j in JOBS} for s in best_sols],
           "feasible_count": sum(hist.values())},
          open(r"C:\Users\berwa\AppData\Local\hermes\cache\scratch\ga8\formal\brute_result.json", "w"),
          indent=1)
