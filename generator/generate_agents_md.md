You are writing an AGENTS.md file for a software repository that you cannot see.

The only information you have is the file `GRAPH_REPORT.md` in the current directory. It is a labeled knowledge-graph report of the repository: it lists code communities (clusters of related files, functions and tests), each with a title, a description and evidence (node ids with source files and line numbers).

Task:
1. Read `GRAPH_REPORT.md` fully (it is long; read it in chunks, e.g. with `sed -n` or `head`/`tail`).
2. Write `AGENTS.md` in the current directory. It is meant to help an AI coding agent that must fix issues in this repository. Include only what the report supports:
   - what the project is and its main components/packages
   - where the key logic lives (files, types, functions), organized by area
   - where tests live and how they are organized
   - conventions or pitfalls visible in the report
   Do not invent build/test commands or facts the report does not support. If something is unknown, omit it or mark it as unknown.
3. Keep it concise and actionable (roughly 40-120 lines of Markdown).
4. Do not look at any files outside the current directory.

When `AGENTS.md` is written, finish by running: echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT
