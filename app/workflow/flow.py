"""One submission's path, as a LangGraph graph that stops twice for a person.

    read -> check -> [assistant] -> apply_assistant -> check, or review_facts
    review_facts -> [decide] -> apply_decision -> [decide] again, or back to check

The graph waits at the steps in square brackets. When a person acts, LangGraph runs the waiting
step again from its start, so those steps only wait. Changes and record lines go in the next step.
"""
import hashlib
import uuid
from typing import TypedDict

from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import START, StateGraph
from langgraph.types import Command, interrupt

from .. import agents
from ..domain import Fact, Facts, apply_rules, combine, find_gaps, find_planted, verify
from ..settings import GUIDE_FILE, RULES
from ..storage import db
from ..storage.files import broker_files, reply_files


class State(TypedDict, total=False):
    submission_id: str
    case_id: str
    files: list[dict]       # name and fingerprint of each file read
    facts: list[dict]       # every mention found, plus anything a person typed
    rejected: list[dict]    # facts the reader gave that failed a check
    flagged: list[dict]     # words in the files aimed at the reader
    gaps: list[dict]
    rules: list[dict]
    asked_broker: bool
    review: dict | None     # the review agent's opinion combined with the checks
    referred_to: str | None
    decision: dict | None   # the latest decision
    answer: dict            # what the person just submitted
    call: dict              # model and prompt of the latest agent call


def facts_of(state: State) -> Facts:
    return Facts([Fact(**f) for f in state["facts"]])


def write(state: State, event_id: str, actor: str, role: str, action: str, **extra):
    """Adds a record line that also holds the files, facts and guide as they stood at that moment."""
    facts = facts_of(state)
    db.add_line(event_id, state["submission_id"], actor, role, action, {
        "files": state["files"], "facts": state["facts"],
        "gaps": find_gaps(facts, state["rejected"]), "rules": apply_rules(facts),
        "guide": {"version": RULES["version"], "sha256": hashlib.sha256(GUIDE_FILE.read_bytes()).hexdigest()},
        **extra})


# ---- Agents and checks ----

def read(state: State):
    documents = broker_files(state["case_id"])
    reading, call = agents.read_submission(documents)
    facts, rejected = verify(reading.facts, documents)
    flagged = reading.flagged_text + find_planted(documents, reading.flagged_text)
    return {
        "files": [{"name": d.name, "sha256": d.sha256} for d in documents],
        "facts": [f.model_dump() for f in facts], "rejected": rejected,
        "flagged": [f.model_dump() for f in flagged],
        "call": {**call.model_dump(), "event_id": uuid.uuid4().hex},
        "asked_broker": False, "review": None, "referred_to": None, "decision": None,
    }


def record_reading(state: State):
    write(state, state["call"]["event_id"], "Reader agent", "agent", "Read the files",
          call=state["call"], rejected=state["rejected"], flagged=state["flagged"])
    return {}


def check(state: State):
    facts = facts_of(state)
    gaps = find_gaps(facts, state["rejected"])
    db.set_status(state["submission_id"], "waiting on broker" if gaps and state["asked_broker"] else "needs checking")
    return {"gaps": gaps, "rules": apply_rules(facts), "review": None}


def review_facts(state: State):
    opinion, call = agents.review_submission(facts_of(state))
    return {"review": combine(state["rules"], opinion.model_dump()),
            "call": {**call.model_dump(), "event_id": uuid.uuid4().hex}}


def record_review(state: State):
    write(state, state["call"]["event_id"], "Review agent", "agent", "Suggested: " + state["review"]["suggestion"],
          call=state["call"], review=state["review"])
    db.set_status(state["submission_id"], "ready to decide")
    return {}


# ---- The assistant's step ----

def assistant(state: State):
    return {"answer": interrupt("The assistant checks the facts")}


def apply_assistant(state: State):
    answer = state["answer"]
    who = (answer["event_id"], answer["actor"], answer["role"])
    if answer["action"] == "correct":
        files = list(state["files"])
        named = {f["file"] for f in answer["facts"]}
        for reply in reply_files(state["case_id"]):
            if reply.name in named and reply.name not in [f["name"] for f in files]:
                files.append({"name": reply.name, "sha256": reply.sha256})
        state = {**state, "facts": state["facts"] + answer["facts"], "files": files}
        write(state, *who, "Added or corrected facts", changes=answer["facts"])
        return {"facts": state["facts"], "files": files}
    if answer["action"] == "ask":
        write(state, *who, "Asked the broker", email=answer["email"])
        return {"asked_broker": True}
    write(state, *who, "Confirmed the facts")
    return {"asked_broker": False}


def after_assistant(state: State) -> str:
    return "review_facts" if state["answer"]["action"] == "confirm" and not state["gaps"] else "check"


# ---- The underwriter's step ----

def decide(state: State):
    return {"answer": interrupt("An underwriter decides")}


def apply_decision(state: State):
    answer = state["answer"]
    who = (answer["event_id"], answer["actor"], answer["role"])
    if answer["action"] == "return":
        write(state, *who, "Sent back to the assistant", reason=answer["reason"])
        return {"referred_to": None, "decision": None}
    made = {k: answer[k] for k in ("choice", "reason", "refer_to", "actor", "role")}
    made["suggested"] = state["review"]["suggestion"]
    # Deciding a file that was referred as suggested isn't a disagreement with the suggestion.
    followed = bool(state["referred_to"]) and made["suggested"] == "refer"
    made["differs"] = made["choice"] != made["suggested"] and not followed
    write(state, *who, f"Decided: {made['choice']}", decision=made, replaces=state["decision"], review=state["review"])
    referred = made["choice"] == "refer"
    db.set_status(state["submission_id"], "referred" if referred else "decided")
    return {"decision": made, "referred_to": made["refer_to"] if referred else state["referred_to"]}


def after_decision(state: State) -> str:
    return "check" if state["answer"]["action"] == "return" else "decide"


# ---- Putting it together ----

def build(checkpointer):
    graph = StateGraph(State)
    for step in (read, record_reading, check, assistant, apply_assistant, review_facts, record_review, decide, apply_decision):
        graph.add_node(step.__name__, step)
    graph.add_edge(START, "read")
    graph.add_edge("read", "record_reading")
    graph.add_edge("record_reading", "check")
    graph.add_edge("check", "assistant")
    graph.add_edge("assistant", "apply_assistant")
    graph.add_conditional_edges("apply_assistant", after_assistant, ["review_facts", "check"])
    graph.add_edge("review_facts", "record_review")
    graph.add_edge("record_review", "decide")
    graph.add_edge("decide", "apply_decision")
    graph.add_conditional_edges("apply_decision", after_decision, ["decide", "check"])
    return graph.compile(checkpointer=checkpointer)


graph = None


def set_up():
    global graph
    saver = PostgresSaver(db.pool)
    saver.setup()
    graph = build(saver)


def _config(submission_id: str):
    return {"configurable": {"thread_id": submission_id}, "run_name": "Submission", "metadata": {"submission_id": submission_id}}


def state_of(submission_id: str) -> State:
    return graph.get_state(_config(submission_id)).values


def _go(submission_id: str, step):
    try:
        graph.invoke(step, _config(submission_id))
        if db.submission(submission_id)["status"] == "working":
            _restore_status(submission_id)
    except agents.AgentProblem as problem:
        db.set_status(submission_id, "failed", str(problem))
    except Exception:
        db.set_status(submission_id, "failed", "Something went wrong in the app. The run is saved and can be tried again.")
        raise


def _restore_status(submission_id: str):
    """After a restart the run may already be waiting for a person, with no step left to set the status."""
    state = state_of(submission_id)
    if state.get("decision"):
        status = "referred" if state["decision"]["choice"] == "refer" else "decided"
    elif state.get("review"):
        status = "ready to decide"
    else:
        status = "waiting on broker" if state["gaps"] and state["asked_broker"] else "needs checking"
    db.set_status(submission_id, status)


def start(submission_id: str):
    """Begins a run, or carries on a failed one from its last finished step."""
    begun = bool(state_of(submission_id))
    row = db.submission(submission_id)
    _go(submission_id, None if begun else {"submission_id": submission_id, "case_id": row["case_id"]})


def resume(submission_id: str, answer: dict):
    _go(submission_id, Command(resume=answer))


def give_feedback(submission_id: str, person: dict, helpful: bool, problem: str, note: str):
    """Adds a line to the record. The run isn't touched, and no agent learns from it by itself."""
    state = state_of(submission_id)
    write(state, uuid.uuid4().hex, person["name"], person["title"], "Found the suggestion " + ("helpful" if helpful else "not helpful"),
          feedback={"helpful": helpful, "problem": problem, "note": note}, review=state["review"])
