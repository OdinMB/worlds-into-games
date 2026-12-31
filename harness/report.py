"""What a simulated run writes: the report of how the roads went (`report.json`, and
`summary.md` to read), and a told road as a reader reads it, for `episodes/`."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

View = dict[str, Any]


def episode_text(index: int, threshold: View, events: list[tuple[str, View]]) -> str:
    """One told threshold as a reader reads it."""
    lines = [f"## {index + 1}. {threshold['challenge']['name']}", "",
             threshold["challenge"]["opening"], ""]
    for name, payload in events:
        if name == "retold":
            lines += ["*(The teller loses the thread, and begins again.)*", ""]
        elif name == "step":
            lines += [f"### {payload['title']}", ""]
        elif name == "beat":
            lines += [f"- **{payload['actor']}**: {payload['line']}"]
        elif name == "step-end":
            consequence = payload["consequence"]
            if consequence:
                word = "Gained" if consequence["kind"] == "gained" else "Lost"
                grave = " (grave)" if consequence["grave"] else ""
                target = f", {consequence['target']}" if consequence["target"] else ""
                lines += ["", f"> {word}{grave}: {consequence['name']}{target}", ""]
            else:
                lines += [""]
        elif name == "told":
            lines += [payload["epilogue"], ""]
            lines += [f"- {d['member']}: {d['line']}" for d in payload["debrief"]]
            lines += [""]
        elif name == "untold":
            lines += [f"*(Untold: {payload['failure']}.)*", ""]
    return "\n".join(lines)


def build(details: list[View], tally: dict[str, Any], spend: View, *, world: str, runs: int,
          judge: str, style: str, road_length: int) -> View:
    """The report of the roads played: how they ended, how far they reached, the tellings, what
    the game refused, the broken promises, the spend, the resting places, and gains and losses
    per threshold."""
    ended = Counter({"arrived": 0, "too-few-walk": 0, "left": 0, "stuck": 0})
    ended.update(detail["end"] for detail in details)
    reached = [sum(1 for d in details if d["crossed"] >= i) for i in range(road_length + 1)]
    per_threshold = []
    for index in range(road_length):
        records = [h[index] for h in tally["histories"] if len(h) > index]
        per_threshold.append({
            "index": index,
            "gained": sum(len(r["gained"]) for r in records),
            "lost": sum(len(r["lost"]) for r in records),
            "stayed_behind": sum(len(r["stayed_behind"]) for r in records),
        })
    return {
        "world": world, "runs": runs, "judge": judge, "style": style, "road_length": road_length,
        "ended": dict(ended), "reached": reached,
        "crossed_mean": round(sum(d["crossed"] for d in details) / len(details), 2),
        "lost_mean": round(sum(len(d["lost"]) for d in details) / len(details), 2),
        "tellings": tally["tellings"], "untold": tally["untold"], "retold": tally["retold"],
        "refused": dict(tally["refused"]), "violations": tally["violations"],
        "spend": spend,
        "actions": {**tally["actions"], "refused": dict(tally["actions_refused"])},
        "per_threshold": per_threshold,
        "runs_detail": [{k: v for k, v in d.items() if k != "id"} for d in details],
    }


def write_report(out: Path, report: View) -> Path:
    (out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    ended = report["ended"]
    lines = [
        f"# {report['runs']} simulated roads in {report['world']} ({report['judge']} judge, "
        f"{report['style']} play)",
        "",
        f"- Ended: {ended['arrived']} arrived, {ended['too-few-walk']} with too few to walk on, "
        f"{ended['left']} left, {ended['stuck']} stuck",
        f"- Thresholds crossed per run: {report['crossed_mean']} of {report['road_length']} on "
        f"average; members lost per run: {report['lost_mean']}",
        "- Runs reaching each threshold: " + ", ".join(
            f"{i + 1}: {n}" for i, n in enumerate(report["reached"][:-1])),
        f"- Tellings: {report['tellings']}; untold: {report['untold']}; "
        f"retold: {report['retold']}",
        f"- Spend: {report['spend']['calls']} calls, ${report['spend']['dollars']:.4f}",
        _actions_line(report["actions"]),
        "",
        "| Threshold | Gained | Lost | Stayed behind |",
        "|---|---|---|---|",
        *(f"| {t['index'] + 1} | {t['gained']} | {t['lost']} | {t['stayed_behind']} |"
          for t in report["per_threshold"]),
        "",
    ]
    refused = report["refused"]
    lines.append("Refused Set outs: " + ("none" if not refused else "; ".join(
        f"{problem} ({count})" for problem, count in refused.items())))
    violations = report["violations"]
    lines.append("Violations: " + ("none" if not violations else ""))
    lines += [f"- {v}" for v in violations]
    path = out / "summary.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _actions_line(actions: View) -> str:
    refused = actions["refused"]
    return (f"- Resting places: {actions['trade']} trades, {actions['recon']} recons, "
            f"{actions['tend']} tends, {actions['learn']} learns; items paid "
            f"{actions['items_paid']}, gained {actions['items_gained']}; "
            f"{actions['exchange']} exchanges; refused: " + ("none" if not refused else "; ".join(
                f"{problem} ({count})" for problem, count in refused.items())))
