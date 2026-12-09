---
adr: 10
title: A machine with no user file runs the starter profile
status: imported
area: The profiles
date: 2026-11-17
source: amended 2026-12-03, the owner's answer to decision 25, the owner's word, given in hq sitting 2026-12-03-2 and recorded in agentik-hq's history/sittings/2026-12-03-2.md
---
# ADR 10: A machine with no user file runs the starter profile

## Context
(2026-11-17; amended 2026-12-03, the owner's answer to decision 25, the owner's word, given in hq sitting 2026-12-03-2 and recorded in agentik-hq's history/sittings/2026-12-03-2.md)

## Decision
- 10.0 With no user file the plugin runs the `starter` profile, its shipped default: the meter on, no charter asked, and no priority or pacing text. A first session on a new machine is told nothing of the sitting discipline, which a person takes up by naming the `frontier` profile in the user file. Setup asks once whether to restart from a written plan in place of compacting; a yes writes the frontier profile into the user file, and the launch command says what is missing in place of refusing.

## Consequences
