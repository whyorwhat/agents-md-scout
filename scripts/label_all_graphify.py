"""Run native Graphify labeling on the selected base-commit graphs, with graph-level resume."""
import argparse
import csv
import fcntl
import gzip
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent.parent
VERSION = "0.9.102"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--verify-complete", action="store_true",
                        help="verify all completion markers and output hashes, without model calls")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "data/graphify_labeled/all")
    args = parser.parse_args()
    rows = list(csv.DictReader((ROOT / "data/selected_issues.csv").open()))
    results = {r["instance_id"]: r for r in csv.DictReader((ROOT / "data/graphify_results.csv").open())}
    # Check the whole inventory before loading a model or starting any labeling.
    for row in rows:
        instance = row["instance_id"]
        result = results[instance]
        if result["status"] != "ok" or result["commit"] != row["base_commit"]:
            raise ValueError(f"{instance}: extraction does not match base_commit")
        for filename in ("graph.json.gz", "GRAPH_REPORT.md"):
            if not (ROOT / "data/graphs" / instance / filename).is_file():
                raise FileNotFoundError(f"{instance}/{filename}")
    print(f"Verified {len(rows)} issues at base_commit; "
          f"{sum(int(results[r['instance_id']]['communities']) for r in rows)} original communities", flush=True)
    if args.check_only:
        return
    if args.verify_complete:
        missing = []
        for row in rows:
            instance = row["instance_id"]
            work = args.output_dir / instance
            try:
                saved = json.loads((work / "COMPLETE.json").read_text())
                metadata = saved["metadata"]
                if (metadata["instance_id"] != instance
                        or metadata["base_commit"] != row["base_commit"]
                        or metadata["input_sha256"] != digest(ROOT / "data/graphs" / instance / "graph.json.gz")
                        or set(saved["outputs"]) != {"graph.json", "GRAPH_REPORT.md", ".graphify_labels.json"}
                        or not all(digest(work / "graphify-out" / name) == checksum
                                   for name, checksum in saved["outputs"].items())):
                    raise ValueError("Input or output mismatch")
            except (OSError, ValueError, KeyError):
                missing.append(instance)
        if missing:
            raise SystemExit(f"Incomplete or changed graphs ({len(missing)}): {', '.join(missing)}")
        print(f"All {len(rows)} graphs completed and hashes verified", flush=True)
        return
    if importlib.metadata.version("graphifyy") != VERSION:
        raise ValueError(f"Use graphifyy=={VERSION}")
    if not os.environ.get("OPENAI_BASE_URL", "").startswith("http://127.0.0.1:"):
        raise ValueError("Set OPENAI_BASE_URL to the job's local vLLM endpoint")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    # One writer for this output tree, including across separate Slurm submissions.
    with (args.output_dir / ".lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        failed = []
        for index, row in enumerate(rows, 1):
            instance = row["instance_id"]
            source = ROOT / "data/graphs" / instance / "graph.json.gz"
            work = args.output_dir / instance
            out = work / "graphify-out"
            marker = work / "COMPLETE.json"
            metadata = {"instance_id": instance, "base_commit": row["base_commit"],
                        "input_sha256": digest(source), "graphifyy": VERSION,
                        "model": "cluster-qwen", "batch_size": 5, "min_community_size": 0}
            if marker.exists():
                saved = json.loads(marker.read_text())
                if saved["metadata"] != metadata:
                    raise ValueError(f"{instance}: changed configuration; use a new output directory")
                if all((out / name).is_file() and digest(out / name) == checksum
                       for name, checksum in saved["outputs"].items()):
                    print(f"[{index}/{len(rows)}] Skip completed {instance}", flush=True)
                    continue
                raise ValueError(f"{instance}: completed outputs changed")
            out.mkdir(parents=True, exist_ok=True)
            # A partial native label run has no reliable per-batch checkpoint: restart this graph.
            with gzip.open(source, "rb") as src, (out / "graph.json").open("wb") as dst:
                shutil.copyfileobj(src, dst)
            print(f"[{index}/{len(rows)}] Label {instance}", flush=True)
            log = work / "label.log"
            with log.open("w") as stream:
                proc = subprocess.run([
                    "graphify", "label", str(work), "--backend=openai", "--model=cluster-qwen",
                    "--batch-size=5", "--max-concurrency=1", "--no-viz", "--min-community-size=0",
                ], stdout=stream, stderr=subprocess.STDOUT)
            try:
                if proc.returncode:
                    raise ValueError(f"graphify exited {proc.returncode}")
                text = log.read_text()
                if re.search(r"kept structural fallback names|community labeling failed|"
                             r"\[graphify label\] batch .* failed:|no LLM backend configured", text):
                    raise ValueError("LLM labeling incomplete; inspect label.log")
                graph = json.loads((out / "graph.json").read_text())
                labels = json.loads((out / ".graphify_labels.json").read_text())
                communities = {str(n["community"]) for n in graph["nodes"] if n.get("community") is not None}
                if set(labels) != communities or any(
                    not isinstance(v, str) or not v.strip() or v in (k, f"Community {k}")
                    for k, v in labels.items()
                ):
                    raise ValueError("Incomplete community label map")
                outputs = {name: digest(out / name) for name in
                           ("graph.json", "GRAPH_REPORT.md", ".graphify_labels.json")}
                temporary = work / "COMPLETE.tmp"
                temporary.write_text(json.dumps({"metadata": metadata, "outputs": outputs,
                                                 "communities": len(communities)}, indent=2) + "\n")
                temporary.replace(marker)
                print(f"Complete {instance}: {len(communities)} labeled communities", flush=True)
            except (ValueError, OSError, KeyError) as exc:
                print(f"FAILED {instance}: {exc}; {log}", flush=True)
                failed.append(instance)
        if failed:
            raise SystemExit(f"Failed graphs ({len(failed)}): {', '.join(failed)}")


if __name__ == "__main__":
    main()
