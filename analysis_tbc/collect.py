"""Collect one row per (condition, run, issue) from all solver runs and check them.
Usage: python3 -I collect.py PROJECT_ROOT OUT_JSON"""
import hashlib, json, sys
from pathlib import Path
from collections import Counter
proj = Path(sys.argv[1]); root = proj / "data/solver_runs_cluster/Qwen3.6-27B"
rows, problems = [], []
for cond in ("no_agents_md", "agents_md"):
    for rd in sorted((root / cond).glob("run_*")):
        n = int(rd.name.split("_")[1])
        for d in sorted(p for p in rd.iterdir() if p.is_dir()):
            run = json.loads((d / "RUN.json").read_text()); ev = json.loads((d / "EVAL.json").read_text())
            if run["run"] != n or run["condition"] != cond or run["instance_id"] != d.name or not run["final"]:
                problems.append((cond, n, d.name, "RUN.json mismatch/not final"))
            if ev.get("infra_failure") or ev.get("timed_out"):
                problems.append((cond, n, d.name, f"eval infra {ev.get('infra_failure')} timeout {ev.get('timed_out')}"))
            if cond == "agents_md":
                sha = hashlib.sha256((proj / run["agents_md"].replace("data/generated_agents_md/", "data/generated_agents_md_cluster/")).read_bytes()).hexdigest()
                if sha != run["agents_md_sha256"]: problems.append((cond, n, d.name, "sha mismatch"))
            traj = d / "trajectory.json"; size = traj.stat().st_size
            m = json.loads(traj.read_text())["messages"]
            u = m[1]["content"]; u = u if isinstance(u, str) else json.dumps(u)
            if cond == "agents_md":
                prompt_ok = "1. Read /testbed/AGENTS.md" in u and "1. Analyze the codebase" not in u
            else:
                prompt_ok = "AGENTS.md" not in u and "1. Analyze the codebase by finding and reading relevant files" in u
            step = 0; first = None; reads = 0; timeouts = 0
            for x in m:
                if x.get("role") == "assistant":
                    step += 1
                    cmds = " ".join(json.loads(t["function"]["arguments"]).get("command", "")
                                    for t in (x.get("tool_calls") or []) if t.get("function"))
                    if "AGENTS.md" in cmds:
                        reads += 1
                        if first is None: first = step
            patch = (d / "patch.diff").read_text() if (d / "patch.diff").exists() else ""
            rows.append(dict(cond=cond, run=n, iid=d.name, lang=run["language"], repo=run["repo"],
                             resolved=bool(ev["resolved"]), exit=run["exit_status"], submitted=run["submitted"],
                             patch_lines=run["patch_lines"], steps=run["steps"], tok_in=run["prompt_tokens"],
                             tok_out=run["completion_tokens"], dur=run["duration_s"], size=size,
                             prompt_ok=prompt_ok, first=first, agents_cmds=reads,
                             agents_in_patch="AGENTS.md" in patch, applied=ev.get("patch_successfully_applied")))
json.dump(rows, open(sys.argv[2], "w"))
c = Counter((r["cond"], r["run"]) for r in rows)
print("rows per folder:", dict(sorted(c.items())))
print("issues per folder identical:", len({frozenset(r["iid"] for r in rows if (r["cond"], r["run"]) == k) for k in c}) == 1)
print("problems:", problems)
print("prompt ok:", Counter((r["cond"], r["prompt_ok"]) for r in rows))
print("AGENTS.md in patch:", sum(r["agents_in_patch"] for r in rows))
print("exit:", sorted(Counter((r["cond"], r["exit"]) for r in rows).items()))
print("largest:", [(r["cond"], r["run"], r["iid"], round(r["size"]/1e6)) for r in sorted(rows, key=lambda r: -r["size"])[:6]])
