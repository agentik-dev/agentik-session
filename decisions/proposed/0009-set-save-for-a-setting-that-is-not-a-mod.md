---
adr: 9
title: set --save for a setting that is not a model tier
status: proposed
area: The verbs that write
date: 2026-11-17
source: the owner's answer to decision 9, the owner's answer to hq's decision 41 on 2026-11-12, moved here by the owner's answer to hq's decision 43
---
# ADR 9: set --save for a setting that is not a model tier

## Context
(2026-11-17; the owner's answer to decision 9, the owner's answer to hq's decision 41 on 2026-11-12, moved here by the owner's answer to hq's decision 43)

No command an agent can run changes posture for later sessions: a setting other than a model tier is kept only by a person's hand edit of the user's profiles file. Evidence: `cmd_set`, `_set_tier`, `_set_cap`, `_layer_file` and `_save_tier` in `plugin/lib/claude_session/cli.py`, and `_user_file` in `plugin/lib/claude_session/resolver.py`.

## Decision
- 9.1 `agentik session set tier.<role> <model> --save` MUST write the tier into the top-level `tiers:` block of the user's `profiles.yaml`, or with `--save repo` of the repo's `.claude/agentik/config.yaml`.
- 9.2 `agentik session set <key> <value> --save`, for a key of `SETTABLE`, MUST exit 2, write no file, and name the `profiles: <name>:` block of the user's `profiles.yaml` to edit by hand.
- 9.3 `agentik session set cap <value> --save` MUST exit 2 and write no file.

## Consequences
A contributor adds no verb or flag that writes a profile field for later sessions; a new setting other than a model tier is documented as a hand edit of the user's `profiles.yaml`.

## Coverage
- 9.2: A session setting that is not a model tier is kept by a hand edit of the user's profiles file.
- 9.1 to 9.3: `agentik session set <key> <value> --save` writes a model tier alone, to the user's file or the repo's.
- 9.2 to 9.3: For any other key it refuses with exit 2 and names the file and the block to edit, so no command an agent can run changes posture for later sessions.
