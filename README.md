# agents-md-scout

[Project idea](docs/IDEA.md)

## Layout
| Folder | Content | Docs |
|---|---|---|
| `selection/` | repo ranking and quotas (`select_py_repos.py`), issue sampling (`select_issues.py`), token counts (`count_repo_tokens.py`), cloning (`clone_repos.py`) | [REPO_SELECTION](selection/REPO_SELECTION.md), [ISSUE_SELECTION](selection/ISSUE_SELECTION.md) |
| `labeling/` | graph extraction (`run_graphify.py`) and community labeling (`label_all_graphify.py`, `graphify_all.slurm`) | [GRAPH_EXTRACTION](labeling/README.md), [CLUSTER_LABELING](labeling/CLUSTER_LABELING.md) |
| `generator/` | AGENTS.md generation, local and on bre | [GENERATOR](generator/README.md), [GENERATOR_CLUSTER](generator/GENERATOR_CLUSTER.md) |
| `solver/` | issue solving and evaluation, local and on bre | [SOLVER](solver/README.md), [SOLVER_CLUSTER](solver/SOLVER_CLUSTER.md) |
| `guides/` | course material (usi bre, mini-SWE-agent template) | |
| `repos/` | the cloned repos (git-ignored) | |
| `data/` | selected issues, graphs, labels, results | |
| `docs/` | project-wide notes: [IDEA](docs/IDEA.md), [BENCHMARKS](docs/BENCHMARKS.md), [LANGUAGES](docs/LANGUAGES.md) | |

Each folder documents itself (its `README.md`, plus the `*_CLUSTER.md` files for bre).

Run every script from the repo root, e.g. `python3 selection/select_issues.py`.

## Set up the repo
```
python3 -m venv .venv
source .venv/bin/activate
```

### 1. Login at HuggingFace
```
pip install -U huggingface_hub
hf auth login
```
selecting the access-token option and paste the token.

### 2. Login at GitHub
Create an access token on public repositories on GitHub and paste it in the `.env` file.

### 3. Get the data
The data of the study are on [Hugging Face](https://huggingface.co/datasets/whyorwhat/agents-md-scout), as zip archives. Download them and extract them into the `data/` folder of this repo:
```
hf download whyorwhat/agents-md-scout --repo-type dataset --local-dir data/
cd data && unzip '*.zip' && cd ..
```
After this, `data/` holds `graphs/`, `labeled_graphs_cluster/`, `generated_agents_md_cluster/` and `solver_runs_cluster/`, next to the files already in git. The scripts in `analysis/` read them from there.

### 4. Clone locally the repos
```
python3 selection/clone_repos.py
```

## Set up SWE-Bench Verified
```
cd ~/
git clone git@github.com:SWE-bench/SWE-bench.git
python3 -m venv .venv
source .venv/bin/activate
pip install -e .

git clone --depth 1 https://github.com/SWE-bench/swe-bench-tasks.git ./swe-bench-tasks
```

Then, check with
```
swebench dataset check ./swe-bench-tasks
```

It should print something like `./swe-bench-tasks looks well formed`.

Then, to test the installation:
```
swebench eval verified --gold \
    -i sympy__sympy-20590 \
    --run-id validate-gold \
    --task-repo ./swe-bench-tasks
```
The process will be a bit slow the first time.