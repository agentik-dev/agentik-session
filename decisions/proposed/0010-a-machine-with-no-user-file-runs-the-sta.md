---
adr: 10
title: A machine with no user file runs the starter profile
status: proposed
area: The profiles
date: 2026-11-17
source: amended 2026-12-03, the owner's answer to decision 25, the owner's word, given in hq sitting 2026-12-03-2 and recorded in agentik-hq's history/sittings/2026-12-03-2.md
---
# ADR 10: A machine with no user file runs the starter profile

## Context
(2026-11-17; amended 2026-12-03, the owner's answer to decision 25, the owner's word, given in hq sitting 2026-12-03-2 and recorded in agentik-hq's history/sittings/2026-12-03-2.md)

A first session on a new machine should run with nothing asked of it; a person takes up the sitting discipline by naming `frontier` under `defaults.profile` in the user file. The profile is `starter`, shipped in `plugin/lib/claude_session/profiles.yaml`; the user file is the one `resolver._user_file` names, `$CLAUDE_CONFIG_DIR/agentik/profiles.yaml` where that file exists, else `~/.claude/agentik/profiles.yaml`. The meter has no profile key: `starter` leaves it as the shipped defaults have it. Evidence: `DEFAULT_PROFILE`, `FULL_PROFILE` and `fallback_profile` in `plugin/lib/claude_session/resolver.py`; `cmd_setup`, `SETUP_QUESTION`, `SETUP_MARK`, `_save_default_profile`, `starter_lines` and `cmd_run`'s starter branch in `plugin/lib/claude_session/cli.py`.

## Decision
- 10.1 `resolver.fallback_profile` MUST return `DEFAULT_PROFILE`, which is `starter`, when no layer names a profile and the environment carries no `CLAUDE_SESSION_CHAIN` mark of a launched chain.
- 10.2 The shipped `starter` profile in `profiles.yaml` MUST set `charter.required`, `charter.discipline`, `priority.enabled` and `pacing.enabled` to false.
- 10.3 `agentik session setup` MUST ask `SETUP_QUESTION` at most once, since either answer writes the `setup.json` mark in the state folder and a later call that finds it asks nothing.
- 10.4 `agentik session setup --yes` MUST write `profile: frontier` under the top-level `defaults:` block of the user's `profiles.yaml`.
- 10.5 `agentik session run` under `starter` with no prompt of its own MUST print `starter_lines` to stderr, which name `agentik session setup` and the user file's `defaults.profile` line.

## Consequences
A contributor keeps every field that asks more of a session off in `starter`, and a new such field is added to `starter` set off; the sitting discipline reaches a person only through `agentik session setup` or the user file.

## Coverage
- 10.1 to 10.2: With no user file the plugin runs the `starter` profile, its shipped default: the meter on, no charter asked, and no priority or pacing text.
- 10.2: A first session on a new machine is told nothing of the sitting discipline, which a person takes up by naming the `frontier` profile in the user file.
- 10.3 to 10.5: Setup asks once whether to restart from a written plan in place of compacting; a yes writes the frontier profile into the user file, and the launch command says what is missing in place of refusing.
