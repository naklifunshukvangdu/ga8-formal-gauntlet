# GA8 Q4 — The Formaliser's Gauntlet (instance FG-8D86A0A702)

MERIDIAN LOGISTICS night-shift assignment: 18 jobs `J1..J18` onto 6 packing lines
`M1..M6`, minimising total running cost.

## Files

| file | what it is |
|---|---|
| `model.py` | the solver model: reconciled constraints + pure-Python branch-and-bound (constraint propagation, no external solver library) |
| `verify.py` | independent checker: re-parses the brief prose, validates an answer against every hard rule |
| `brute.py` | exhaustive optimality proof: enumerates the full 11,943,936-combination Cartesian product of the eligibility domains |

## Reconciled constraints (brief governs; Sections F–G waive the stale data block)

- **A** capacity: every line runs at most 4 jobs.
- **B** clearance per job; `J8` is cleared for `M2, M3, M4, M5` (Section G waives the
  Section F provisional bar of `J8` from `M4`; the stale `data` snapshot omits `M4`).
- **C** separations: `(J16,J2) (J16,J18) (J16,J8) (J11,J2) (J14,J16)` never share a line.
- **D** tier precedence (tier `M1`=1 … `M6`=6, lower = higher priority):
  `J17<J2`, `J14<J2`, `J4<J10`, `J17<J8`.
- **E** distractor ("use at least four lines") — not encoded.
- **E2** exact cardinality: `M1` runs **exactly** 3 jobs.
- **Objective** minimise total cost, target ≤ 28.

## Result

```
python model.py    # optimal total cost: 28, nodes explored: 26
python verify.py   # ALL CHECKS PASSED
python brute.py    # OPTIMUM: 28, number of optimal solutions: 1, feasible count: 20522
```

Optimal assignment (unique):

```
J1->M4 J2->M4 J3->M2 J4->M1 J5->M4 J6->M5 J7->M3 J8->M4 J9->M6
J10->M3 J11->M6 J12->M1 J13->M1 J14->M3 J15->M5 J16->M2 J17->M2 J18->M5
```

Per-line load: `M1=3 M2=3 M3=3 M4=4 M5=3 M6=2`. Total cost **28**.
