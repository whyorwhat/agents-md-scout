"""
Clone locally some GitHub repositories in this folder.
The clone includes all git history.

To change repos, simply modify the REPOS list here (format "owner/repo")
Repo already cloned will be skipped.
"""
import subprocess
import sys
from pathlib import Path

# These repos have been selected according to docs/REPO_SELECTION.md
REPOS = [
    # Python
    "django/django",
    "sympy/sympy",
    "sphinx-doc/sphinx",
    # Go
    "caddyserver/caddy",
    "prometheus/prometheus",
    "gin-gonic/gin",
    "gohugoio/hugo",
    "hashicorp/terraform",
    # C / C++
    "redis/redis",
    "jqlang/jq",
    "micropython/micropython",
    "valkey-io/valkey",
    "fmtlib/fmt",
    "nlohmann/json",
]


def main():
    shallow = "--shallow" in sys.argv[1:]
    dest_root = Path(__file__).resolve().parent.parent / "repos"
    dest_root.mkdir(exist_ok=True)  # repos/ holds the clones

    failed = []
    for repo in REPOS:
        dest = dest_root / repo.split("/")[1]
        if dest.exists():
            print(f"[SKIP]  {repo}: already cloned into {dest}")
            continue

        cmd = ["git", "clone"]
        if shallow:
            cmd += ["--depth", "1"]
        cmd += [f"https://github.com/{repo}.git", str(dest)]

        print(f"[CLONING]  {repo} -> {dest}", flush=True)
        try:
            result = subprocess.run(cmd)
        except FileNotFoundError:
            sys.exit("Error: git not installed.")
        if result.returncode != 0:
            failed.append(repo)

    print()
    if failed:
        print("Failed:", ", ".join(failed))
        sys.exit(1)
    print(f"Done: {len(REPOS)} repo in {dest_root}")


if __name__ == "__main__":
    main()