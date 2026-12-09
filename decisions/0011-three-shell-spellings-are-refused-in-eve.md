---
adr: 11
title: Three shell spellings are refused in every session
status: imported
area: The refusals
date: 2026-11-17
source: amended once, 2026-11-22; amended 2026-12-03, the owner's answer to decision 26, the owner's word, given in hq sitting 2026-12-03-2 and recorded in agentik-hq's history/sittings/2026-12-03-2.md
---
# ADR 11: Three shell spellings are refused in every session

## Context
(2026-11-17; amended once, 2026-11-22; amended 2026-12-03, the owner's answer to decision 26, the owner's word, given in hq sitting 2026-12-03-2 and recorded in agentik-hq's history/sittings/2026-12-03-2.md)

## Decision
- 11.0 The plugin's PreToolUse hook refuses four shell spellings in every session, on every install, with no entry of any repo arming them: `rm -r` on a variable that may be empty, anywhere; `git init`, and a git identity being set, where the shell stands in a checkout and the line names no other place; and `agentik issue send` in a tool call, which a person types at a terminal, as the refusal says. A variable the same line set to a fixed value is not one that may be empty, and a `cd` into a folder the same line just made is trusted for `git init`; an unset or computed variable, and any other `cd`, is still refused. Each refusal names the safe spelling, so the hook refuses a spelling and never the act.

## Consequences
