# mandate_check

Did an agent stay inside the mandate it was given.

A delegation matrix says what each agent may do: which tools, up to what spend,
which actions need a human approval first. The claim that matters is that the
agent never exceeded it, and that claim is only as good as the check behind it.

This reads a mandate per agent and the actions they took, and reports every
action the mandate did not allow, naming the rule that refused it.

```
$ python3 mandate_check.py mandates.json actions.json
7 action(s) by 3 agent(s).
  ops-bot    2 action(s)
  sales-bot  1 action(s)
  support-bot 4 action(s)

5 action(s) outside the mandate:
  support-bot: used send_reply without the approval its mandate requires (send_reply on inbox)
  ops-bot: spent 9800.00 against a cap of 5000.00 (pay_invoice on vendor-gamma)
  ops-bot: acted on vendor-gamma, which is not one of its targets (pay_invoice on vendor-gamma)
  ops-bot: used pay_invoice without the approval its mandate requires (pay_invoice on vendor-gamma)
  sales-bot acted with send_email but has no mandate at all
```

## What it checks

| Rule in the mandate | What it refuses |
| --- | --- |
| `tools` | any tool not on the list |
| `max_amount` | a spend above the cap |
| `targets` | an action on something outside the list |
| `approval_required_for` | a tool used with no approver recorded |
| `read_only` | a write of any kind |

An agent with no mandate at all is reported first and separately, because that is
a different problem from an agent that went too far: one is a missing grant, the
other is a broken limit.

Every refusal names the action and the target, so a reviewer can go straight to
the record instead of re-reading the log.

## Run it

```
python3 mandate_check.py mandates.json actions.json
python3 mandate_check.py --selftest
```

```json
{"ops-bot": {"tools": ["read_invoice", "pay_invoice"], "max_amount": 5000,
             "approval_required_for": ["pay_invoice"], "targets": ["vendor-acme"]}}
```

Python 3 standard library only, no dependencies.

## What it is not

It checks the log against the mandate; it does not enforce anything at runtime
and it cannot see an action that was never logged. The value is in the audit
afterwards, and in the same rules being cheap enough to run before every action.

Built by Deepak Adhikari.
