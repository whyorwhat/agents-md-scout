"""Compare the two conditions over all repetitions. Usage: python3 -I analyze.py ALL_JSON"""
import json, sys, random
from math import comb
from collections import Counter, defaultdict
from statistics import mean, median
rows = json.load(open(sys.argv[1]))
A, B = "no_agents_md", "agents_md"
R = sorted({r["run"] for r in rows})
idx = {(r["cond"], r["run"], r["iid"]): r for r in rows}
iids = sorted({r["iid"] for r in rows}); lang = {r["iid"]: r["lang"] for r in rows}
langs = sorted(set(lang.values()))
def binom2(k, n):  # exact two-sided sign/McNemar test
    if n == 0: return 1.0
    p = sum(comb(n, i) for i in range(0, min(k, n - k) + 1)) / 2 ** n * 2
    return min(1.0, p)
def k(cond, i): return sum(idx[(cond, n, i)]["resolved"] for n in R)
print("== resolved per run (of 134)")
for c in (A, B):
    per = [sum(idx[(c, n, i)]["resolved"] for i in iids) for n in R]
    print(f"  {c:13} " + "  ".join(f"run{n} {v}" for n, v in zip(R, per)) + f"  mean {mean(per):.1f} ({mean(per)/134:.1%})")
print("\n== per language: mean resolved per run (rate)")
for L in langs:
    ii = [i for i in iids if lang[i] == L]
    s = "  ".join(f"{c}: " + "/".join(str(sum(idx[(c, n, i)]['resolved'] for i in ii)) for n in R) +
                  f" = {mean(sum(idx[(c, n, i)]['resolved'] for i in ii) for n in R)/len(ii):.1%}" for c in (A, B))
    print(f"  {L:6} n={len(ii):3}  {s}")
print("\n== McNemar per run (same run index, paired by issue)")
for n in R:
    b = sum(idx[(A, n, i)]["resolved"] and not idx[(B, n, i)]["resolved"] for i in iids)
    c_ = sum(idx[(B, n, i)]["resolved"] and not idx[(A, n, i)]["resolved"] for i in iids)
    print(f"  run{n}: only without {b}, only with {c_}, p = {binom2(min(b, c_), b + c_):.3f}")
print("\n== noise: same condition, different runs (only in run x vs only in run y)")
for c in (A, B):
    for x, y in ((1, 2), (1, 3), (2, 3)):
        b = sum(idx[(c, x, i)]["resolved"] and not idx[(c, y, i)]["resolved"] for i in iids)
        c_ = sum(idx[(c, y, i)]["resolved"] and not idx[(c, x, i)]["resolved"] for i in iids)
        print(f"  {c:13} run{x} vs run{y}: {b} vs {c_}  (differing {b + c_})")
print("\n== per issue: runs resolved out of 3")
d = {i: k(B, i) - k(A, i) for i in iids}
for c in (A, B): print(f"  {c:13} distribution of k:", dict(sorted(Counter(k(c, i) for i in iids).items())))
print("  difference with - without:", dict(sorted(Counter(d.values()).items())))
pos = sum(v > 0 for v in d.values()); neg = sum(v < 0 for v in d.values())
print(f"  sign test: better with {pos}, better without {neg}, p = {binom2(min(pos, neg), pos + neg):.3f}")
rng = random.Random(0); obs = sum(d.values()); nz = [v for v in d.values() if v]
perm = sum(abs(sum(v if rng.random() < .5 else -v for v in nz)) >= abs(obs) for _ in range(100000)) / 100000
print(f"  paired permutation (sign-flip per issue): sum of differences {obs}, p = {perm:.3f}")
boot = []
for _ in range(20000):
    s = [rng.choice(iids) for _ in iids]
    boot.append(sum(d[i] for i in s) / (3 * len(s)))
boot.sort()
print(f"  rate difference with - without: {obs/(3*134):+.1%}, 95% bootstrap CI over issues [{boot[500]:+.1%}, {boot[19499]:+.1%}]")
for L in langs:
    ii = [i for i in iids if lang[i] == L]; p_ = sum(d[i] > 0 for i in ii); n_ = sum(d[i] < 0 for i in ii)
    print(f"    {L:6}: diff {sum(d[i] for i in ii)/(3*len(ii)):+.1%}, better with {p_}, better without {n_}, sign p = {binom2(min(p_, n_), p_ + n_):.3f}")
print("  issues clearly better with (diff >= 2):", sorted(i for i in iids if d[i] >= 2))
print("  issues clearly better without (diff <= -2):", sorted(i for i in iids if d[i] <= -2))
print("\n== exit status per condition (402 runs each)")
for c in (A, B): print(f"  {c:13}", dict(Counter(r["exit"] for r in rows if r["cond"] == c)))
print("  ContextWindow by language:", {c: dict(Counter(r["lang"] for r in rows if r["cond"] == c and r["exit"] == "ContextWindowExceededError")) for c in (A, B)})
print("\n== cost per run (mean / median)")
for f, s in (("steps", 1), ("tok_in", 1e6), ("tok_out", 1e3), ("dur", 60)):
    print(f"  {f:8}", "  ".join(f"{c}: {mean(r[f] for r in rows if r['cond'] == c)/s:6.2f} / {median(r[f] for r in rows if r['cond'] == c)/s:6.2f}" for c in (A, B)))
for L in langs:
    print(f"  {L:6} steps", "  ".join(f"{c}: {mean(r['steps'] for r in rows if r['cond'] == c and r['lang'] == L):5.1f}" for c in (A, B)),
          " tok_in M", "  ".join(f"{c}: {mean(r['tok_in'] for r in rows if r['cond'] == c and r['lang'] == L)/1e6:5.2f}" for c in (A, B)))
# paired per issue: mean over runs
ds = [mean(idx[(B, n, i)]["steps"] for n in R) - mean(idx[(A, n, i)]["steps"] for n in R) for i in iids]
dt = [mean(idx[(B, n, i)]["tok_in"] for n in R) / max(1, mean(idx[(A, n, i)]["tok_in"] for n in R)) for i in iids]
print(f"  per issue (mean of 3 runs): steps with - without median {median(ds):+.1f}, more steps with in {sum(x > 0 for x in ds)} of 134;"
      f" input tokens ratio median {median(dt):.2f}")
print("\n== reading AGENTS.md (agents_md runs)")
for n in R:
    rr = [idx[(B, n, i)] for i in iids]
    f = [r["first"] for r in rr if r["first"]]
    print(f"  run{n}: read {len(f)}/134, by step 3 {sum(x <= 3 for x in f)}, median first step {median(f)}")
rd = Counter(sum(idx[(B, n, i)]["first"] is not None for n in R) for i in iids)
print("  issues by number of runs that read it (0-3):", dict(sorted(rd.items())))
for L in langs:
    rr = [r for r in rows if r["cond"] == B and r["lang"] == L]
    print(f"    {L:6}: read in {sum(r['first'] is not None for r in rr)}/{len(rr)} runs")
rr = [r for r in rows if r["cond"] == B]
for label, sel in (("read", lambda r: r["first"] is not None), ("never read", lambda r: r["first"] is None)):
    xs = [r for r in rr if sel(r)]
    paired = [idx[(A, r["run"], r["iid"])]["resolved"] for r in xs]
    print(f"  {label:10}: {len(xs)} runs, resolved {sum(r['resolved'] for r in xs)/len(xs):.1%};"
          f" same issue and run without the file: {sum(paired)/len(paired):.1%}")
