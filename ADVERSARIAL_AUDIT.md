# Adversarial FPL audit (first implementation)
This branch implements **official-data verification**, not a finished six-GW transfer optimizer or six autonomous agents.

Run: `python -m unittest discover -s tests -p 'test_audit_fpl.py' -v`; `python -m scripts.audit_fpl`.

The audit validates FPL player IDs, club mappings, deadline, gameweek, squad snapshot freshness, and latest match minutes/points. It deliberately reports **CONDITIONAL** when live editable squad, bank, FTs or selling prices are not verified. Official public FPL API endpoints are undocumented and may change. No passwords or cookies are used.

Review roles required before actionable advice: independent projection researcher, fixture strategist, lineup/transfer optimizer, adversarial critic, backtest auditor, and final gate. These roles are **not deployed** by this PR. Their outputs must cite model, timestamp, player IDs, same-horizon comparisons, and roll baseline. No automated transfers.

See DECISION_POLICY.md and issue #10 for remaining milestones.