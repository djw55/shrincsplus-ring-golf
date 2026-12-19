"""Emit Uniform2754HighEndpointTicks.lean from the review's published usedTicks column.
usage: python -I gen_ticks.py <CarrierStopEnd.csv> <out.lean>"""
import csv, sys
src, out = sys.argv[1], sys.argv[2]
W = {16: 0, 32: 1, 64: 2}
T = {}
for r in csv.DictReader(open(src)):
    k, n, j, m = W[int(r['width'])], int(r['q']), int(r['t']) - 1, min(int(r['m']), 11) - 3
    assert (k, n, j, m) not in T
    T[k, n, j, m] = int(r['usedTicks'])
assert all(0 <= k <= 2 and 29 <= n <= 77 and 26 <= j <= 35 and 0 <= m <= 8 for k, n, j, m in T)
total = sum(T.values())
def trim(xs, z):
    while xs and xs[-1] == z: xs.pop()
    return xs
def row(k, n, j):
    return trim([T.get((k, n, j, m), 0) for m in range(9)], 0)
def show(x):
    return '[' + ','.join(show(y) for y in x) + ']' if isinstance(x, list) else str(x)
blocks = []
for k in range(3):
    loads = trim([trim([row(k, n, j) for j in range(26, 36)], []) for n in range(29, 78)], [])
    blocks.append('  -- width index %d\n  [' % k + ',\n   '.join(show(l) for l in loads) + ']')
body = ',\n'.join(blocks)
tmpl = open(sys.argv[0].replace('gen_ticks.py', 'Ticks.template.lean'), encoding='utf-8').read()
open(out, 'w', newline='\n', encoding='utf-8').write(tmpl.replace('@@TABLE@@', body).replace('@@TOTAL@@', str(total)))
print('cells', len(T), 'total', total)
