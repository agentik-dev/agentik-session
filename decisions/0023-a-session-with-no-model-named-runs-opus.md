---
adr: 23
title: A session with no model named runs Opus on its 1M window
status: imported
area: The profiles
date: 2026-11-30
source: the owner's answer to decision 23, the owner's word of 2026-11-30
---
# ADR 23: A session with no model named runs Opus on its 1M window

## Context
(2026-11-30; the owner's answer to decision 23, the owner's word of 2026-11-30)

## Decision
- 23.0 A session whose launch names no model runs Opus on its 1M window: opus[1m] is the shipped default model, and the model a bare run adds. A session on a 1M window is metered at a context ceiling of 400,000 tokens by default, as the orchestrators are, and one on a 200k window at 180,000. The builder profile, which the relay starts a row's child on, keeps 180,000 on both. A helper keeps its tier's model on that model's own window. The band shows the ceiling beside the percent, as in ctx 14% (400K).

## Consequences
