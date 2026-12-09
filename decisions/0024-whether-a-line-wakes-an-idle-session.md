---
adr: 24
title: Whether a line wakes an idle session
status: imported
area: The lines
date: 2026-12-02
source: the owner's answer to decision 24, sitting 2026-12-02-3 of agentik-hq; hq question 98, 2026-12-01
---
# ADR 24: Whether a line wakes an idle session

## Context
(2026-12-02; the owner's answer to decision 24, sitting 2026-12-02-3 of agentik-hq; hq question 98, 2026-12-01)

## Decision
- 24.0 A request or a text line that has waited a minute at a checkout wakes one idle session there, with no one typing: each line wakes a session once, lines that came together are one wake, and a session is woken at most four times in an hour. A close-back, the tool's own report and a line the session sent wake nobody. `lines.wake`, `on` or `off` in a repo's file or the user's, turns it off; the shipped profiles hold `off` until the wake is seen to work installed.

## Consequences
