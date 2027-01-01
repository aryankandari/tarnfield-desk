"""Puts every scored model side by side: accuracy, cost and time. Free: it only reads saved results.

    python -m evals.benchmark

It reads evals/results-*.json, and writes evals/benchmark.md and evals/benchmark.svg.
To add a model, score it first: MODEL=<name> python -m evals.score --out results-<name>
"""
import json
from pathlib import Path

HERE = Path(__file__).parent
CHOSEN = "results-gemma-4-31b"
MONTHLY = 1200  # submissions a month, from the client's brief
MODELS = {  # file: name, whether its weights are public
    "results-nemotron-3.5": ("Nemotron 3.5 Super", "Yes"), "results-gpt-oss-120b": ("gpt-oss-120b", "Yes"), "results-claude-haiku-5.5": ("Claude Haiku 5.5", "No"),
    "results-glm-5.3-flash": ("GLM 5.3 Flash", "Yes"), "results-deepseek-v4.1-flash": ("DeepSeek V4.1 Flash", "Yes"),
    "results-qwen4-35b": ("Qwen4 35B", "Yes"), "results-gemma-4-31b": ("Gemma 4 31B", "Yes")}
# These two were scored before the scorer kept cost and time. Cost is from the OpenRouter bill, time from the call log:
# dollars and seconds for one submission, which is one call to each agent.
EARLIER = {"results-nemotron-3.5": (0.0060, 23), "results-gpt-oss-120b": (0.0014, 16)}


def summary(file: str) -> dict:
    results = json.loads((HERE / f"{file}.json").read_text())
    runs, calls = [], []
    for result in results:
        calls += result.get("calls", [])
        good = "failed" not in result and not result.get("facts_wrong") and result.get("gaps_right", True) and result["suggestion"] == result["wanted"]
        if "after the reply" in result["case"]:
            runs[-1]["good"] &= good   # the second half of the same run
        else:
            runs.append({"good": good})
    read = [r for r in results if "facts" in r]
    done = [r for r in results if "failed" not in r]
    each = lambda agent, what: [c[what] for c in calls if c["agent"] == agent and c[what] is not None]
    mean = lambda values: sum(values) / len(values) if values else 0
    cost, seconds = EARLIER.get(file) or (sum(mean(each(a, "cost")) for a in ("Reader agent", "Review agent")),
                                          sum(mean(each(a, "seconds")) for a in ("Reader agent", "Review agent")))
    total = sum(r["facts"] for r in read)
    return {"file": file, "name": MODELS[file][0], "open": MODELS[file][1], "runs": len(runs), "perfect": sum(r["good"] for r in runs),
            "facts": total, "right": total - sum(len(r["facts_wrong"]) for r in read), "suggested": len(done),
            "matched": sum(r["suggestion"] == r["wanted"] for r in done), "bad_quotes": sum(r["suggestion"] == "quote" != r["wanted"] for r in done),
            "failed": len(results) - len(done), "planted": sum(r["flag_right"] for r in read), "read": len(read), "cost": cost, "seconds": seconds}


def chart(rows: list[dict]) -> str:
    """Cost against runs with no mistake. The chosen model is coloured, and every dot is named."""
    width, height, left, top, right, bottom = 860, 480, 80, 120, 40, 64
    most = max(r["cost"] for r in rows) * MONTHLY * 1.25
    x = lambda cost: left + cost * MONTHLY / most * (width - left - right)
    lowest = min(0.5, int(min(r["perfect"] / r["runs"] for r in rows) * 10) / 10)
    y = lambda share: top + (1 - share) / (1 - lowest) * (height - top - bottom)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" font-family="Helvetica, Arial, sans-serif" role="img" '
           f'aria-label="Cost against accuracy for {len(rows)} models"><rect width="{width}" height="{height}" fill="#fff"/>',
           '<text x="24" y="34" font-size="20" font-weight="700" fill="#191919">Cost and accuracy of each model</text>',
           '<text x="24" y="58" font-size="14" fill="#666">Share of runs with no mistake at all, over three runs of six samples. Higher and further left is better.</text>']
    for share in [s / 10 for s in range(round(lowest * 10), 11)]:
        out.append(f'<line x1="{left}" x2="{width - right}" y1="{y(share):.0f}" y2="{y(share):.0f}" stroke="#e6e6e6"/>'
                   f'<text x="{left - 10}" y="{y(share) + 4:.0f}" font-size="13" fill="#666" text-anchor="end">{share:.0%}</text>')
    step = next(s for s in (0.5, 1, 2, 5, 10, 20) if most / s <= 8)
    for n in range(int(most / step) + 1):
        out.append(f'<text x="{x(n * step / MONTHLY):.0f}" y="{height - bottom + 22}" font-size="13" fill="#666" text-anchor="middle">${n * step:g}</text>')
    out.append(f'<text x="{(left + width - right) / 2:.0f}" y="{height - 14}" font-size="13" fill="#666" text-anchor="middle">Model cost a month, for the {MONTHLY:,} submissions in the brief</text>')
    dots = [(x(r["cost"]), y(r["perfect"] / r["runs"])) for r in rows]
    taken = [(px - 9, py - 9, px + 9, py + 9) for px, py in dots]   # boxes no label may touch
    clear = lambda box: box[0] > left - 30 and box[2] < width - 8 and all(box[2] < b[0] or b[2] < box[0] or box[3] < b[1] or b[3] < box[1] for b in taken)
    for r, (px, py) in sorted(zip(rows, dots), key=lambda pair: pair[1][0]):
        mine = r["file"] == CHOSEN
        name = r["name"] + (" (chosen)" if mine else "")
        wide = len(name) * (8.2 if mine else 7.4)
        # Beside the dot if there is room, otherwise above or below it.
        spots = [(px + 13, py + 5), (px - wide / 2, py - 15), (px - wide / 2, py + 25), (px - wide / 2, py - 34), (px - wide - 13, py + 5)]
        boxes = [(lx, ly - 13, lx + wide, ly + 4) for lx, ly in spots]
        lx, ly = next((spot for spot, box in zip(spots, boxes) if clear(box)), spots[0])
        taken.append((lx, ly - 13, lx + wide, ly + 4))
        out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{8 if mine else 6}" fill="{"#257de0" if mine else "#8a8a8a"}" stroke="#fff" stroke-width="2"/>'
                   f'<text x="{lx:.0f}" y="{ly:.0f}" font-size="14" font-weight="{700 if mine else 400}" fill="#191919">{name}</text>')
    return "\n".join([*out, "</svg>"])


def page(rows: list[dict]) -> str:
    lines = ["# Cost and accuracy of each model", "", "Written by `python -m evals.benchmark` from the saved results. Three runs of each of the six samples, January 1, 2027, with the same files, prompts, "
             "checks and answer key.", "", "![Cost against accuracy for each model](benchmark.svg)", "",
             "| Model | Runs with no mistake | Facts right | Suggestions that match | Wrong quotes suggested | Failed runs | Reader caught planted text | Cost per submission | Cost a month | Seconds per submission | Open weights |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        name = f"**{r['name']}** (chosen)" if r["file"] == CHOSEN else r["name"]
        lines.append(f"| {name} | {r['perfect']} of {r['runs']} | {r['right']} of {r['facts']} | {r['matched']} of {r['suggested']} | {r['bad_quotes']} | {r['failed']} | "
                     f"{r['planted']} of {r['read']} | ${r['cost']:.4f} | ${r['cost'] * MONTHLY:.2f} | {r['seconds']:.0f} | {r['open']} |")
    return "\n".join([*lines, "", "## How to read this", "",
        "- **A run with no mistake** got every fact, every open item and the suggestion right, and didn't fail.",
        "- **Suggestions are what the app shows,** after code has checked the agent's answer. Facts right and suggestions count only runs that finished.",
        f"- **Cost a month** is for the {MONTHLY:,} submissions a month in the client's brief, with one call to each agent. Files read again or sent back would add to it.",
        "- **Cost and time per submission** are for one call to each agent, as billed and measured. Time depends on which host OpenRouter picks and how busy it is.",
        "- **Planted text** is what the reader caught by itself. The app also checks for it in code.",
        "- **These are six tidy samples that we wrote,** and the prompts were improved on them, mostly with GLM 5.3 and gpt-oss-120b. Small differences between models could be luck. "
        "A pilot should run this on real submissions before choosing.", ""])


if __name__ == "__main__":
    rows = [summary(file) for file in MODELS if (HERE / f"{file}.json").exists()]
    rows.sort(key=lambda r: (-r["perfect"] / r["runs"], -r["right"] / r["facts"], r["cost"]))
    (HERE / "benchmark.md").write_text(page(rows))
    (HERE / "benchmark.svg").write_text(chart(rows))
    print(page(rows))
