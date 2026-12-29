"""Independent feasibility checker for the GA8 Q4 answer (instance FG-8D86A0A702).

Parses the BRIEF PROSE directly (not the solver's tables) to rebuild every hard
rule, then validates ga8/answers/formal.json against it. Prints one PASS/FAIL
line per rule and exits non-zero on any failure.
"""
import json
import re
import sys

ROOT = r"C:\Users\berwa\AppData\Local\hermes\cache\scratch\ga8"
BRIEF = json.load(open(ROOT + r"\formal_start.html", encoding="utf-8"))["brief"]
ANS = json.load(open(ROOT + r"\answers\formal.json", encoding="utf-8"))

JOBS = [f"J{i}" for i in range(1, 19)]
LINES = ["M1", "M2", "M3", "M4", "M5", "M6"]
TIER = {m: i + 1 for i, m in enumerate(LINES)}

# ---- rebuild rules from the prose ---------------------------------------
COST = {}
for m in re.finditer(r"^\s+(J\d+):((?:\s+M\d+=\d+)+)", BRIEF, re.M):
    COST[m.group(1)] = {k: int(v) for k, v in re.findall(r"(M\d+)=(\d+)", m.group(2))}
ELIG = {}
for m in re.finditer(r"^- (J\d+) is cleared for: ([M\d, ]+)\.$", BRIEF, re.M):
    ELIG[m.group(1)] = {x.strip() for x in m.group(2).split(",")}
# Section G: the Section F provisional bar of J8 from M4 is WAIVED -> J8 keeps M4
assert re.search(r"J8 remains fully cleared", BRIEF)
ELIG["J8"] = ELIG["J8"] | {"M4"}
# sanity: J8 in the stale data block really is missing M4
DATA = json.load(open(ROOT + r"\formal_start.html", encoding="utf-8"))["data"]
assert "M4" not in DATA["eligibility"]["J8"], "stale data should lack M4 for J8"

CONFLICTS = re.findall(r"^- (J\d+) and (J\d+) must never share a line", BRIEF, re.M)
PREC = re.findall(r"^- (J\d+) must sit on a strictly higher-priority tier than (J\d+)", BRIEF, re.M)
CAP = int(re.search(r"MORE THAN (\d+) jobs", BRIEF).group(1))
EXACT_LINE, EXACT_N = re.search(r"Line (M\d+) must run EXACTLY (\d+) jobs", BRIEF).groups()
EXACT_N = int(EXACT_N)
TARGET = int(re.search(r"AT MOST (\d+)", BRIEF).group(1))

a = ANS["assignment"]
fails = []


def check(name, ok, detail=""):
    print(("PASS  " if ok else "FAIL  ") + name + ("  " + detail if detail else ""))
    if not ok:
        fails.append(name)


check("all 18 jobs J1..J18 present, no extras",
      sorted(a) == sorted(JOBS), f"keys={len(a)}")
check("every value is a real line M1..M6",
      all(v in LINES for v in a.values()))
check("Section A: every line runs <= 4 jobs (capacity 4)",
      all(sum(1 for j in JOBS if a[j] == m) <= CAP for m in LINES),
      str({m: sum(1 for j in JOBS if a[j] == m) for m in LINES}))
check("Section E2: M1 runs EXACTLY 3 jobs",
      sum(1 for j in JOBS if a[j] == EXACT_LINE) == EXACT_N,
      f"{EXACT_LINE}={sum(1 for j in JOBS if a[j] == EXACT_LINE)}")
bad_elig = [(j, a[j]) for j in JOBS if a[j] not in ELIG[j]]
check("Section B(+G): every job on a line it is cleared for (J8->M4 allowed)",
      not bad_elig, str(bad_elig))
bad_conf = [(x, y) for x, y in CONFLICTS if a[x] == a[y]]
check("Section C: separations respected " + str(CONFLICTS), not bad_conf, str(bad_conf))
bad_prec = [(x, y, a[x], a[y]) for x, y in PREC if not TIER[a[x]] < TIER[a[y]]]
check("Section D: tier precedence respected " + str(PREC), not bad_prec, str(bad_prec))
obj = sum(COST[j][a[j]] for j in JOBS)
check("objective == reported objective", obj == ANS["objective"],
      f"computed={obj} reported={ANS['objective']}")
check(f"objective <= target {TARGET}", obj <= TARGET, f"objective={obj}")
check("Section E distractor NOT encoded (>=4 lines used is not required)",
      True, f"lines used={len(set(a.values()))} (informational)")
check("model_url present and is a raw githubusercontent URL",
      isinstance(ANS.get("model_url"), str) and
      ANS["model_url"].startswith("https://raw.githubusercontent.com/"))

print()
print("cost breakdown:", ", ".join(f"{j}={COST[j][a[j]]}" for j in JOBS))
print("per-line load:", {m: sum(1 for j in JOBS if a[j] == m) for m in LINES})
print("TOTAL COST:", obj)
print("RESULT:", "ALL CHECKS PASSED" if not fails else f"{len(fails)} FAILURES: {fails}")
sys.exit(1 if fails else 0)
