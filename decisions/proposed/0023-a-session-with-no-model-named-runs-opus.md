---
adr: 23
title: A session with no model named runs Opus on its 1M window
status: proposed
area: The profiles
date: 2026-11-30
source: the owner's answer to decision 23, the owner's word of 2026-11-30
---
# ADR 23: A session with no model named runs Opus on its 1M window

## Context
(2026-11-30; the owner's answer to decision 23, the owner's word of 2026-11-30)

A session that names no model should get the most room the account's default model offers, while a relay child stays small and a helper runs the model its tier names. Evidence: `defaults`, `builder`, `orchestrator` and `orchestrator-opus` in `profiles.yaml`; `_window_ceilings` in `resolver.py`; `run_defaults` in `cli.py`; `bandLine` and `windowLabel` in `plugin/hooks/session.ts`. The shipped model is the alias `opus[1m]`; which Opus version it names is the engine's choice.

## Decision
- 23.1 `profiles.yaml` MUST set `model` to `opus[1m]` under `defaults`.
- 23.2 `profiles.yaml` MUST set `run.model` to `opus[1m]` under `defaults`.
- 23.3 `run_defaults` MUST put `--model` with the resolved `run.model` ahead of claude's arguments where they name no `--model`.
- 23.4 `_window_ceilings` MUST take a profile's `ceilings_1m` on a 1M window and its `ceilings` on a 200k window.
- 23.5 `profiles.yaml` MUST set `ceilings_1m.context` to 400000 under `defaults`, `orchestrator` and `orchestrator-opus`.
- 23.6 `profiles.yaml` MUST set `ceilings.context` to 180000 under `defaults`.
- 23.7 `profiles.yaml` MUST set `ceilings_1m.context` to 180000 under `builder`, which keeps `defaults`' 180000 for `ceilings.context`.
- 23.8 `profiles.yaml` MUST name each model of `defaults.tiers` without the `[1m]` marker.
- 23.9 `bandLine` MUST show the meter's `ceilings.context` in brackets after the context percent, as `windowLabel` writes it (`400K` for 400000).

## Consequences
A contributor who changes a shipped model or ceiling changes `profiles.yaml` and the tests that read it together, and a profile that should not take 400000 on a 1M window states its own `ceilings_1m`.

## Coverage
- 23.1 to 23.3: A session whose launch names no model runs Opus on its 1M window: opus[1m] is the shipped default model, and the model a bare run adds.
- 23.4 to 23.6: A session on a 1M window is metered at a context ceiling of 400,000 tokens by default, as the orchestrators are, and one on a 200k window at 180,000.
- 23.7: The builder profile, which the relay starts a row's child on, keeps 180,000 on both.
- 23.8: A helper keeps its tier's model on that model's own window.
- 23.9: The band shows the ceiling beside the percent, as in ctx 14% (400K).
