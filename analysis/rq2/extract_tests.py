"""Test measures of RQ2, one row per solver run, read from the trajectories.

A step runs the tests if one of its commands runs the test runner or test suite of the repository (see runs_tests):
pytest and the like, Django's runtests.py, Sympy's bin/test, `go test`, `make test/check`, `ctest`, Redis's runtest,
jq's and MicroPython's test scripts, the test binaries of the C/C++ builds (`format-test`, `test-udt_cpp11`), and
Python code that calls the test runner (`sympy.test(...)`, `pytest.main(...)`) or imports a test function from the
repository's test modules. The scripts the agent writes to reproduce the issue (e.g. `python /tmp/test_fix.py`) are not
the repository's tests.

Writes:
- analysis/rq2/tests.csv, one row per run: test_steps (the steps that run the tests) and ran_tests (1 if any)
- analysis/rq2/tests_check.csv: 50 commands classified as running the tests and 50 commands that run code but are not
  classified so (fixed seed), to check the classification by hand (column `correct`, to fill in).

Steps are counted as in extract_exploration.py. Usage, from the repo root: python3 analysis/rq2/extract_tests.py
"""
import csv
import json
import random
import re
from pathlib import Path

from extract_exploration import RUNS, SUMMARY, is_exploration, program, segments, tokens

OUT = Path("analysis/rq2/tests.csv")
CHECK = Path("analysis/rq2/tests_check.csv")

RUNNERS = {"pytest", "py.test", "tox", "nox", "ctest"}
PY_MODULES = {"pytest", "py.test", "unittest"}
TEST_SCRIPTS = {"runtests.py", "run-tests.py", "runtests", "run-tests"}  # Django, MicroPython
MAKE_TARGETS = {"test", "tests", "check", "test-all", "test_full", "unittest"}
# Python code that runs the repository's tests through an API: Sympy's test runner, pytest.main, or a test function
# imported from the repository's test modules
PY_API = re.compile(r"\bsympy\.test\(|from sympy\.testing(\.runtests)? import test\b|\bpytest\.main\("
                    r"|from [\w.]+\.tests?\.test_\w+ import")


def runs_tests_segment(seg):
    prog, args = program(seg)
    if not prog:
        return False
    raw = seg[len(seg) - len(args) - 1]  # the program as written, with its path
    name = raw.rsplit("/", 1)[-1]
    folders = raw.split("/")[:-1]
    if name in RUNNERS:
        return True
    if name == "go":
        return bool(args) and args[0] == "test"
    if name in ("make", "gmake"):
        k, targets = 0, []
        while k < len(args):
            a = args[k]
            if a in ("-C", "-f", "-j", "-o"):
                k += 2
                continue
            if not a.startswith("-") and "=" not in a:
                targets.append(a)
            k += 1
        return any(t in MAKE_TARGETS or t.startswith("test") for t in targets)
    if name.startswith("runtest"):  # Redis, Valkey: runtest, runtest-cluster, runtest-moduleapi
        return True
    if name == "tclsh":
        return any("test_helper.tcl" in a for a in args)
    if re.match(r"^python[0-9.]*$", name):
        k = 0
        while k < len(args):
            a = args[k]
            if a == "-m":
                return k + 1 < len(args) and args[k + 1] in PY_MODULES
            if a in ("-W", "-X"):
                k += 2
                continue
            if a.startswith("-"):
                k += 1
                continue
            script = a.rsplit("/", 1)[-1]
            return script in TEST_SCRIPTS or a.endswith(("bin/test", "bin/doctest"))
        return False
    if name in TEST_SCRIPTS or raw.endswith(("bin/test", "bin/doctest")):
        return True
    if re.match(r"^[\w.+]+-test$", name) or re.match(r"^test-[\w.+-]+$", name):  # C/C++ test binaries
        return True
    if ("tests" in folders or "test" in folders) and name.endswith("test"):  # jq: tests/jqtest, tests/shtest
        return True
    return False


def runs_tests(command):
    toks = tokens(command)
    if toks is None:
        return False
    segs, _ = segments(toks)
    if any(runs_tests_segment(s) for s in segs):
        return True
    # python -c "..." or python << EOF: the code is in the command, look for the test APIs in it
    runs_python = any(re.match(r"^python[0-9.]*$", program(s)[0]) for s in segs)
    return runs_python and PY_API.search(command) is not None


def main():
    summary = {(r["condition"], r["run"], r["instance_id"]): r for r in csv.DictReader(SUMMARY.open())}
    rows, tests, others = [], [], []
    for (condition, run, iid), s in sorted(summary.items()):
        messages = json.loads((RUNS / condition / f"run_{run}" / iid / "trajectory.json").read_text())["messages"]
        step, test_steps = 0, 0
        for m in messages[2:]:
            if m.get("role") == "user":  # "Tool call error": a model call without a command
                step += 1
                continue
            if m.get("role") != "assistant":
                continue
            step += 1
            cmds = [json.loads(t["function"]["arguments"]).get("command", "") for t in m.get("tool_calls") or []]
            flags = [runs_tests(c) for c in cmds]
            test_steps += any(flags)
            for c, f in zip(cmds, flags):
                if f:
                    tests.append((iid, condition, run, step, 1, c))
                elif not is_exploration(c):
                    others.append((iid, condition, run, step, 0, c))
        rows.append({"condition": condition, "run": run, "language": s["language"], "repo": s["repo"],
                     "instance_id": iid, "steps": s["steps"], "test_steps": test_steps,
                     "ran_tests": int(test_steps > 0)})

    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    rng = random.Random(0)
    sample = rng.sample(tests, 50) + rng.sample(others, 50)
    with CHECK.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["instance_id", "condition", "run", "step", "runs_tests", "correct", "command"])
        for iid, condition, run, step, flag, c in sample:
            w.writerow([iid, condition, run, step, flag, "", c[:400].replace("\n", " \\n ")])

    print(f"{len(rows)} runs -> {OUT}; {len(tests)} commands run the tests, {len(others)} other commands run code")
    print(f"100 commands to check -> {CHECK}")


if __name__ == "__main__":
    main()
