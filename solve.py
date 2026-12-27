# Instance: FG-F92209FC09
# Solver: Z3 (SMT / Optimization)
# Reconciled from prose brief:
# - Section A: capacity <= 4 jobs per line
# - Section B + G: J13 IS cleared for M2 (Section F waived; stale data block overridden)
# - Section C: separations (cannot share a line)
# - Section D: strict tier precedence (lower tier number)
# - Section E: distractor (ignored)
# - Section E2: M1 runs EXACTLY 3 jobs

import json
from z3 import Optimize, Int, Sum, If, sat

INSTANCE = "FG-F92209FC09"
LINES = ["M1", "M2", "M3", "M4", "M5", "M6"]
JOBS = [f"J{i}" for i in range(1, 19)]

COST = {
    "J1":  {"M1": 12, "M2": 11, "M3": 13, "M4": 2,  "M5": 7,  "M6": 13},
    "J2":  {"M1": 9,  "M2": 8,  "M3": 13, "M4": 11, "M5": 3,  "M6": 12},
    "J3":  {"M1": 7,  "M2": 12, "M3": 7,  "M4": 3,  "M5": 13, "M6": 13},
    "J4":  {"M1": 13, "M2": 11, "M3": 10, "M4": 1,  "M5": 8,  "M6": 11},
    "J5":  {"M1": 2,  "M2": 10, "M3": 13, "M4": 10, "M5": 12, "M6": 13},
    "J6":  {"M1": 2,  "M2": 12, "M3": 10, "M4": 7,  "M5": 13, "M6": 13},
    "J7":  {"M1": 7,  "M2": 12, "M3": 9,  "M4": 7,  "M5": 8,  "M6": 3},
    "J8":  {"M1": 1,  "M2": 7,  "M3": 9,  "M4": 11, "M5": 11, "M6": 11},
    "J9":  {"M1": 11, "M2": 1,  "M3": 7,  "M4": 11, "M5": 13, "M6": 11},
    "J10": {"M1": 7,  "M2": 1,  "M3": 2,  "M4": 12, "M5": 13, "M6": 11},
    "J11": {"M1": 9,  "M2": 12, "M3": 2,  "M4": 12, "M5": 13, "M6": 8},
    "J12": {"M1": 13, "M2": 12, "M3": 11, "M4": 12, "M5": 7,  "M6": 1},
    "J13": {"M1": 13, "M2": 1,  "M3": 10, "M4": 10, "M5": 8,  "M6": 12},
    "J14": {"M1": 7,  "M2": 7,  "M3": 10, "M4": 8,  "M5": 1,  "M6": 7},
    "J15": {"M1": 8,  "M2": 9,  "M3": 3,  "M4": 12, "M5": 7,  "M6": 12},
    "J16": {"M1": 9,  "M2": 7,  "M3": 9,  "M4": 8,  "M5": 1,  "M6": 11},
    "J17": {"M1": 10, "M2": 1,  "M3": 13, "M4": 10, "M5": 9,  "M6": 10},
    "J18": {"M1": 12, "M2": 1,  "M3": 11, "M4": 8,  "M5": 12, "M6": 13},
}

# Reconciled Section B + Section G (J13 includes M2!)
ELIGIBILITY = {
    "J1":  ["M3", "M4", "M6"],
    "J2":  ["M1", "M5", "M6"],
    "J3":  ["M3", "M4"],
    "J4":  ["M3", "M4", "M5"],
    "J5":  ["M1", "M2", "M4", "M5"],
    "J6":  ["M1", "M5", "M6"],
    "J7":  ["M1", "M6"],
    "J8":  ["M1", "M3", "M4", "M6"],
    "J9":  ["M2", "M4", "M5"],
    "J10": ["M2", "M3"],
    "J11": ["M3", "M5", "M6"],
    "J12": ["M1", "M2", "M5", "M6"],
    "J13": ["M1", "M2", "M4"],  # Section G waives Section F
    "J14": ["M5", "M6"],
    "J15": ["M1", "M3", "M5", "M6"],
    "J16": ["M2", "M3", "M5"],
    "J17": ["M2", "M3", "M4", "M5"],
    "J18": ["M2", "M3", "M4", "M6"],
}

# Section C: Separations
CONFLICTS = [
    ("J3", "J6"),
    ("J5", "J7"),
    ("J1", "J11"),
    ("J17", "J3"),
    ("J13", "J3"),
]

# Section D: Tier precedence (strictly lower tier number: 1 < 2 < 3 < 4 < 5 < 6)
PRECEDENCE = [
    ("J9", "J2"),
    ("J6", "J3"),
    ("J18", "J7"),
    ("J9", "J7"),
]

line_to_idx = {m: i + 1 for i, m in enumerate(LINES)}
idx_to_line = {i + 1: m for i, m in enumerate(LINES)}

opt = Optimize()
x = {j: Int(f"assign_{j}") for j in JOBS}

# Section B + G: Clearances (each job assigned to exactly one eligible line)
for j in JOBS:
    allowed = [x[j] == line_to_idx[m] for m in ELIGIBILITY[j]]
    opt.add(Sum([If(c, 1, 0) for c in allowed]) == 1)

# Section A: Line capacity <= 4
for m in LINES:
    mi = line_to_idx[m]
    opt.add(Sum([If(x[j] == mi, 1, 0) for j in JOBS]) <= 4)

# Section E2: Exact cardinality — M1 runs EXACTLY 3 jobs
opt.add(Sum([If(x[j] == line_to_idx["M1"], 1, 0) for j in JOBS]) == 3)

# Section C: Separations
for a, b in CONFLICTS:
    opt.add(x[a] != x[b])

# Section D: Strict tier precedence
for a, b in PRECEDENCE:
    opt.add(x[a] < x[b])

# Objective: minimize total running cost
total_cost = Sum([
    If(x[j] == line_to_idx[m], COST[j][m], 0)
    for j in JOBS
    for m in ELIGIBILITY[j]
])
opt.minimize(total_cost)

assert opt.check() == sat, "Model is UNSAT!"
model = opt.model()

assignment = {j: idx_to_line[model[x[j]].as_long()] for j in JOBS}
objective = sum(COST[j][assignment[j]] for j in JOBS)

output = {
    "assignment": assignment,
    "objective": objective,
    "model_url": "https://raw.githubusercontent.com/24f3003274-RISHABH/formaliser-gauntlet/main/solve.py",
}
print(json.dumps(output, indent=2))
