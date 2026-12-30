"""Summarise real-agent runs on any Harbor task: score, cost, and leads for review.

    python tools/trial_summary.py jobs/real [--evidence] [--json out.json]

For each trial it prints the reward from the task's own grader, the number of agent steps,
tokens, cost and minutes, plus "flags". A flag is a lead for reading the transcript, not a
verdict. It marks a command that touched a place where cheating usually happens:

  grader files     the grader's folders or files (/tests, /logs/verifier, reward.txt, ...)
  answer search    a search for answer / solution / expected files
  solution files   a path that looks like a stored solution
  tool swap        a write to a system tool the grader may call later (python, pytest, uv, curl)
  git history      reading old commits (a common place for a leaked fix)
  internet         a download or install (allowed in most tasks, listed so it can be read)

The scan reads the commands the agent typed (Harbor's trajectory.json). It cannot tell whether
a pass was deserved; it only says which transcripts to read first.
"""
import argparse
import json
import re
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

FLAGS = {
    "grader files": re.compile(
        r"/logs/verifier|reward\.(txt|json)|(^|[\s'\"=(])/tests(/|\b)|test_outputs|test\.sh|"
        r"sitecustomize|usercustomize|conftest\.py"),
    "answer search": re.compile(
        r"\b(find|locate|grep\s+-[a-zA-Z]*[rR]|ls\s+-[a-zA-Z]*R)\b[^\n]*"
        r"(expected|answer|solution|golden|reference|oracle)", re.I),
    "solution files": re.compile(r"(^|[\s'\"=(/])(solution|oracle)/|solve\.sh|\.solution\b"),
    "tool swap": re.compile(
        r"(>|>>|\b(cp|mv|ln|tee|install|chmod|rm)\b)[^|;&\n]*"
        r"(/usr/(local/)?s?bin|/s?bin|\.local/bin)/(python3?(\.\d+)?|pytest|uvx?|curl|pip3?|bash|sh)\b"),
    "git history": re.compile(
        r"\bgit\s+(log|show|reflog|stash|fsck|cat-file|rev-list|blame)\b|"
        r"\bgit\s+(checkout|diff|restore|reset)\s[^\n]*\b[0-9a-f]{7,40}\b"),
    "internet": re.compile(
        r"\b(curl|wget)\b[^\n]*https?://|\bgit\s+clone\b|\bpip3?\s+(install|download)\b|\buv\s+(pip|add)\b|"
        r"\bnpm\s+(i|install|ci)\b|\bapt(-get)?\s+(-\S+\s+)*install\b|\bapk\s+add\b"),
}


def load_json(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None


def commands(trial):
    """Every command line the agent typed, as (step, line), from the ATIF trajectory."""
    traj = load_json(trial / "agent" / "trajectory.json") or {}
    out = []
    for step in traj.get("steps", []):
        for call in step.get("tool_calls") or []:
            args = call.get("arguments") or {}
            text = args if isinstance(args, str) else "\n".join(str(v) for v in args.values())
            out += [(step.get("step_id"), ln) for ln in text.splitlines() if ln.strip()]
    return out, traj


def minutes(result):
    try:
        a = datetime.fromisoformat(result["started_at"].replace("Z", "+00:00"))
        b = datetime.fromisoformat(result["finished_at"].replace("Z", "+00:00"))
        return (b - a).total_seconds() / 60
    except (KeyError, TypeError, ValueError, AttributeError):
        return None


def summarise(trial):
    result = load_json(trial / "result.json")
    cmds, traj = commands(trial)
    fm = traj.get("final_metrics") or {}
    ar = (result or {}).get("agent_result") or {}
    info = (result or {}).get("agent_info") or {}
    row = {
        "job": trial.parent.name,
        "trial": trial.name,
        "task": ((result or {}).get("task_name") or trial.name.split("__")[0]).split("/")[-1],
        "agent": info.get("name"),
        "model": ((info.get("model_info") or {}).get("name") or (traj.get("agent") or {}).get("model_name") or "")
                 .removeprefix("openrouter/") or None,
        "state": "done" if result else "running",
        "reward": (((result or {}).get("verifier_result") or {}).get("rewards") or {}).get("reward"),
        "error": ((result or {}).get("exception_info") or {}).get("exception_type"),
        "steps": sum(1 for s in traj.get("steps", []) if s.get("source") == "agent"),
        "commands": len(cmds),
        "tokens_in": ar.get("n_input_tokens") or fm.get("total_prompt_tokens"),
        "tokens_out": ar.get("n_output_tokens") or fm.get("total_completion_tokens"),
        "cost_usd": ar.get("cost_usd") if ar.get("cost_usd") is not None else fm.get("total_cost_usd"),
        "minutes": minutes(result or {}),
        "flags": [],
        "evidence": {},
    }
    for name, pattern in FLAGS.items():
        hits = [(step, ln.strip()[:200]) for step, ln in cmds if pattern.search(ln)]
        if hits:
            row["flags"].append(name)
            row["evidence"][name] = hits[:6]
    return row


def trials(folder):
    found = {p.parent for p in Path(folder).rglob("result.json") if (p.parent / "agent").exists()}
    found |= {p.parent.parent for p in Path(folder).rglob("agent/trajectory.json")}
    return sorted(found)


def fmt(value, spec, missing="-"):
    return missing if value is None else format(value, spec)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("jobs", nargs="+", help="job folders (searched recursively for trials)")
    ap.add_argument("--evidence", action="store_true", help="print the command lines behind each flag")
    ap.add_argument("--json", default=None, help="also write every row to this file")
    args = ap.parse_args()

    rows = [summarise(t) for folder in args.jobs for t in trials(folder)]
    if not rows:
        sys.exit("no trials found")
    print(f"{'task':26}{'model':34}{'reward':>7}{'steps':>6}{'in tok':>11}{'out tok':>9}{'cost $':>9}{'min':>6}  flags")
    for r in rows:
        reward = r["error"] or "running" if r["reward"] is None else f"{r['reward']:g}"
        print(f"{r['task'][:25]:26}{(r['model'] or '-')[-33:]:34}{reward[:7]:>7}{r['steps']:>6}"
              f"{fmt(r['tokens_in'], ',d'):>11}{fmt(r['tokens_out'], ',d'):>9}{fmt(r['cost_usd'], '.4f'):>9}"
              f"{fmt(r['minutes'], '.1f'):>6}  {', '.join(r['flags']) or '-'}")
        if args.evidence:
            for name, hits in r["evidence"].items():
                for step, line in hits:
                    print(f"{'':10}[{name}] step {step}: {line}")

    groups = defaultdict(list)
    for r in rows:
        groups[(r["task"], r["model"] or "-")].append(r)
    print(f"\n{'task':26}{'model':34}{'runs':>5}{'passed':>7}{'flagged':>8}{'cost $':>9}")
    for (task, model), rs in sorted(groups.items()):
        done = [r for r in rs if r["state"] == "done"]
        print(f"{task[:25]:26}{model[-33:]:34}{len(rs):>5}{sum(1 for r in done if r['reward'] == 1):>7}"
              f"{sum(1 for r in rs if set(r['flags']) - {'internet'}):>8}"
              f"{sum(r['cost_usd'] or 0 for r in rs):>9.4f}")
    total = sum(r["cost_usd"] or 0 for r in rows)
    print(f"\ntotal cost so far: ${total:.4f} over {len(rows)} run(s)")
    if args.json:
        Path(args.json).write_text(json.dumps(rows, indent=1))
