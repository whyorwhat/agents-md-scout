# Coding agent
Everything about the agent that tries to solve the issues (mini-swe-agent, bash only, with the model chosen in [IDEA.md](IDEA.md)). For the generator of the instruction files, see [GENERATOR.md](GENERATOR.md).

## Paths in the instruction file can be wrong
We generate **one AGENTS.md per repo** (see section 3 of [GENERATOR.md](GENERATOR.md)), but the issues of a repo start from different commits, up to years apart. So some paths (and maybe commands) in the file can be broken for a given issue: a file moved, renamed or not yet created.

### What to do
- When the instruction file is used, the prompt of the coding agent mentions it (as already planned in [IDEA.md](IDEA.md)) and also says that it may be out of date. Draft of the sentence, to adjust when implementing:
  > The file AGENTS.md in the repository root describes this project. It was written for a different version of the code, so a path or command in it may be wrong. If one does not work, find the correct one yourself (for example with `ls`, `find` or `grep`) and do not stop.
- The sentence is only in the prompt of the condition **with** the file. The rest of the prompt (task, step and spending limits, starting code) stays identical in the two conditions, as in [IDEA.md](IDEA.md).
- Do not fix the file by hand, per issue: the same file is given for all the issues of a repo.

### What to record
- For each issue, which paths listed in the file do not exist at its `base_commit`, and how many (see section 3 of [GENERATOR.md](GENERATOR.md)).
- In the run logs, whether the agent tried a broken path and how many steps it spent finding the right one: this is part of RQ2 (how the file changes the way the agent works) and can explain a worse result than the no-file condition.

### Open point
The wording of the sentence changes the behaviour: it could make the agent distrust the whole file. It has to be the same for all repos and to stay fixed during the experiment, like the generator instructions.
