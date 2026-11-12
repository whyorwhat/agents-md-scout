You are writing an AGENTS.md file for the software repository in the current directory, checked out at a fixed commit. The file will be read by another AI coding agent that has only bash and must fix issues in this repository. You do not know the issues.

Inputs:
- the repository source in the current directory
- `../GRAPH_REPORT.md`: a labeled knowledge-graph report of the repository (code communities with titles, descriptions and evidence). Use it as a navigation aid to find the important areas quickly; it is inferred, so check it against the source.

Task:
1. Explore the repository with bash: read `../GRAPH_REPORT.md` in chunks, then the README, build/config files and the key source and test files.
2. Find out how to build the project and how to run its tests (the whole suite and a single test or package). Run these commands yourself to check that they work. The toolchain of the project should be installed in your environment.
3. Write `AGENTS.md` in the current directory with:
   - what the project is and its main components, with paths
   - where the key logic lives (files, types, functions), organized by area
   - how to build and test, and where the tests live and how they are organized
   - coding conventions and pitfalls you actually observed
4. Rules:
   - include only commands you ran successfully and paths that exist (check them); list the exact commands, for example how to run the whole suite and how to run one test
   - if a command fails or cannot be run, leave it out. Never write about your own environment, tools you lack, or what you could or could not verify; the file must contain only facts about the repository
   - do not copy the README; only add what helps to locate and fix code faster
   - only instructions a bash-only agent can follow; no instructions for IDEs or special tools
   - concise: roughly 40-120 lines of Markdown
   - write it as an ordinary AGENTS.md: never mention the graph, the report, communities or this task in it
5. Do not look at files outside the current directory, except `../GRAPH_REPORT.md`. Do not use git history.

When `AGENTS.md` is written, finish by running: echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT
