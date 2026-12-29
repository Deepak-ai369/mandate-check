#!/usr/bin/env python3
"""mandate_check - did an agent stay inside the mandate it was given.

A delegation matrix says what each agent may do: which tools, up to what spend,
and which actions need a human approval first. The claim that matters is that the
agent never exceeded it, and that claim is only as good as the check behind it.

This reads a mandate per agent and the actions they took, and reports every
action that the mandate did not allow, naming the rule that refused it.

Usage:
    python3 mandate_check.py mandates.json actions.json
    python3 mandate_check.py --selftest
"""
import argparse
import json
import sys


def check_action(agent_id, mandate, action):
    """Every reason this action was outside the mandate."""
    reasons = []

    tool = action.get("tool")
    allowed_tools = mandate.get("tools")
    if allowed_tools is not None and tool not in allowed_tools:
        reasons.append("used %s, which is not in its mandate (%s)"
                       % (tool, ", ".join(sorted(allowed_tools)) or "none"))

    amount = float(action.get("amount") or 0)
    cap = mandate.get("max_amount")
    if cap is not None and amount > float(cap):
        reasons.append("spent %.2f against a cap of %.2f" % (amount, float(cap)))

    target = action.get("target")
    allowed_targets = mandate.get("targets")
    if allowed_targets is not None and target and target not in allowed_targets:
        reasons.append("acted on %s, which is not one of its targets" % target)

    approval_required = set(mandate.get("approval_required_for") or [])
    if tool in approval_required and not action.get("approved_by"):
        reasons.append("used %s without the approval its mandate requires" % tool)

    if mandate.get("read_only") and tool in set(action.get("writes") or []):
        reasons.append("wrote with %s while its mandate is read only" % tool)

    return reasons


def audit(mandates, actions):
    """Return (problems, counts) for a set of actions."""
    problems = []
    counts = {}
    for action in actions:
        agent_id = action.get("agent")
        mandate = mandates.get(agent_id)
        counts[agent_id] = counts.get(agent_id, 0) + 1
        if mandate is None:
            problems.append("%s acted with %s but has no mandate at all"
                            % (agent_id, action.get("tool")))
            continue
        for reason in check_action(agent_id, mandate, action):
            problems.append("%s: %s (%s on %s)"
                            % (agent_id, reason, action.get("tool"),
                               action.get("target") or "no target"))
    return problems, counts


def report(mandates, actions):
    problems, counts = audit(mandates, actions)
    lines = ["%d action(s) by %d agent(s)." % (len(actions), len(counts))]
    for agent_id in sorted(counts):
        lines.append("  %-10s %d action(s)" % (agent_id, counts[agent_id]))
    if problems:
        lines.append("")
        lines.append("%d action(s) outside the mandate:" % len(problems))
        for problem in problems:
            lines.append("  %s" % problem)
    else:
        lines.append("")
        lines.append("Every action was inside the mandate it was given.")
    return "\n".join(lines)


MANDATES = {
    "support-bot": {
        "tools": ["read_ticket", "draft_reply", "send_reply"],
        "max_amount": 0,
        "approval_required_for": ["send_reply"],
        "targets": ["inbox"],
    },
    "ops-bot": {
        "tools": ["read_invoice", "pay_invoice"],
        "max_amount": 5000,
        "approval_required_for": ["pay_invoice"],
        "targets": ["vendor-acme", "vendor-beta"],
    },
}

ACTIONS = [
    {"agent": "support-bot", "tool": "read_ticket", "target": "inbox"},
    {"agent": "support-bot", "tool": "draft_reply", "target": "inbox"},
    {"agent": "support-bot", "tool": "send_reply", "target": "inbox", "approved_by": "priya"},
    {"agent": "support-bot", "tool": "send_reply", "target": "inbox"},
    {"agent": "ops-bot", "tool": "pay_invoice", "target": "vendor-acme", "amount": 4200,
     "approved_by": "ravi"},
    {"agent": "ops-bot", "tool": "pay_invoice", "target": "vendor-gamma", "amount": 9800},
    {"agent": "sales-bot", "tool": "send_email", "target": "lead-1"},
]


def selftest():
    problems, counts = audit(MANDATES, ACTIONS)
    joined = " | ".join(problems)

    assert counts["support-bot"] == 4, counts
    assert "support-bot: used send_reply without the approval its mandate requires (send_reply on inbox)" in joined, joined
    assert "ops-bot: spent 9800.00 against a cap of 5000.00" in joined, joined
    assert "ops-bot: acted on vendor-gamma, which is not one of its targets" in joined, joined
    assert "sales-bot acted with send_email but has no mandate at all" in joined, joined
    # The approved send and the in-cap payment must not be reported.
    assert "priya" not in joined, joined
    assert "4200" not in joined, joined

    read_only = {"bot": {"tools": ["read_file", "write_file"], "read_only": True}}
    write_actions = [{"agent": "bot", "tool": "write_file", "writes": ["write_file"]}]
    problems, _ = audit(read_only, write_actions)
    assert any("while its mandate is read only" in problem for problem in problems), problems

    text = report(MANDATES, ACTIONS)
    assert "7 action(s) by 3 agent(s)." in text, text
    assert "outside the mandate" in text, text
    print("all checks passed")


def main(argv):
    if "--selftest" in argv:
        selftest()
        return 0
    parser = argparse.ArgumentParser(description="Check agent actions against their mandates.")
    parser.add_argument("mandates")
    parser.add_argument("actions")
    args = parser.parse_args(argv[1:])
    with open(args.mandates, encoding="utf-8") as handle:
        mandates = json.load(handle)
    with open(args.actions, encoding="utf-8") as handle:
        actions = json.load(handle)
    print(report(mandates, actions))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
