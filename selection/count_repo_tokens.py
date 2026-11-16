"""
Estimate how many tokens it takes to pass each cloned repo to the generator LLM (MODEL below),
and what that costs as input, then write the result to data/repo_tokens.csv.

The price and the context limit of the model are read from LiteLLM's public price table, so
changing MODEL is enough to get the numbers of another model.

The repos are the ones in data/selected_issues.csv, cloned in repos/ (see selection/clone_repos.py).
The files counted are the ones tracked by git at the current checkout (not at each issue's
base_commit), so the numbers are an approximation.

Tokens are split in: tests, docs, and code (everything else). Binary files are skipped.

Requires tiktoken (pip install tiktoken).

Usage:
    python3 selection/count_repo_tokens.py
"""
import csv
import json
import subprocess
import urllib.request
from pathlib import Path

import tiktoken

ROOT = Path(__file__).resolve().parent.parent
ISSUES = ROOT / "data" / "selected_issues.csv"
OUT = ROOT / "data" / "repo_tokens.csv"

MODEL = "gpt-6-luna"
# tiktoken cannot map gpt-6-luna to a tokenizer (encoding_for_model raises KeyError), so we use
# o200k_base (GPT-4o family) as an estimate: the real count may differ by 10-20%.
ENCODING = "o200k_base"
PRICES_URL = "https://raw.githubusercontent.com/BerriAI/litellm/main/model_prices_and_context_window.json"
LONG_CONTEXT = 272_000  # above this many input tokens the whole request is billed at the higher rate

TEST_DIRS = {"test", "tests", "testdata", "testing", "__tests__", "spec", "specs"}
DOC_DIRS = {"doc", "docs", "documentation"}
DOC_EXT = {".md", ".rst", ".txt", ".adoc"}
TEST_SUFFIXES = ("_test.go", "_test.py", "_test.c", "_test.cc", "_test.cpp", ".test.js", ".test.ts")


def load_prices(model):
    with urllib.request.urlopen(PRICES_URL) as resp:
        return json.load(resp)[model]


def calculate_costs(input_tokens, output_tokens, prices):
    """USD cost of one request, with the higher rate above LONG_CONTEXT input tokens."""
    tier = "_above_272k_tokens" if input_tokens > LONG_CONTEXT else ""
    return {
        "input_cost": input_tokens * prices["input_cost_per_token" + tier],
        "output_cost": output_tokens * prices["output_cost_per_token" + tier],
    }


def kind(path):
    parts = path.lower().split("/")
    name = parts[-1]
    if (set(parts[:-1]) & TEST_DIRS) or name.startswith("test_") or name.endswith(TEST_SUFFIXES):
        return "tests"
    if (set(parts[:-1]) & DOC_DIRS) or Path(name).suffix in DOC_EXT:
        return "docs"
    return "code"


def count_repo(repo_dir, enc):
    out = subprocess.run(["git", "ls-files", "-z"], cwd=repo_dir, capture_output=True, check=True).stdout
    tokens = {"code": 0, "tests": 0, "docs": 0}
    files = skipped = 0
    for rel in out.decode(errors="ignore").split("\0"):
        path = repo_dir / rel
        if not rel or path.is_symlink() or not path.is_file():
            continue
        data = path.read_bytes()
        if b"\0" in data[:8192]:  # binary
            skipped += 1
            continue
        # encode_ordinary: files may contain text like "<|endoftext|>", which must not be read as a special token
        tokens[kind(rel)] += len(enc.encode_ordinary(data.decode(errors="ignore")))
        files += 1
    return files, skipped, tokens


def main():
    with open(ISSUES) as f:
        repos = sorted({row["repo"] for row in csv.DictReader(f)})
    enc = tiktoken.get_encoding(ENCODING)
    prices = load_prices(MODEL)
    max_input = prices["max_input_tokens"]

    rows = []
    for repo in repos:
        repo_dir = ROOT / "repos" / repo.split("/")[1]
        if not repo_dir.exists():
            print(f"[SKIP] {repo}: not cloned in {repo_dir}")
            continue
        files, skipped, t = count_repo(repo_dir, enc)
        total = sum(t.values())
        rows.append({
            "repo": repo, "files": files, "binary_files_skipped": skipped,
            "tokens_total": total, "tokens_code": t["code"], "tokens_tests": t["tests"], "tokens_docs": t["docs"],
            "cost_total_usd": round(calculate_costs(total, 0, prices)["input_cost"], 4),
            "cost_code_usd": round(calculate_costs(t["code"], 0, prices)["input_cost"], 4),
            "fits_context_total": total <= max_input,
            "fits_context_code": t["code"] <= max_input,
        })
        print(f"{repo:28s}{total:>14,d} tokens total{t['code']:>14,d} code")

    with open(OUT, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nWrote {len(rows)} repos to {OUT}")
    print(f"Model {MODEL}, encoding {ENCODING}, max input {max_input:,} tokens, "
          f"input ${prices['input_cost_per_token'] * 1e6:g}/1M tokens "
          f"(${prices['input_cost_per_token_above_272k_tokens'] * 1e6:g}/1M above {LONG_CONTEXT:,}). "
          "Cost = one full pass of the repo as input.")


if __name__ == "__main__":
    main()
