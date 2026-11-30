# Prompt analysis
Why each line of [generate_agents_md.md](generate_agents_md.md) is there.

## Sources
| Tag | Source | Kind |
|---|---|---|
| [G] | Gloaguen et al., [Evaluating AGENTS.md](https://arxiv.org/abs/2602.11988) | experiment: 4 agents, SWE-bench Lite and CTXBENCH |
| [L] | Lulla et al., [On the Impact of AGENTS.md Files on the Efficiency of AI Coding Agents](https://arxiv.org/abs/2601.20404) | experiment: Codex, 124 PRs, efficiency only |
| [C] | Chatlatanagulchai et al., [Agent READMEs](https://arxiv.org/abs/2511.12884) | observational: 2,303 real context files |
| [P] | Shepard and Albrecht, [Probe-and-Refine Tuning of Repository Guidance](https://arxiv.org/abs/2606.20512) | experiment: SWE-bench Verified, guidance refined on failures |
| [K] | Khatri, [Do Context Files Help Coding Agents?](https://arxiv.org/abs/2607.27250) | experiment, small: 17 tasks |
| [I] | [How Many Instructions Can LLMs Follow at Once?](https://arxiv.org/abs/2507.11538) | experiment: instruction following at scale |
| [A-mem] | Anthropic, [Claude Code memory](https://code.claude.com/docs/en/memory) | vendor guidance |
| [A-bp] | Anthropic, [Claude Code best practices](https://code.claude.com/docs/en/best-practices) | vendor guidance |
| [A-ce] | Anthropic, [Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) | vendor guidance |
| [A-pr] | Anthropic, [Prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices) | vendor guidance |
| [O-md] | [agents.md](https://agents.md) | format guidance |
| [O-g5] | OpenAI, [GPT-5 prompting guide](https://cookbook.openai.com/examples/gpt-5/gpt-5_prompting_guide) | vendor guidance |
| [GH-doc] | GitHub, [Adding repository custom instructions](https://docs.github.com/en/copilot/how-tos/configure-custom-instructions/add-repository-instructions) (Copilot's prompt to generate the file) | vendor guidance |
| [GH-blog] | GitHub blog, [Lessons from over 2,500 repositories](https://github.blog/ai-and-ml/github-copilot/how-to-write-a-great-agents-md-lessons-from-over-2500-repositories/) | observational |
| [R1] | mini's default config `mini.yaml`, which wraps the prompt | this project |
| [R2] | the solver's config `swebench.yaml`: 75 steps, 60 s per command, no edits to tests | this project |
| [R3] | the solver's 134 runs without AGENTS.md (`data/solver_runs_cluster/`) | this project |

## The prompt line by line
- **1.** The task comes first and says there is no issue to fix, because mini puts the text after "Please solve this issue" [R1] and contradictions waste the model's effort [O-g5].
- **3.** Describes the reader and why each limit matters, so the model can apply the reasons to cases the prompt does not list [A-pr]. The limits are the solver's (75 steps, 60 s per command, no test edits) and its main failure, running out of steps while searching [R2, R3].
- **6.** The repository is the only source of truth.
- **7.** The report only picks what to open, starting from its headings, summary and hubs, since it is inferred and too long to read whole on a small budget [A-ce].
- **9.** Commands first, then the code map, because commands are the most useful part of the file [A-bp, GH-doc] and earlier instructions are followed better [I].
- **10.** Read the README, the build and CI files, then the key code: CI shows how the project runs its tests [GH-doc], and reading the README lets the file avoid repeating it [G].
- **11.** Run and time the build the tests need ("if any" avoids useless builds such as `python setup.py build`), one test, one package and the whole suite (capped at 5 minutes), because the reader needs exact test commands [A-bp, O-md] and has 60 s per command [R2]. Then run a tiny script from the repository root, placed where the generator chooses, that uses one main behavior and not just an import (which would need no setup), so the setup a script needs is tested: the reader checks its bug with a script and may not add tests [R2], and its scripts failed on setup it had to rediscover, Django's settings in 11 of 18 runs and fmt's linking in 9 of 11 [R3].
- **12.** Install nothing: the reader works in the same image [R2], so an install would make commands that fail for it.
- **13.** A command whose tests fail still works and the failing tests are noted. This prevents dropping the main test command, and the reader will not chase failures that are not its bug.
- **14.** Work around failures of the machine (for example a Go build cache out of disk space) and keep the form that worked, so the main commands are not lost to the sandbox; [GH-doc] asks to record workarounds.
- **15.** Never replace a main command with one for a minor package, which would leave the reader with a command it cannot use.
- **16.** Write the file early, so it survives a cost limit reached during exploration.
- **17.** Check every path and command before finishing, which is exactly what RQ3 measures; [C] proposes such checks.
- **19.** A fixed order with commands first and commands in code blocks [GH-blog, I], close to the usual structure of real files [C] and comparable across repos.
- **20.** One or two lines on the project and its stack, because overviews do not help [G] but versions and tools do [GH-blog].
- **21.** Commands with timings, a form under a minute for each slower one, already failing tests and how to run a script against the code (the command and its setup): the reader's commands are stopped after 60 s [R2], so a full C++ build of one to two minutes needs a single-target form, the reader starts by writing a reproduction script [R2], refined guidance converged on reproducing first [P], and a "suite is slow" note cut blind full runs [K]. It asks for a script, not a test, because a test is something the reader may not add.
- **22.** A code map from behavior to files and functions, without what `ls` shows, because the reader loses its steps searching [R3] and plain overviews do not help [G].
- **23.** Where the tests of a given file live, their helpers and one model test, the most common content of real files [C]; a path is a cheap example [A-ce].
- **24.** Pitfalls such as generated files, variants, global state and exact messages are the non-standard content that makes files useful [G].
- **27.** Only commands run and paths that exist (IDEA.md).
- **28.** Every path inside the repo relative to the root, in full and without a leading slash, and paths outside it absolute: the generator works in `/work/repo` and the reader in `/testbed`, so `/binding/form.go` points to nothing, a bare `form.go` makes the reader search for the file, which is where it loses its steps [R3], and `../../tmp` instead of `/tmp` works only by chance. The example shows both wrong forms, and the rule names lists of files of one directory, where names get shortened, since showing the wanted form works better than a ban [A-pr].
- **29.** Commands without the `time` and `timeout` used to measure them, because the reader runs commands as written (line 3) and its own 60 s limit already stops long commands [R2]; the duration goes in the text instead.
- **30.** State facts plainly and never mention the sandbox, the report or the task: showing the wanted form works better than a ban [A-pr], and it prevents labels like "Verified" that only describe how the file was made.
- **31.** Describe the repository, do not prescribe a workflow: advice such as "add regression tests" conflicts with the reader's rules [R2], and conflicting instructions are costly [O-g5].
- **32.** Only tools a bash-only agent can use, because the reader tries every tool the file names [G].
- **33.** No generic advice or standard conventions, which the model already knows [A-bp, G].
- **34.** At most 120 lines and about 800 words, cutting the code map first: within [A-mem] and [GH-doc], and near the 641-word average of developer files [G].
- **35.** No files outside the repo and no git history, so the generator never sees the fix.
- **37.** Submit with the command alone, after the check, because mini only recognizes it alone [R1].
