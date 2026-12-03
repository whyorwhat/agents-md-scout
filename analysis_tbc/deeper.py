import json, sys
from math import comb
from collections import Counter, defaultdict
from statistics import mean, median
rows = json.load(open(sys.argv[1])); A, B = "no_agents_md", "agents_md"; R = (1, 2, 3)
idx = {(r["cond"], r["run"], r["iid"]): r for r in rows}; iids = sorted({r["iid"] for r in rows})
def binom2(k, n): return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(k, n - k) + 1)) / 2 ** n)
print("== per repo: resolved runs (of 3 x issues), without -> with")
by = defaultdict(list)
for i in iids: by[(idx[(A, 1, i)]["lang"], idx[(A, 1, i)]["repo"])].append(i)
for (L, repo), ii in sorted(by.items()):
    a = sum(idx[(A, n, i)]["resolved"] for n in R for i in ii); b = sum(idx[(B, n, i)]["resolved"] for n in R for i in ii)
    rd = sum(idx[(B, n, i)]["first"] is not None for n in R for i in ii)
    print(f"  {L:6} {repo:28} issues {len(ii):2}  {a:3} -> {b:3}  ({b - a:+d})  read {rd}/{3*len(ii)}")
print("\n== ContextWindowExceeded, paired by (issue, run)")
cw = lambda c, n, i: idx[(c, n, i)]["exit"] == "ContextWindowExceededError"
b = sum(cw(B, n, i) and not cw(A, n, i) for n in R for i in iids); a = sum(cw(A, n, i) and not cw(B, n, i) for n in R for i in iids)
print(f"  only with file {b}, only without {a}, p = {binom2(min(a, b), a + b):.3f}")
for r in sorted((r for r in rows if r["cond"] == B and r["exit"] == "ContextWindowExceededError"), key=lambda r: r["iid"]):
    print(f"   {r['iid']:32} run{r['run']} steps {r['steps']:2} first read {r['first']}  without: {idx[(A, r['run'], r['iid'])]['exit']}")
print("\n== effect within read / not read runs (paired with same issue+run without the file)")
for label, sel in (("read", lambda r: r["first"] is not None), ("read by step 3", lambda r: r["first"] is not None and r["first"] <= 3), ("never read", lambda r: r["first"] is None)):
    xs = [r for r in rows if r["cond"] == B and sel(r)]
    w = sum(r["resolved"] and not idx[(A, r["run"], r["iid"])]["resolved"] for r in xs)
    l = sum(idx[(A, r["run"], r["iid"])]["resolved"] and not r["resolved"] for r in xs)
    print(f"  {label:15} {len(xs):3} runs: only with {w}, only without {l}, p = {binom2(min(w, l), w + l):.3f}")
print("\n== how the file is read: commands with AGENTS.md per run that read it")
xs = [r for r in rows if r["cond"] == B and r["first"]]
print("  ", dict(sorted(Counter(min(r["agents_cmds"], 5) for r in xs).items())), "(5 = 5+)")
