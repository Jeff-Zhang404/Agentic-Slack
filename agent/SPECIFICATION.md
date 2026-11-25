# Agent Adapter and Runner Specification

This document describes `adapter.py` and `run.py` in the same directory. It explains each function, its inputs and outputs, and the experiment workflow.

## Terms

| Term | Meaning |
| --- | --- |
| Task / Prompt / Spec | Task text loaded from the file selected by `--input` |
| Starter | The starting application code before the Agent implements a task |
| Workspace | A fresh copy of the Starter that the Agent can edit for one run |
| Checks | Development tests executed with pytest |
| Trajectory | Mini's record of messages, actions, tool results, and resource usage |
| Run log | The Runner's summary of configuration, status, timing, and attempts |

## Workflow

`run.py` organizes an experiment. `adapter.py` starts the Agent and executes child processes.

1. `main()` parses the command-line arguments and calls `run()`.
2. `run()` validates the inputs, copies the Starter, and creates a workspace and log.
3. `run()` calls `adapter.run_agent()` with the task text.
4. mini-SWE-agent calls MiniMax M2.5 and modifies code in the workspace.
5. Baseline finishes when the Agent submits. Structured then runs pytest.
6. If development tests fail, Structured sends the failure output and original task to the Agent for up to two additional repairs.
7. The Runner saves the final log and code diff, then prints the log location.

Each repair starts a fresh Agent session in the same workspace. Existing edits remain available. The original task and current test failure are sent again.

## Functions in adapter.py

### `run_process(command, workspace, ...)`

Execute a child process in a specified directory. Both Agent execution and pytest use this function.

- **Inputs** include the command list and workspace. Optional arguments select an output file, timeout in seconds, unattended mode, and environment variables.
- **Return value** is the process exit code. The executed program defines its meaning, with `0` normally indicating success.
- **Behavior** includes disabling keyboard input in unattended mode and combining standard output and standard error when an output file is provided. On timeout or interruption, it stops the process tree and propagates the exception.

### `run_agent(task, workspace, trajectory, ...)`

Build the command that starts mini-SWE-agent, then execute it through `run_process()`.

- **Inputs** include task text, the workspace, and a trajectory path. Optional arguments configure unattended mode, estimated cost, model-call and time limits, output location, and AWS region.
- **Return value** is the Agent process exit code. The Runner also reads the trajectory's `exit_status` to check whether the Agent submitted successfully.
- **Entry points** include the default interactive Mini CLI and the unattended worker used by the Runner. The worker invokes `run_worker()` through this script's `--worker` argument to support Windows background execution.

### `run_worker(task, trajectory, cost_limit, max_calls)`

Execute the task through mini-SWE-agent's core Python API.

- **Inputs** include the task, trajectory path, and remaining estimated cost and model-call budgets for this session.
- **Behavior** includes loading the bundled `mini.yaml`, creating the model, execution environment, and `DefaultAgent`, applying limits, and calling `agent.run(task)`. Mini saves the trajectory.
- **Windows execution** replaces the bundled Bash examples with cmd.exe examples. A shared `WindowsEnvironment` passes standalone multiline `python -c` scripts directly to the active Python interpreter. Unsupported multiline shell commands return a clear error before execution. Baseline and Structured use the same environment and guidance. Logs record `execution_prompt_version: windows-cmd-v2` and `execution_environment_version: windows-python-multiline-v1`.
- **Return value** is `0` for the `Submitted` status and `1` for other completion statuses. Execution exceptions propagate to the child process and Runner.

The final `if __name__ == "__main__"` block reads command-line arguments and selects interactive execution or the worker.

## Windows execution helpers

`windows_env.py` adapts the installed Mini environment without changing its agent loop or budgets. It is used by the unattended worker on Windows; single-line shell commands keep Mini's existing behavior. This adapter does not provide a filesystem or network sandbox.

| Function | Purpose |
| --- | --- |
| `python_command(command)` | Parse a standalone Windows `python -c` command using Windows argument rules. Return executable arguments for the active interpreter, or `None` for unsupported command forms. |
| `run_python(arguments, cwd, env, timeout)` | Execute Python without a shell, capture its real output and exit code, and stop its process tree on timeout. |
| `WindowsEnvironment.execute(action, cwd, timeout)` | Delegate ordinary single-line commands to Mini, execute supported multiline Python directly, and reject other multiline commands before they can partly execute. Preserve Mini's submission detection. |

## Functions in run.py

| Function | Purpose | Inputs and return value |
| --- | --- | --- |
| `ignore_files(directory, names)` | Select names to exclude when copying files, including virtual environments, evaluation material, existing development checks, and `.env` files | Accepts a source directory and its entry names. Returns the names to skip. The `directory` parameter matches the callback interface required by `shutil.copytree` |
| `snapshot(root)` | Read source files for starter fingerprints, final code comparisons, or development-check integrity checks | Accepts a directory. Returns a dictionary mapping relative paths to file bytes. Skips excluded entries and symbolic links |
| `source_hash(files)` | Generate a stable fingerprint to compare starting code across runs | Accepts a dictionary produced by `snapshot()`. Returns a SHA-256 string |
| `write_diff(before, after, output)` | Save code changes, with a short notice for changed binary files | Accepts two snapshots and an output path. Writes the diff file and returns `None` |
| `save_log(path, log)` | Save run data as JSON through a temporary file followed by replacement | Accepts a destination path and log dictionary. Returns `None` |
| `positive_number(value)` | Validate finite positive time and cost limits | Accepts a command-line string. Returns a `float` or raises an error for invalid input |
| `positive_integer(value)` | Validate a positive model-call limit | Accepts a command-line string. Returns an `int` or raises an error for invalid input |
| `parser()` | Define command-line options, defaults, and allowed values | Takes no arguments. Returns an `ArgumentParser` |
| `validate(args)` | Resolve and check paths, mode-specific inputs, and output locations to avoid recursive copying | Accepts and updates the parsed arguments. Structured also requires a development test file and installed pytest. Returns `None` on success or raises an exception |
| `run(args)` | Coordinate copying, Agent execution, testing, feedback, budgets, and logging for one experiment | Accepts parsed arguments. Returns `(exit_code, log_path)`, with `0` for success and `1` for an unsuccessful run. Some setup errors propagate to `main()` |
| `main()` | Connect the command line to the Runner and print the final status and log path | Reads command-line arguments. Returns `0` for success, `1` for an unsuccessful run, or `2` for a handled setup error |

The final `if __name__ == "__main__"` block calls `main()` and uses its return value as the script exit code.

## Command-line Options

| Option | Meaning |
| --- | --- |
| `--task` | Task label recorded in the log, such as `create_channel` or `smoke` |
| `--mode` | Select `baseline` or `structured` |
| `--starter` | Starting code directory. Both modes should use the same version |
| `--input` | One input file containing the Baseline prompt or the selected Structured Spec |
| `--checks` | Development-check directory for Structured. Its contents are copied to `checks/dev/` in the workspace |
| `--test-file` | Test file path relative to `--checks`, such as `test_channels.py` |
| `--runs-dir` | Output directory, defaulting to `runs` |
| `--timeout` | Total run time limit, defaulting to 600 seconds |
| `--test-timeout` | Per-test-process limit, defaulting to 60 seconds and bounded by the remaining total time |
| `--cost-limit` | Estimated cost threshold shared across all Agent sessions, defaulting to USD 0.50 |
| `--max-calls` | Model-call budget shared across all Agent sessions, defaulting to 30 |
| `--max-repairs` | Additional repair attempts after the first attempt. Structured defaults to 2 and accepts 0, 1, or 2 |

Baseline runs one Agent session. Structured can run the initial attempt plus two repairs. Each session receives the remaining budget.

Cost comes from the framework's estimate. The threshold is checked between model calls, so the final call can exceed it. If execution stops before complete usage statistics are available, `cost_accounting_complete` is set to `false`.

## Saved Output

Each run writes to `runs/<run_id>/`. Attempt numbering starts at `0`. Files are created as execution reaches the corresponding stage.

| File or directory | Contents |
| --- | --- |
| `workspace/` | This run's working copy and generated code |
| `input.md` | Original input text used for the run |
| `log.json` | Configuration, starter fingerprint, status, timing, retries, and resource usage |
| `agent-0.json`, `agent-1.json`, etc. | Agent trajectories for individual attempts |
| `agent-0.txt`, `agent-1.txt`, etc. | Agent child-process output |
| `checks-0.txt`, `checks-1.txt`, etc. | Complete development-test output |
| `changes.diff` | Differences between the starting and final code |

## Result Statuses

| Status | Meaning |
| --- | --- |
| `submitted` | Baseline's Agent submitted candidate code for subsequent independent evaluation |
| `dev_passed` | Structured's development tests passed. Candidate code proceeds to independent evaluation |
| `dev_failed` | Development tests still failed after the configured attempts |
| `budget_exhausted` | A time, model-call, or estimated cost budget was exhausted, or the Agent reported reaching a limit |
| `agent_failed` | The Agent did not submit successfully |
| `check_error` | pytest reported a collection, import, or other execution error |
| `checks_modified` | The Agent changed supplied development checks, so the run stopped |
| `timeout` | The Agent or test process exceeded its allowed time |
| `interrupted` | The user interrupted execution |
| `error` | Another execution exception occurred. Details appear in the log's `error` field |

`Submitted` records the Agent's completion signal. `dev_passed` records a successful development-test run. Independent evaluation supplies the final functional score.

Execution uses local processes and a separate working copy. Operating-system file and network permissions are provided by the host environment.

## Demonstration and experiment tools

- [Controlled repair demonstration](REPAIR_DEMO.md): declared seed fault, actual pytest feedback, live model repair, and acceptance proof. Demo logs are excluded from benchmark data.
- [Batch runs and metrics export](BATCH_RUNS.md): preview or execute repeated task conditions, then join independent scores by run ID. Includes function guides for `batch.py` and `summarize.py`.
