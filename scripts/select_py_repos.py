"""
Pick the Python repos from SWE-Bench Verified: the 3 repos with the most issues, and split a
target of 20 easy / 20 medium / 10 hard issues as evenly as possible among them, using the
official `difficulty` field.

Go and C/C++ are not computed here: all the repos of SWE-Bench Multilingual for these
languages are kept (see docs/REPO_SELECTION.md).

The dataset is read through the Hugging Face datasets-server API.
"""
import collections
import json
import urllib.request

API = "https://datasets-server.huggingface.co/rows"
DATASET = "SWE-bench/SWE-bench_Verified"
TARGET = (20, 20, 10)  # easy / medium / hard
N_REPOS = 3
BIN = {"<15 min fix": 0, "15 min - 1 hour": 1, "1-4 hours": 2, ">4 hours": 2}


def fetch(dataset):
    rows, offset = [], 0
    while True:
        url = f"{API}?dataset={dataset}&config=default&split=test&offset={offset}&length=100"
        with urllib.request.urlopen(url) as resp:
            page = json.load(resp)["rows"]
        if not page:
            return rows
        rows += [r["row"] for r in page]
        offset += len(page)


def plan(rows):
    """Return (counts, top, quotas): issues per repo/bin, the top repos, and the issues to take per repo/bin."""
    counts = collections.defaultdict(lambda: [0, 0, 0])  # repo -> [easy, medium, hard]
    for r in rows:
        counts[r["repo"]][BIN[r["difficulty"]]] += 1
    top = sorted(counts, key=lambda repo: -sum(counts[repo]))[:N_REPOS]
    quotas = {repo: [t // N_REPOS + (i < t % N_REPOS) for t in TARGET] for i, repo in enumerate(top)}
    return counts, top, quotas


def main():
    counts, top, quotas = plan(fetch(DATASET))

    print(f"{'repo':30s}{'easy':>6s}{'med':>6s}{'hard':>6s}{'total':>7s}")
    for repo in sorted(counts, key=lambda repo: -sum(counts[repo])):
        c = counts[repo]
        print(f"{repo:30s}{c[0]:6d}{c[1]:6d}{c[2]:6d}{sum(c):7d}")

    print(f"\nTop {N_REPOS} repos: {', '.join(top)}")
    print(f"Issues per repo for the {TARGET[0]}/{TARGET[1]}/{TARGET[2]} split (even, the first repos get the remainder):")
    for repo in top:
        ok = all(q <= counts[repo][b] for b, q in enumerate(quotas[repo]))
        print(f"  {repo:28s}{quotas[repo]}  total {sum(quotas[repo])}  {'ok' if ok else 'NOT ENOUGH ISSUES'}")


if __name__ == "__main__":
    main()
