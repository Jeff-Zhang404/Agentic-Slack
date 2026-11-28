"""Build the formal comparison tables and figure from the archived benchmark."""

import argparse
from collections import Counter
import csv
import hashlib
import json
from os.path import relpath
from pathlib import Path
from statistics import mean
from xml.etree import ElementTree


TASKS = {"create_channel": "Create Channel", "post_message": "Post Message"}
VARIANTS = ("baseline", "detailed")
DEFAULT_BATCH = "20261128T175509Z-dc1d5b372d2a"


def read_csv(path):
    """Read the exported CSV, accepting a UTF-8 BOM from spreadsheet tools."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path, records):
    """Write rows in a stable order with a header."""
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def cases_from_xml(path, expected_passed, expected_total):
    """Check the exact held-out case results against the run's recorded score."""
    cases = {}
    for result in ElementTree.parse(path).iterfind(".//testcase"):
        name = result.attrib["name"]
        if name in cases or result.find("skipped") is not None or result.find("error") is not None:
            raise ValueError(f"Unexpected test case {name} in {path}")
        cases[name] = result.find("failure") is None
    if len(cases) != expected_total or sum(cases.values()) != expected_passed:
        raise ValueError(f"Case outcomes disagree with the score in {path}")
    return cases


def load_records(archive, output):
    """Join the original logs, final manifest, and independent scoring by run ID."""
    def read_json(path):
        """Load a single benchmark JSON record."""
        return json.loads(path.read_text(encoding="utf-8"))

    batch = read_json(archive / "continuation.json")
    original_bytes = (archive / "batch.json").read_bytes()
    if hashlib.sha256(original_bytes).hexdigest() != batch["original_manifest_sha256"]:
        raise ValueError("Original batch manifest hash differs from the continuation")
    protocol = read_json(archive / "heldout" / "protocol.json")
    scores = read_csv(archive / "heldout" / "scores.csv")
    metrics = read_csv(archive / "run_metrics.csv")
    trials = batch["trials"]
    score_by_id = {row["run_id"]: row for row in scores}
    metric_by_id = {row["run_id"]: row for row in metrics}
    run_ids = {trial["run_id"] for trial in trials}
    if len(run_ids) != len(trials) or len(scores) != len(trials) or len(metrics) != len(trials):
        raise ValueError("Expected exactly one score and metric row per attempt")
    if run_ids != score_by_id.keys() or run_ids != metric_by_id.keys():
        raise ValueError("Run IDs differ between the manifest, scores, and metrics")

    records = []
    outcomes = {key: {} for key in TASKS}
    for trial in trials:
        run_id = trial["run_id"]
        task, variant = trial["task"], trial["variant"]
        score, metric = score_by_id[run_id], metric_by_id[run_id]
        log_path = archive / trial["log_path"]
        log = read_json(log_path)
        if any(str(trial[key]) != metric[key] for key in ("task", "mode", "variant", "repeat", "status", "log_path")):
            raise ValueError(f"Manifest and metrics disagree on {run_id}")
        if log["run_id"] != run_id or log["status"] != trial["status"] or log["task"] != task:
            raise ValueError(f"Run log disagrees with its manifest on {run_id}")
        if score["evaluation_id"] != protocol["evaluation_id"]:
            raise ValueError(f"Evaluation ID mismatch on {run_id}")
        if (score["passed"], score["total"]) != (metric["independent_passed"], metric["independent_total"]):
            raise ValueError(f"Metrics and held-out score disagree on {run_id}")
        passed = score["passed"]
        total = score["total"]
        if score["status"] == "scored":
            if int(total) != protocol["case_counts"][task]:
                raise ValueError(f"Unexpected test count on {run_id}")
            outcomes[task][run_id] = cases_from_xml(
                archive / "heldout" / run_id / "pytest.xml", int(passed), int(total),
            )
        elif trial["status"] != "timeout" or passed or total:
            raise ValueError(f"Review unscored run {run_id} before aggregating")

        attempts = log["attempts"]
        complete = log["cost_accounting_complete"]
        failure = ""
        if trial["status"] in {"timeout", "budget_exhausted"}:
            failure = trial["status"]
        elif passed != total:
            failure = "code_or_test_failure"
        records.append({
            "run_id": run_id, "task": task, "mode": trial["mode"],
            "spec_variant": "none" if variant == "baseline" else variant,
            "repeat": trial["repeat"], "agent_version": log["agent_version"], "model_id": log["model"],
            "starter_sha256": log["starter_sha256"], "input_sha256": log["input_sha256"],
            "passed": passed, "total": total, "elapsed_sec": log["elapsed_sec"],
            "estimated_cost_usd": log["estimated_cost_usd"] if complete else "",
            "model_calls": log["model_calls"] if complete else "",
            "retries": log["retries"], "human_interventions": log["human_interventions"],
            "status": log["status"], "failure_category": failure, "included_in_full_pass_rate": True,
            "trajectory_path": relative_path(log_path.parent / attempts[-1]["trajectory"], output),
            "log_path": relative_path(log_path, output), "evaluation_id": score["evaluation_id"],
        })
    actual = Counter((row["task"], row["spec_variant"]) for row in records)
    expected = {(task, variant): batch["repeats"] for task in TASKS for variant in ("none", "detailed")}
    if actual != expected:
        raise ValueError("Unexpected count for one or more comparison conditions")
    return records, outcomes


def relative_path(path, output):
    """Keep evidence links relative to the directory containing the generated CSV."""
    return Path(relpath(path, output)).as_posix()


def matched_runs(records, task, variant):
    """Select a task and condition and preserve repeat order."""
    spec = "none" if variant == "baseline" else variant
    return sorted(
        (row for row in records if row["task"] == task and row["spec_variant"] == spec),
        key=lambda row: row["repeat"],
    )


def summarize_cases(records, outcomes):
    """Count case-level successes in each condition using only scored attempts."""
    rows = []
    for task in TASKS:
        task_outcomes = outcomes[task]
        names = list(next(iter(task_outcomes.values())))
        if any(set(cases) != set(names) for cases in task_outcomes.values()):
            raise ValueError(f"Case sets differ across scored {task} workspaces")
        for name in names:
            row = {"task": task, "case": name}
            for variant in VARIANTS:
                runs = [task_outcomes[r["run_id"]] for r in matched_runs(records, task, variant) if r["total"]]
                row[f"{variant}_passed"] = sum(cases[name] for cases in runs)
                row[f"{variant}_scored"] = len(runs)
            rows.append(row)
    return rows


def plot_results(records, path):
    """Plot each scored run, its group mean, and the full-pass count."""
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    from matplotlib.ticker import PercentFormatter

    navy, slate, teal = "#182638", "#52657D", "#007A70"
    fig, axes = plt.subplots(1, 2, figsize=(12.8, 7.2), sharey=True)
    fig.patch.set_facecolor("white")
    fig.subplots_adjust(left=0.095, right=0.96, top=0.72, bottom=0.23, wspace=0.17)
    fig.text(0.095, 0.91, "Held-out test performance by task", fontsize=25, weight="bold", color=navy)
    fig.text(0.095, 0.848, "Each dot is a scored attempt. The line marks the condition mean.",
             fontsize=13, color=slate)
    for ax, task in zip(axes, TASKS):
        ax.set_title(TASKS[task], loc="left", fontsize=17, weight="bold", color=navy, pad=15)
        labels = []
        for x, (variant, color) in enumerate(zip(VARIANTS, (slate, teal))):
            attempts = matched_runs(records, task, variant)
            scored = [r for r in attempts if r["total"]]
            values = [int(r["passed"]) / int(r["total"]) for r in scored]
            average = mean(values)
            ax.hlines(average, x - 0.22, x + 0.22, color=color, linewidth=2.5, zorder=2)
            ax.scatter([x + (r["repeat"] - 3) * 0.079 for r in scored], values,
                       s=57, color=color, edgecolor="white", linewidth=0.8, zorder=3)
            ax.annotate(f"{average:.1%}" if average < 1 else "100%",
                        xy=(x, average), xytext=(0, 17), textcoords="offset points",
                        ha="center", color=color, fontsize=14, weight="bold")
            full = sum(v == 1 for v in values)
            label = "Baseline" if variant == "baseline" else "Detailed"
            labels.append(f"{label}\n{full}/{len(attempts)} full passes")
        ax.set_xlim(-0.5, 1.5)
        ax.set_ylim(0, 1.15)
        ax.set_xticks([0, 1], labels, fontsize=12, color=navy)
        ax.set_yticks([0, 0.25, 0.5, 0.75, 1])
        ax.yaxis.set_major_formatter(PercentFormatter(xmax=1))
        ax.grid(axis="y", color="#DCE3EA", linewidth=0.85)
        ax.tick_params(axis="both", length=0, labelsize=11, pad=7)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.spines["bottom"].set_color("#DCE3EA")
    axes[0].set_ylabel("Held-out checks passed", color=navy, fontsize=12, labelpad=12)
    fig.text(0.095, 0.105, "20 attempts, 19 scored. Post Message Baseline had one timeout with no score.",
             fontsize=11, color=slate)
    fig.text(0.095, 0.071, "Each scored Create Channel run uses 11 checks. Each scored Post Message run uses 16.",
             fontsize=10, color=slate)
    fig.savefig(path, dpi=180, facecolor="white")
    plt.close(fig)


def main():
    """Export the two tables and the slide-sized comparison figure."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--tables-only", action="store_true")
    args = parser.parse_args()
    archive = args.archive or Path(__file__).resolve().parents[1] / "artifacts" / "formal" / DEFAULT_BATCH
    output = args.output.resolve()
    records, outcomes = load_records(archive.resolve(), output)
    case_rows = summarize_cases(records, outcomes)
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output / "results.csv", records)
    write_csv(output / "case_results.csv", case_rows)
    if not args.tables_only:
        plot_results(records, output / "heldout_comparison.png")


if __name__ == "__main__":
    main()
