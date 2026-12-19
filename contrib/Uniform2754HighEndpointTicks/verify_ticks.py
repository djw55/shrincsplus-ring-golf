"""Verify Claudia's Uniform2754HighEndpointTicks.lean data against the source CSV.

Checks:
1. Claudia's index map (assert-unique) vs original generator's += (sum) aggregation.
2. Duplicate-cell detection.
3. Cell count, total ticks.
4. Byte-identical regeneration via gen_ticks.py.
"""
import csv, hashlib, subprocess, sys, os
from collections import defaultdict

CSV = r"C:/Temp/vibin/fafo/ringgolf/data/Uniform2754ChainRepairPhysicalCarrierStopEnd.csv"
DRAFT = r"C:/Temp/vibin/workers/drafts/Uniform2754HighEndpointTicks.lean"
GEN = r"C:/Temp/vibin/workers/drafts/gen_ticks.py"

W = {16: 0, 32: 1, 64: 2}
T = {}          # Claudia's map: assert unique
sumT = defaultdict(int)  # original generator's map: += sum

rows = list(csv.DictReader(open(CSV, newline='')))
for r in rows:
    k = W[int(r['width'])]
    n = int(r['q'])
    j = int(r['t']) - 1
    m = min(int(r['m']), 11) - 3
    tk = int(r['usedTicks'])
    # Claudia's uniqueness assumption
    if (k, n, j, m) in T:
        print(f"DUPLICATE CELL at (k={k}, n={n}, j={j}, m={m}): existing {T[(k,n,j,m)]} vs new {tk}")
    else:
        T[(k, n, j, m)] = tk
    # Original generator's += aggregation
    sumT[(k, n, j, m)] += tk

print(f"rows              : {len(rows)}")
print(f"unique cells (T)  : {len(T)}")
print(f"aggregated (sumT) : {len(sumT)}")
print(f"claudia total     : {sum(T.values())}")
print(f"aggregated total  : {sum(sumT.values())}")

# any difference between unique and aggregated maps?
diffs = {k: (T[k], sumT[k]) for k in set(T) | set(sumT) if T.get(k) != sumT.get(k)}
print(f"unique-vs-sum diffs: {len(diffs)}")
for k, v in list(diffs.items())[:10]:
    print("  ", k, v)

# index-range sanity
ok = all(0 <= k <= 2 and 29 <= n <= 77 and 26 <= j <= 35 and 0 <= m <= 8 for k, n, j, m in T)
print(f"index ranges ok   : {ok}")

# regenerate and compare byte-for-byte
out = r"C:/Temp/vibin/workers/drafts/verify_regenerated.lean"
p = subprocess.run([sys.executable, "-I", GEN, CSV, out], capture_output=True, text=True)
print("gen stdout        :", p.stdout.strip())
print("gen stderr        :", p.stderr.strip())
if os.path.exists(out):
    a = hashlib.sha256(open(DRAFT, 'rb').read()).hexdigest()
    b = hashlib.sha256(open(out, 'rb').read()).hexdigest()
    print(f"draft sha256      : {a}")
    print(f"regen  sha256     : {b}")
    print(f"byte-identical    : {a == b}")
else:
    print("regeneration FAILED - no output file")
