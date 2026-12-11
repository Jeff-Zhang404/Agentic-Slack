# Experiment Plan - Agentic-Slack

> Historical planning document for the standalone tasks. The [formal results](../artifacts/formal/20261128T175509Z-dc1d5b372d2a/RESULTS.md) record the decisions used in execution, including the Baseline/Detailed comparison and the team B held-out evaluator. The optional Short comparison and Message History remained proposals for the formal study. See the [research summary](../docs/RESEARCH_SUMMARY.md) for later evaluations.

## 1. Comparison

**Research question:** Does providing a structured specification together with explicit automated development-test feedback improve a coding agent's ability to implement Slack-like backend tasks compared with a direct natural-language prompt?

| Mode | Agent input | Development-test feedback | Outcome evaluation |
|---|---|---|---|
| **Baseline / Direct Prompt** | The corresponding `*_baseline.md` natural-language task prompt only | No **team-provided** development-check loop or injected pytest diagnostics; ordinary agent/tool feedback remains available | Same independent C evaluation suite |
| **Structured Spec + Feedback** | The corresponding selected `*_short_single-file.md` (Short) **or** `*_detailed_single-file.md` (Detailed) | Runner executes agreed development checks and returns failure diagnostics to the same agent, with up to **2 additional repair attempts** after the initial implementation | Same independent C evaluation suite |

The comparison changes **two factors together** (specification structure and explicit automated feedback). Results can support a claim about the **combined workflow**, not the causal contribution of the specification or feedback alone.

## 2. Inputs and specification selection

Required tasks:

| Task | Baseline input | Short specification | Detailed specification | Development check |
|---|---|---|---|---|
| Create Channel | `specs/create_channel/create_channel_baseline.md` | `specs/create_channel/create_channel_short_single-file.md` | `specs/create_channel/create_channel_detailed_single-file.md` | `python -m pytest checks/dev/test_channels.py` |
| Post Message | `specs/post_message/post_message_baseline.md` | `specs/post_message/post_message_short_single-file.md` | `specs/post_message/post_message_detailed_single-file.md` | `python -m pytest checks/dev/test_messages.py` |

**Primary structured input - recommendation: Detailed Spec.** The research objective is intent-guided implementation, and Detailed adds explicit `Adds`, required functions, and invocation/control flow on top of the same behavioral rules. This best tests the proposed stronger developer control. **Short Spec** supplies required external rules while allowing the agent to choose the implementation structure; it can be evaluated as an **optional separate exploratory condition**.

- **Minimum planned modes:** Baseline vs. Detailed Spec + Feedback.
- **Optional three-way analysis:** Baseline; Short Spec + Feedback; Detailed Spec + Feedback. Comparisons of Short vs Detailed under the same feedback loop help examine specification detail, but should be reported as exploratory if sample sizes are small.
- The behavioral API contract and independent evaluation expectations must match across the Short and Detailed versions, even if the Detailed version additionally prescribes implementation functions.

## 3. Controls and reproducibility

Hold these fixed wherever possible:

| Factor | Plan |
|---|---|
| Agent/model | mini-SWE-agent, tested with v2.4.6; MiniMax M2.5 via Amazon Bedrock (`us-east-2`), model configured in `agent/adapter.py` as `bedrock/converse/minimax.minimax-m2.5`. Pin exact installed agent version and model identifier at run time. |
| Starting repository | Same immutable Starter commit for every run of the same task and condition. Copy into a **fresh** workspace each run; never reuse changes from another run. |
| Database | Use the same initial SQLite schema and fixture/reset policy in every matched run. Maintain `channels(id, name)` and `messages(id, channel_id, content)`. |
| Task scope | Same endpoint(s), inputs, accepted behavior, and difficulty in compared runs. No hidden requirements exclusive to one mode. |
| Repetition | Equal independent runs per task/mode. **actual count: 5**. Record seed if available; if unavailable, mark `NA`. |
| Tool/runtime | Same Python/dependencies, network policy, AWS/Bedrock access, agent tooling, and environment settings; capture versions. |
| Testing | Same independent, private evaluation suite from C across all matched modes. Never give the agent evaluation test files. |
| Intervention | No manual correction during a run. Log any human intervention and whether it invalidates the run under the agreed protocol. |

**Budget fairness note:** The structured mode has explicit repair iterations, while the Baseline does not receive injected pytest feedback. Apply a comparable **overall** call/time/token budget to both, and separately record actual model calls, cost, and repair attempts to expose this asymmetry.

## 4. Runs, metrics, and results

### Proposed run matrix

| Task | Baseline runs | Structured runs | Optional Short runs |
|---|---:|---:|---:|
| Create Channel | `5` | `5` | `5` if approved |
| Post Message | `5` | `5` | `5` if approved |
| Message History (optional) | Only if approved | Only if approved | Only if approved |

### Metrics and definitions

- **Functional correctness (primary):** `passed / total` from C's independent evaluation suite, plus **full-pass rate** (share of runs passing all evaluation tests). Keep the suite identical across conditions.
- **Elapsed time:** Use the Runner's end-to-end `elapsed_sec`, from preparation through completion, including workspace copying, Agent execution, development-test feedback/repair where applicable, and final evidence saving. Keep this separate from HTTP request latency.
- **Cost/usage:** Actual Bedrock billed or estimated USD cost, input/output tokens, and model calls if available. If unavailable, record `NA` rather than inventing estimates.
- **Retries:** Number of automated repair attempts *after* the initial agent implementation. Initial attempt is not a retry; cap at 2 for the proposed structured loop if confirmed.
- **Human intervention:** Number and type of manual changes, hints, or reruns; ideally zero within normal runs.
- **Failures:** Record run validity, exit code, and failure category separately from test pass counts.

### Run-level record schema (one row per run)

Populate `benchmarks/results.csv` **only after** B supplies real trajectories/logs and C supplies independent scores. Join on unique `run_id`.

```csv
run_id,task,mode,spec_variant,agent_version,model_id,starter_commit,seed,passed,total,elapsed_sec,cost_usd,input_tokens,output_tokens,model_calls,retries,human_interventions,failure_category,valid_run,trajectory_path,evaluation_id
```

Examples of allowed `mode`: `baseline`, `structured`; examples of `spec_variant`: `none`, `short`, `detailed`. Do not treat hypothetical rows as observations. B owns logs/runner fields; C owns independent evaluation fields; A joins and audits them by `run_id`.

### Aggregation

- For each task and mode, report run count, mean/median `passed / total`, full-pass rate, mean/median elapsed seconds, and mean cost where available.
- Show per-task values before any aggregate to avoid hiding task-level differences.
- Summarize retries, interventions, failure categories, and invalid/excluded runs separately.
- If the sample size is small, present individual run dots/ranges and avoid strong statistical claims.
- `benchmarks/compare.py` and charts may be written **after the first real benchmark round**.

## 5. Failure handling and rerun policy

Classify every unsuccessful run using one primary reason, with optional notes:

| Category | Meaning | Treatment |
|---|---|---|
| `code_or_test_failure` | The agent produced an implementation, but private evaluation did not fully pass | Valid run; report actual score |
| `budget_exhausted` | Time, calls, tokens, or cost reached the predeclared ceiling | Valid run if environment ran normally; record the partial/failed score and budget usage |
| `agent_or_runner_error` | Agent launch, adapter, feedback handoff, or runner implementation failed | Flag separately; rerun only under predefined infrastructure-failure policy |
| `environment_error` | AWS/Bedrock availability, dependency setup, network outage, database initialization, or test infrastructure failed independently of the submitted code | Flag invalid if verified; rerun using the same configuration and a new linked `run_id` |
| `manual_intervention` | A human materially modified code or prompts during the run | Mark and exclude from the no-intervention primary analysis unless the protocol expressly allows it |

**Rerun rule:** Rerun only independently verified infrastructure/environment failures, not poor functional performance. Retain every original record, identify the rerun in logs, and report exclusions with reasons.

**Response time:** The API specification requires requests to complete within 5 seconds. C should check this separately from the coding agent's total run time.

## Team handoff / Pending confirmation

- **A → B:** Confirm primary structured variant (recommended: Detailed), permitted files per mode, feedback retry limit, model-call/time/token/cost caps, repetition count, and required trajectory and usage fields.
- **A → C:** Confirm exact development-test paths, privately held evaluation tests, seeded database fixtures, and that Short/Detailed/ Baseline are assessed against the same behavioral API contract.
- **B + C → A:** Return run-level logs and independent scores keyed by `run_id`, with environment/configuration identifiers; A will create `results.csv` and compare modes after data arrive.
- **Open decisions:** Primary Short vs Detailed; optional Short comparison; optional Message History; run count; exact resource ceilings; check paths; rerun criteria; access to AWS cost/token records. Mark unresolved items **Pending confirmation** in final handoff, not as final agreed parameters.

## Interpretation limits

This study evaluates coding-task performance in a small Slack-like backend, not general reliability of all software development. The principal comparison changes both **structured intent** and **explicit test feedback**. Any observed difference is attributable to their **combined experimental condition**, not to either factor independently; stochasticity, implementation constraints, and limited runs also bound the strength of conclusions.
