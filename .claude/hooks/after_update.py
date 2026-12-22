"""Takes every code update through the project's agents, in this order:

    code-reviewer  ->  fixes  ->  test-runner  ->  docs-updater

The hooks in .claude/settings.json start this script at four moments:

  PreToolUse     Claude wants to start an agent: refuse if it is not its turn yet
  SubagentStart  an agent starts: note which version of the code it looks at
  SubagentStop   it is done: note how many problems it wants fixed in that version
  Stop           Claude wants to finish: send it back while a step is missing

The version is a fingerprint of the source files, so changes made outside Claude
(PyCharm, git pull) count too. Changes to docs and pictures do not. After a fix the
version is new, so the review comes first again and the tests stay locked until then.
"""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]

REVIEW, TESTS, DOCS = ORDER = ["code-reviewer", "test-runner", "docs-updater"]
VERDICT = re.compile(r"MUST FIX\W+(\d+)")  # the last line of a review or test report
MAX_REMINDERS = 3  # per step; then tell the user instead, so Claude can never loop

NOT_SOURCE = {"build", "dist", "venv", "__pycache__"}


def notes_folder():
    """Where to remember what was checked: in .git, which all worktrees of the project share."""
    git = PROJECT / ".git"
    if git.is_file():  # in a worktree it only says "gitdir: <project>/.git/worktrees/<name>"
        git = Path(git.read_text().split(":", 1)[1].strip()).parents[1]
    return git / "after-update"


def is_source(name):
    return (name.endswith((".py", ".spec")) or name == "pytest.ini"
            or name.startswith("requirements") and name.endswith(".txt"))


def code_version():
    fingerprint = hashlib.sha256()
    for folder, subfolders, names in os.walk(PROJECT):
        subfolders[:] = sorted(s for s in subfolders if s not in NOT_SOURCE and not s.startswith("."))
        for name in sorted(filter(is_source, names)):
            path = Path(folder, name)
            content = path.read_bytes().replace(b"\r\n", b"\n")  # line endings are not an update
            fingerprint.update(f"{path.relative_to(PROJECT).as_posix()}\0{len(content)}\0".encode())
            fingerprint.update(content)
    return fingerprint.hexdigest()


def read(*note):
    path = notes_folder().joinpath(*note)
    return json.loads(path.read_text()) if path.exists() else {}


def write(*note, **content):
    path = notes_folder().joinpath(*note)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(content))


def first_unfinished(agents, version):
    """The first of these agents that has not cleared this version of the code,
    and how many problems it wants fixed (0: it has not looked yet)."""
    for agent in agents:
        report = read(version, agent)
        if not report:
            return agent, 0
        if report["must_fix"]:
            return agent, report["must_fix"]
    return None, 0


def what_to_do(agent, must_fix):
    if must_fix:
        found = f"{agent} found {must_fix} problem(s) that must be fixed." if agent == REVIEW else \
            f"{must_fix} test problem(s) must be fixed."
        return (f"{found} Fix them, then run {REVIEW} again. Ask the user instead if a fix needs "
                "their decision, or if this was already the third round.")
    return {
        REVIEW: f"{REVIEW} has not checked this version of the code yet. Run it now and wait for its report.",
        TESTS: f"The review has nothing left to fix. Run {TESTS} now.",
        DOCS: f"The tests are fine. Run {DOCS} now, with the reports of {REVIEW} and {TESTS} in its prompt. "
              "Then tell the user what was found, what was fixed and what can wait.",
    }[agent]


def agent_requested(event):
    wanted = event["tool_input"].get("subagent_type")
    if wanted not in ORDER:
        return
    agent, must_fix = first_unfinished(ORDER[:ORDER.index(wanted)], code_version())
    if agent:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": f"It is not {wanted}'s turn yet. {what_to_do(agent, must_fix)}",
        }}))


def agent_started(event):
    write("running", event["agent_id"], version=code_version())


def agent_finished(event):
    agent = event["agent_type"]
    verdicts = VERDICT.findall(event.get("last_assistant_message") or "")
    if agent != DOCS and not verdicts:
        if not event.get("stop_hook_active"):
            print(json.dumps({"decision": "block", "reason": "Send your complete report again, and end it with "
                              "the line 'MUST FIX: ' and the number of problems that must be fixed."}))
        return  # without a verdict the step stays open
    version = read("running", event["agent_id"]).get("version") or code_version()
    write(version, agent, must_fix=int(verdicts[-1]) if verdicts else 0)


def claude_wants_to_finish(event):
    if event.get("permission_mode") == "plan":
        return  # nothing may be changed in plan mode, so the steps cannot be done

    version = code_version()
    agent, must_fix = first_unfinished(ORDER, version)
    if not agent:
        return
    if any(task.get("agent_type") in ORDER for task in event.get("background_tasks") or []):
        return  # still working; Claude wakes up when it reports, and this runs again
    if must_fix and (event.get("last_assistant_message") or "").rstrip().endswith("?"):
        return  # waiting for the user's decision about a fix

    last = read(version, "reminders")
    count = last["count"] + 1 if last.get("step") == [agent, must_fix] else 1
    write(version, "reminders", step=[agent, must_fix], count=count)
    if count <= MAX_REMINDERS:
        print(json.dumps({"decision": "block", "reason": "The user wants every code update to go through review, "
                          f"fixes, tests and docs, in this order. {what_to_do(agent, must_fix)}"}))
    elif count == MAX_REMINDERS + 1:
        print(json.dumps({"systemMessage": "The code changed, but the checks after it are not finished. "
                                           f"Next step: {'fix what ' if must_fix else ''}{agent}"
                                           f"{' found' if must_fix else ''}."}))


HANDLERS = {
    "PreToolUse": agent_requested,
    "SubagentStart": agent_started,
    "SubagentStop": agent_finished,
    "Stop": claude_wants_to_finish,
}

if __name__ == "__main__":
    event = json.load(sys.stdin.buffer)
    HANDLERS[event["hook_event_name"]](event)
