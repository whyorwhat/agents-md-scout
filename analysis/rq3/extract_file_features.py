"""Accuracy and features of the generated files (RQ3), one row per issue, read from the files and the repositories.

For each issue it reads the generated file (data/generated_agents_md_cluster/ISSUE/AGENTS.md) and the repository at the
issue's base commit (the clones in repos/, with `git ls-tree` and `git show`: nothing is checked out), and writes
analysis/rq3/file_features.csv with:
- lines, words: the length of the file
- listed_commands, listed_paths: the commands and paths listed in the file, extracted as in RQ2
  (analysis/rq2/extract_file_use.py: a symbol or test after a path is removed)
- existing_paths, path_exists_share: the listed paths that exist at the base commit, as a file or a folder
- listed_symbols, existing_symbols: the paths written with a symbol or test after them (`sympy/core/basic.py:Basic`,
  `tests/test_intl.py::test_x`, `src/t_string.c:setCommand`; not line numbers such as `mod.txt:11`) whose symbol, the
  last name after the path, appears in that file at the base commit
- readme_overlap: the share of the file's word 4-grams that are in the repository's guides for people, README and
  CONTRIBUTING (in the root or in .github/), at the base commit: the 4-gram precision of BLEU (Lecture 07, slide 20),
  with the file as the candidate and the guides as the reference (words: lower case letters, digits and _)
- guide_words, brevity_penalty: the words of the guides, and the brevity penalty that BLEU would apply to the file
  (exp(1 - guide words / file words) when the file is shorter); not used in readme_overlap, see the report
- readme_overlap_other: the same with the guides of the other repositories of the same language (mean over them),
  the overlap expected by chance (common phrases such as `go test`)
- commands_in_guides: the share of the listed commands that appear whole in the guides (spaces normalized)
- lists_gold_file: 1 if a listed path is a file of the reference patch (field `patch` of the issue). The generator did
  not see the issue, so this is whether its code map happens to cover the code to change.

It also writes analysis/rq3/missing_paths.csv, the listed paths that do not exist at the base commit, to read by hand.

Usage, from the repo root: python3 analysis/rq3/extract_file_features.py
"""
import csv
import json
import math
import re
import statistics
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "rq2"))
from extract_exploration import INSTANCES, SUMMARY, gold_files  # noqa: E402
from extract_file_use import FILES, listed_commands, listed_paths, normalize  # noqa: E402

REPOS = Path("repos")
OUT = Path("analysis/rq3/file_features.csv")
MISSING = Path("analysis/rq3/missing_paths.csv")
GUIDE = re.compile(r"(?i)^(\.github/)?(readme|contributing)(\.(md|rst|txt|markdown))?$")
# `path:symbol` or `path::test`; not a line number (`mod.txt:11`) or a Go comment (`//go:generate`)
SYMBOL = re.compile(r"`(?!//)([^`\s:]+/[^`\s:]+)::?([A-Za-z_][^`\s]*)`")


def git(repo, *args):
    return subprocess.run(["git", "-C", str(REPOS / repo), *args], capture_output=True, text=True, check=True).stdout


def words(text):
    return re.findall(r"[a-z0-9_]+", text.lower())


def ngrams(text, n=4):
    w = words(text)
    return Counter(tuple(w[i:i + n]) for i in range(len(w) - n + 1))


def ngram_precision(candidate, reference):
    """BLEU's n-gram precision: the candidate's n-grams found in the reference (clipped counts), over the candidate's."""
    total = sum(candidate.values())
    return sum(min(c, reference[g]) for g, c in candidate.items()) / total if total else 0.0


def main():
    instances = {json.loads(line)["instance_id"]: json.loads(line) for line in INSTANCES.open()}
    language = {r["instance_id"]: r["language"] for r in csv.DictReader(SUMMARY.open())}

    trees, guides = {}, {}
    for iid, x in instances.items():
        repo, commit = x["repo"].split("/")[-1], x["base_commit"]
        files = git(repo, "ls-tree", "-r", "--name-only", commit).splitlines()
        folders = {"/".join(f.split("/")[:i]) for f in files for i in range(1, f.count("/") + 1)}
        trees[iid] = (repo, commit, set(files), folders)
        guides[iid] = "\n".join(git(repo, "show", f"{commit}:{f}") for f in files if GUIDE.match(f))

    rows, missing = [], []
    for iid in sorted(instances):
        x = instances[iid]
        repo, commit, files, folders = trees[iid]
        text = (FILES / iid / "AGENTS.md").read_text()
        cmds, paths = listed_commands(text), listed_paths(text)

        existing = [p for p in paths if p in files or p in folders]
        missing += [(iid, x["repo"], p) for p in paths if p not in existing]

        symbols = list(dict.fromkeys(SYMBOL.findall(text)))
        found = 0
        for path, symbol in symbols:
            path = path.removeprefix("/testbed/").removeprefix("./")
            names = re.findall(r"[A-Za-z_]\w*", symbol)
            if path in files and names:
                found += re.search(r"\b" + re.escape(names[-1]) + r"\b", git(repo, "show", f"{commit}:{path}")) is not None

        grams = ngrams(text)
        others = {}  # one issue per other repository of the same language: the guides are per repository
        for j in sorted(instances):
            if language[j] == language[iid] and instances[j]["repo"] != x["repo"]:
                others.setdefault(instances[j]["repo"], j)
        guide_text = normalize(guides[iid])

        rows.append({
            "language": language[iid], "repo": x["repo"], "instance_id": iid,
            "lines": len(text.splitlines()), "words": len(text.split()),
            "listed_commands": len(cmds), "listed_paths": len(paths),
            "existing_paths": len(existing), "path_exists_share": round(len(existing) / len(paths), 4),
            "listed_symbols": len(symbols), "existing_symbols": found,
            "readme_overlap": round(ngram_precision(grams, ngrams(guides[iid])), 4),
            "readme_overlap_other": round(statistics.mean(
                ngram_precision(grams, ngrams(guides[j])) for j in others.values()), 4),
            "guide_words": len(words(guides[iid])),
            "brevity_penalty": round(min(1.0, math.exp(1 - len(words(guides[iid])) / len(words(text)))), 4),
            "commands_in_guides": round(sum(c in guide_text for c in cmds) / len(cmds), 4),
            "lists_gold_file": int(bool(set(paths) & gold_files(x["patch"]))),
        })

    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with MISSING.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["instance_id", "repo", "path"])
        w.writerows(missing)

    print(f"{len(rows)} files -> {OUT}; {len(missing)} listed paths that do not exist -> {MISSING}")


if __name__ == "__main__":
    main()
