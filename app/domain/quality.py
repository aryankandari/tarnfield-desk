"""How the agents are doing in daily use, counted from the record. Nothing here changes an agent.

People's corrections, returns, decisions and thumbs are already lines in the record. This adds them up
for each model and prompt version, so a person can see what to fix and whether a change helped.
"""
PROBLEMS = {"fact": "A fact was wrong", "rule": "A rule was judged wrongly", "reasons": "The reasons didn't help", "other": "Something else"}

READER = ("files_read", "facts_read", "corrected")
REVIEWER = ("suggestions", "decided", "matched", "sent_back", "up", "down")


def summarise(lines: list[dict]) -> dict:
    """Counts for each version of each agent, and the latest thumbs down. Lines must be in order."""
    readers, reviewers, now, thumbs = {}, {}, {}, {}
    for line in lines:
        seen = now.setdefault(line["submission_id"], {})
        action = line["action"]
        if action == "Read the files":
            seen["reader"] = readers.setdefault(_version(line["call"]), dict.fromkeys(READER, 0))
            seen["reader"]["files_read"] += 1
            seen["reader"]["facts_read"] += len(line["facts"])
            # Settling files that disagree, or filling in what they lack, isn't correcting the reader.
            open_items = {gap["key"] for gap in line["gaps"]}
            seen["read"] = {_key(fact) for fact in line["facts"]} - open_items
        elif line["changes"] and "reader" in seen:
            fixed = {_key(fact) for fact in line["changes"]} & seen["read"]
            seen["reader"]["corrected"] += len(fixed)
            seen["read"] -= fixed   # each fact counts once
        elif action.startswith("Suggested:"):
            seen["reviewer"] = reviewers.setdefault(_version(line["call"]), dict.fromkeys(REVIEWER, 0))
            seen["reviewer"]["suggestions"] += 1
            seen["review"], seen["open"] = line["id"], True
        elif action.startswith("Decided:") and seen.get("open"):
            # Only the first decision answers the suggestion. Later ones decide a referral or change a mind.
            seen["reviewer"]["decided"] += 1
            seen["reviewer"]["matched"] += not line["decision"]["differs"]
            seen["open"] = False
        elif action == "Sent back to the assistant" and "reviewer" in seen:
            seen["reviewer"]["sent_back"] += 1
            seen["open"] = False
        elif line["feedback"] and "reviewer" in seen:
            # A person's latest thumb on a suggestion replaces their earlier one.
            thumbs[seen["review"], line["actor"]] = (seen["reviewer"], line)
    for counts, line in thumbs.values():
        counts["up" if line["feedback"]["helpful"] else "down"] += 1
    down = [line for _, line in thumbs.values() if not line["feedback"]["helpful"]]
    return {"readers": readers, "reviewers": reviewers, "down": sorted(down, key=lambda line: -line["id"])[:20]}


def _version(call: dict) -> tuple[str, str]:
    return call["model"], call["prompt_version"]


def _key(fact: dict) -> str:
    return f"{fact['fact']}#{fact['item']}" if fact["item"] else fact["fact"]
