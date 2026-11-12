"""Generate an AGENTS.md for one labeled repo using mini-swe-agent, giving it only GRAPH_REPORT.md.

Usage: python generator/generate_agents_md.py gin-gonic__gin-1805 [--model openai/gpt-6-luna]
"""
import argparse
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("instance")
    p.add_argument("--model", default="openai/gpt-6-luna")
    p.add_argument("--cost-limit", type=float, default=1.0)
    args = p.parse_args()

    report = ROOT / "data/labeled_graphs" / args.instance / "GRAPH_REPORT.md"
    out_dir = ROOT / "data/generated_agents_md" / args.instance
    out_dir.mkdir(parents=True, exist_ok=True)
    task = (Path(__file__).parent / "generate_agents_md.md").read_text()

    with tempfile.TemporaryDirectory(prefix="agentsmd_") as sandbox:
        shutil.copy(report, Path(sandbox) / "GRAPH_REPORT.md")
        subprocess.run(
            ["mini", "-m", args.model, "-t", task, "-y", "-l", str(args.cost_limit),
             "-o", str(out_dir / "trajectory.json")],
            cwd=sandbox, env=os.environ, check=False,
        )
        result = Path(sandbox) / "AGENTS.md"
        if result.exists():
            shutil.copy(result, out_dir / "AGENTS.md")
            print(f"Wrote {out_dir / 'AGENTS.md'}")
        else:
            print("Agent did not produce AGENTS.md; see trajectory.json")


if __name__ == "__main__":
    main()
