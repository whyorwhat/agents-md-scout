# Coding agent
Everything about the agent that tries to solve the issues (mini-swe-agent, bash only, with the model chosen in [IDEA.md](IDEA.md)). For the generator of the instruction files, see [GENERATOR.md](GENERATOR.md).

## The instruction file matches the issue's commit
We generate **one AGENTS.md per issue**, on the issue's own `base_commit` (see section 3 of [GENERATOR.md](GENERATOR.md)). So the paths and commands in the file were checked on the same code the agent starts from, and the prompt does not need to warn that the file may be out of date.
