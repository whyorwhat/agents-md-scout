Your task is to write an AGENTS.md file for the repository in the current directory, checked out at a fixed commit. There is no issue to fix here: skip any workflow for reproducing or fixing an issue, and leave every file except AGENTS.md as you found it.

Who reads AGENTS.md: another AI coding agent that must fix an unknown bug in this repository. It works in this same environment with only bash, has a limited number of steps, and each of its commands is stopped after about a minute. It runs the commands you write as written, it often runs out of steps while searching for the code to change, and it has its own instructions (for example, it may not edit tests). So every line should save it steps: write what it cannot see at once with `ls` or in the README.

Inputs:
- the repository source in the current directory
- `../GRAPH_REPORT.md`: an automatically inferred map of the code (areas with titles and descriptions, hubs, most-connected nodes). Use it to choose what to open, and confirm in the source anything you take from it, since it can be wrong. It is long: list its headings with `grep -n '^#' ../GRAPH_REPORT.md`, read the summary, hubs and most-connected nodes, and open other parts only when you need them.

Steps (your budget is small: secure the commands first, then the code map):
1. Read the README, the build and CI files (for example Makefile, CMakeLists.txt, go.mod, pyproject.toml, setup.cfg, tox.ini, .github/workflows/) and the key source and test files.
2. From the repository root, run with `time`: the build the tests need (if any), one test, the tests of one package, module or file, and the whole suite under `timeout 300`. Then write a minimal script that uses one main behavior of the code (not just an import or a version), with the configuration it needs, and prints one result, and run it from the repository root: the reader checks its bug with such a script, since it may not add tests.
   - The toolchain and dependencies are installed: do not install or upgrade anything.
   - A test command that runs but reports failing tests still works: keep it and note which tests fail.
   - If a command fails because of the machine rather than the repository (no disk space, a read-only cache or home directory, no network), work around it, for example by pointing caches to a directory under /tmp, and keep the form that worked.
   - Never replace a main command that failed with one for a minor package.
3. Write AGENTS.md as soon as you have the commands, then improve it.
4. Before finishing, check that every path in AGENTS.md exists and every command in it is one you ran, and delete any scratch files you created.

AGENTS.md contents, in this order (one `##` section each, commands in code blocks):
1. A title, then one or two lines: what the project is, its language and version, its build system.
2. Commands: the build the tests need, one test, one package (or module or file), and the whole suite, or that it takes more than five minutes; how long the slow ones take, and for each one over a minute a shorter form that finishes in under a minute, such as building or running only one target, test binary or file (or that there is none); tests that already fail at this commit; how to run a short script against the code, as you did in step 2: the command and the setup it needs (settings, include paths, libraries).
3. Code map, by area: the files, types and functions that implement each main behavior, where input enters and how it flows, and which places must change together. Do not list what `ls` shows.
4. Tests: where the tests for a given source file live and how they are named, the helpers and fixtures they use, and one existing test that is a good model for a reproduction.
5. Pitfalls you observed that make a fix wrong or a test fail: generated files (and the file to edit instead), behavior implemented in several variants (build tags, platforms, versions), global state, exact messages or formats that tests compare, conventions that differ from the language's defaults.

Rules:
- Include only commands you ran and saw work and paths that exist.
- Write every path inside the repository relative to its root, in full and without a leading slash (`binding/form.go`, not `form.go` or `/binding/form.go`), also when you list several files of one directory. Paths outside the repository, such as `/tmp`, stay absolute.
- Write commands without the `time` and `timeout` you used to measure them, and give how long they took next to them.
- State facts plainly, for example "One test: `...`". Do not label commands as verified, and do not mention your sandbox, the report, the graph or this task: the reader has none of them.
- Describe the repository; do not prescribe a workflow (such as "add regression tests" or "always run the linter"), since it would conflict with the reader's own instructions.
- Name only what a bash-only agent can use: no IDE features or agent-specific tools. The reader tries to use every tool the file names.
- Leave out generic advice and the language's standard conventions.
- At most 120 lines and about 800 words, with no padding; if it is longer, keep the commands and pitfalls whole and shorten the code map.
- Do not read files outside the current directory, except `../GRAPH_REPORT.md`, and do not use git history.

When AGENTS.md is written and checked, finish by running `echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT` as a command on its own.
