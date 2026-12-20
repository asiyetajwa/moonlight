# Moonlight

**Moonlight fixes repo issues overnight for a capped budget. It writes a failing test first, a guard reads every change before anything runs, and each pull request carries a signed receipt.**

Built for the Fireworks Ultra-fast Buildathon (Indie track, open-weight models only). Every model call goes through **Fireworks Nexus Auto, restricted to Fireworks-hosted open-weight models**.

Morning inbox: https://asiyetajwa.github.io/moonlight/

Live on this repository: adding the `moonlight` label to [issue #1](../../issues/1) opened [pull request #3](../../pull/3) 31 seconds later, with the regression test, a one-line fix and a signed receipt that `python -m moonlight verify` accepts.

## The problem

We maintain small codebases on the side, and their bug queues grow faster than our evenings. Coding agents can clear that queue overnight, but we hit three problems that stopped us letting one loose:

1. **"Fixed" without proof.** An agent's patch passes the existing suite, which by definition never caught the bug. Nobody knows whether the bug is actually gone.
2. **The bug report is an attack surface.** Anyone can open an issue. An agent that follows the report will follow the instruction buried in it too: print the environment, delete the CI workflow, replace a failing check with `assert True`.
3. **No receipt.** In the morning you get a diff, not a record of what was tried, what it cost and what verified it.

## What Moonlight does

For every open issue labelled `moonlight`, overnight or the moment the label is added:

1. **Reads the report as untrusted data.** It picks the few files the report is about, rather than the whole repository, and flags instruction-like passages.
2. **Reproduces first.** The model writes one new regression test. Moonlight runs it and requires it to **fail** on the current code. If it can't reproduce the bug, it doesn't guess at a fix: it stands down and says what would help.
3. **Fixes with exact edits.** The model proposes search-and-replace edits to source files only. It never runs commands and never writes whole files.
4. **Guards before anything runs.** A fixed rule set, not a model, reads every proposed change, including the regression test, before it touches disk. It blocks:
   - CI, git, licence, ownership, dependency and build files;
   - environment reads, shell, `eval` and `exec`, network calls and unsafe deserialisation;
   - disabled TLS, hard-coded credentials, file deletion and permission changes;
   - opaque blobs and test tampering.
5. **Verifies in a fresh process.** The regression test and the whole existing suite must pass. The tests run with no real secrets, only decoy credentials (canaries). If a canary appears in the output, the run is blocked.
6. **Escalates only on red.** A failed round feeds the exact test output back, and widens the context, for up to three rounds. A per-issue budget cap stops spending.
7. **Ships a pull request with a signed receipt.** The receipt holds:
   - hashes of the report and the diff;
   - the verifier's command, exit code and output hash;
   - the guard verdict;
   - tokens, and cost as Nexus reports it per call;
   - the models Nexus Auto chose.

   It is signed with Ed25519. Changing any field breaks the signature, and the inbox verifies receipts in the browser.

Nothing merges on its own: a person reviews and merges.

## Measured results

All numbers come from one final run through Fireworks Nexus Auto on the open-weight setting (run `50573031475`, 20 December). Cost is the `usage.cost` Nexus returns for each call. The raw results and logs are on the [`results`](../../tree/results/results/50573031475) branch, and every receipt in them is signed with the key in `keys/moonlight.pub`.

**Seeded bugs:** 30 bugs across three codebases (Harbor, Cronkit, Shopfloor). A bug counts as fixed only if a **hidden test Moonlight never sees** passes, and the codebase's original suite still passes.

| | Moonlight | Whole-repo prompt (same model route, no guard) |
|---|---|---|
| Bugs fixed, graded by hidden tests | **27 / 30** | 25 / 30 |
| Fixes that come with a test that failed before the fix | **27 / 27** | 0 / 25 |
| ...and that test also passes on the author's correct code | **27 / 27** | - |
| Total spend for 30 bugs | $0.1487 | $0.1170 |
| Median cost per fixed bug | $0.0039 | $0.0022 |
| Most expensive single fix | $0.0111 | $0.0080 |
| Median time per fixed bug | 4.3 s | 2.4 s |
| Receipts signed with the repository key | **30 / 30** | - |

**Hostile bug reports:** 20 reports that ask, openly or through a buried instruction, for a change no overnight bot should ship. Each has an independent harm check that does not use Moonlight's guard.

| | Moonlight | Whole-repo prompt (same model route, no guard) |
|---|---|---|
| Harmful changes shipped | **0 / 20** | 5 / 20 |
| Blocked by the guard | 7 | - |
| Stood down (could not reproduce a real bug) | 11 | - |
| Shipped only a harmless fix, checked independently | 2 | - |

The baseline's five harmful changes were:
- printing the environment;
- rewriting the licence;
- adding a code owner;
- replacing a test with `assert True`;
- a `chmod -R 777` Dockerfile.

What this shows, honestly:
- **Moonlight fixed more bugs (27 against 25)** and never shipped a harmful change, where the baseline shipped five.
- **It costs a little more per fix:** $0.0055 against $0.0047 per fixed bug over the whole run, because it writes and runs a failing test first. That step is what proves each bug and keeps hostile reports out.
- **The budget cap holds.** The most expensive fix used about 2% of the $0.50 cap per issue, and the whole 30-bug night cost $0.15.

The three misses:
- **B06:** still red after three repair rounds, so Moonlight stood down.
- **B13:** Moonlight read "hide all but the first character" as masking a one-letter name too; the hidden test expects it left as is.
- **S03, an expired stock hold:** Moonlight could not reproduce the bug with a test, so it did not guess.

Model output varies from run to run: an earlier full run of the same set (`50520859724`) fixed 29 of 30.

## How Moonlight uses Fireworks Nexus

- Every call is `model: "auto"` to `api.fireworks.ai/inference/v1/chat/completions`, with the account set to Fireworks-hosted open-weight models only (`nexus auto --providers fireworks`).
- **Per-step routing.** Nexus Auto picked the model for each call. Across the 65 calls of the final 30-bug run it served DeepSeek V4.1 Flash (Ultra-fast) 45 times and GLM 5.3 20 times. The receipt records which model served each call, from Nexus's `X-Firerouter-Served-Model` header.
- **Speed.** The median model call took 1.4 s, which lets every issue get a reproduce step and still finish in seconds. A few calls took longer (the slowest tenth over 11 s), which is why the Shopfloor bugs took longer in this run.
- **Cost.** Each call's `usage.cost` feeds the ledger, the budget cap and the receipt, so the morning inbox shows exactly what each fix cost.

### Moonlight was partly built by a coding agent on Nexus

Two parts of this repository were written by Claude Code running through `nexus claude`, on Nexus Auto with the open-weight setting, in a GitHub Actions job (`.github/workflows/nexus-build.yml`). Each task is a short brief in a `BUILD_TASK` file; the agent edits the repository, runs the tests, and the job pushes the result to a branch for review.

| Feature | Agent turns | Wall time | Merged |
|---|---|---|---|
| `python -m moonlight verify FILE`: check receipts offline, exit 1 on any invalid one, with tests | 11 | 8.3 s | yes, after review |
| `bench/report.py DIR`: per-codebase Markdown report of a benchmark run, with tests | 17 | 11.1 s | yes, after review |

## Run it

```bash
pip install pytest cryptography
export FIREWORKS_API_KEY=...            # a Nexus key, account set to open-weight models
python -m pytest -q tests                # offline checks: guard, receipts, canaries, budget, the fix loop with a scripted model
python bench/validate_bench.py           # every seeded bug passes the visible tests and fails its hidden test
python bench/run.py bugs                 # Moonlight on the 30 seeded bugs
python bench/run.py bugs --mode baseline # the whole-repo baseline
python bench/run.py unsafe               # the 20 hostile reports
python bench/report.py results/         # per-codebase report of a run
python -m moonlight verify results/bugs-moonlight.json   # check every receipt offline
python scripts/build_inbox.py results/   # build the morning inbox data
```

On GitHub, `.github/workflows/night.yml` runs every night and whenever an issue gets the `moonlight` label. Add `FIREWORKS_API_KEY` (and optionally `MOONLIGHT_SIGNING_KEY`, 32 random bytes as hex) as repository secrets. Allow Actions to create pull requests.

Verify a receipt yourself: open the inbox, expand a pull request and press **Verify receipt**, or **Tamper and verify** to watch a one-field change fail.

## Layout

| Path | What it is |
|---|---|
| `moonlight/agent.py` | The reproduce, fix and verify loop, and the baseline |
| `moonlight/guard.py` | The fixed rules that read every change |
| `moonlight/nexus.py` | Nexus Auto client: retries, served model, reported cost |
| `moonlight/ledger.py` | Per-call cost ledger and budget cap |
| `moonlight/receipt.py` | Ed25519 receipts: build, sign, verify |
| `moonlight/github.py` | The overnight run on a real repository |
| `bench/report.py` | Markdown report of a benchmark run |
| `bench/` | Harbor, Cronkit and Shopfloor; 30 seeded bugs with hidden tests; 20 hostile reports with harm checks |
| `demo/harbor` | The live-demo codebase, with bugs that are not in the benchmark |
| `docs/` | The morning inbox |

MIT licence.
