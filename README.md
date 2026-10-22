# agents-md-scout

[Project proposal](docs/PROPOSAL.md)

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

### 3. Clone locally the repos
```
python3 repos/clone_repos.py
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

## Languages
As reported on the [SWE-Bench Multilingual page](https://www.swebench.com/multilingual.html) (section *Resolution rate by language*), the languages with least resolution rate are C/C++ (28.57%) and Go (30.95%) -- we evaluate those.
Hence, these are the evaluated languages:
- Python
- C/C++
- Go