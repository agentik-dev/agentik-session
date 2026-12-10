# agentik-session

<img src="assets/icon.svg" alt="" width="56" align="left">

`session` is a Claude Code plugin that gives each session a budget it can see: a meter over context and turns, a checkpoint at 80%, and a note of what is done and what is next.

Use it when a session runs long enough to lose its thread.

Install it in a terminal, then type the second line in a new Claude Code session:

```
claude plugin marketplace add agentik-dev/agentik-commons; claude plugin install session@agentik
/session:status
```

It needs Claude Code and the system's Python 3.9+, and it refuses Claude Code's Workflow tool. It needs no clone and no package: it runs on its own.
It is part of [agentik](https://github.com/agentik-dev), which lists the other tools and how to leave.

## Why it exists

Each session gets a named profile, a budget with a stop point, and a written charter stating what it may spend and what happens when it runs out.

## Install

- The plugin bundles its own code at `plugin/lib/claude_session/` and runs it under `/usr/bin/python3`. Hooks never use PATH, so a session keeps its version until it respawns.
- `/session:install-cli` installs the CLI that a fresh Mac's relay band needs: it freezes the plugin's `lib/` under `~/.local/share/agentik-session/<hash>/` and writes `~/.local/bin/agentik-session`, which runs with `-I` under `/usr/bin/python3`. From a clone, run `make install`; a dirty tree exits 2.
- Then `agentik session doctor` checks the tool, plugin, and hooks; notes any absent optional sibling; and lists the instruction files the repo's last session loaded. Exit 2 names the failing check and its remedy.
- To upgrade, run `claude plugin update session@agentik`. New sessions pick up the update immediately; sessions already running pick it up at their next respawn. A new session also moves a launcher forward.
- At run time, the tool uses only Python's standard library.

## Commands and skills

Each command wraps one CLI verb.

| command | example | what it does |
|---|---|---|
| `/session:status` | `/session:status --json` | this session's meter: context, turns, zone |
| `/session:profile` | `/session:profile builder` | list the profiles, or one resolved for this repo |
| `/session:set` | `/session:set posture ask` | change one setting for this session |
| `/session:checkpoint` | `/session:checkpoint -m "act 2 landed" --commit a.md` | a handoff-ready point; `--commit` takes only the named paths |
| `/session:doctor` | `/session:doctor` | check the setup |
| `/session:report` | `/session:report --since 2026-09-01` | the ledger, one row per ended session |
| `/session:gate` | `/session:gate --json` | the gate queue: running, queued, the last five done |
| `/session:install-cli` | `/session:install-cli` | write the terminal's launcher |

Skills:

- `session`: profiles, session-only settings, the budget (the meter, the zones, CHECKPOINT and EXIT), the charter, the priority and pacing rules.
- `read` (`/session:read <file> [SPEC]`) reads a markdown record by sections, never whole: `/session:read design/overhaul-r1.md '§5'`.
- `unattended` (`/session:unattended [report]`): the newest run's status or report; it never starts one.

CLI verbs (`agentik session --help`):

| verb | example |
|---|---|
| `start` | `agentik session start builder --max-turns 60` |
| `config` | `agentik session config show --resolved` |
| `doctor` | `agentik session doctor --json` |
| `profile` | `agentik session profile balanced` |
| `set` | `agentik session set tier.build haiku --save` |
| `checkpoint` | `agentik session checkpoint -m "tests green"` |
| `status` | `agentik session status` |
| `report` | `agentik session report --since 2026-09-01` |
| `charter` | `agentik session charter open "fix the tests"` |
| `budget` | `agentik session budget` |
| `rules` | `agentik session rules` |
| `run` | `agentik session run --chain loop -- --model 'opus[1m]' "/loop 30m check in"` |
| `gate` | `agentik session gate run . -- make check` |
| `reconcile` | `agentik session reconcile` |
| `unattended` | `agentik session unattended run . --until 06:30` |
| `akt` | `akt --dry-run`; `akt` is `run --`, alone with `run.prompt` (needs an agentik setup) |

Hooks (`plugin/hooks/hooks.json`): SessionStart; PreToolUse on every tool, which gates `Agent|Task`, denies `Workflow`, and refuses writes to files named in the checkout's, a folder's, or the user's gate list, with `*` matching one path segment (`agentik session guard` reports which guards hold, what arms each, and what each refused this session); PostToolUse; PostToolUseFailure; PostToolBatch; UserPromptSubmit; Stop; SessionEnd; and PreCompact, which blocks an automatic compaction (a sitting restarts instead; `starter` allows it) but never blocks a typed `/compact`.

## Profiles

Profiles ship in `plugin/lib/claude_session/profiles.yaml`. `defaults` holds every field; a profile overrides only what it changes. Each profile holds `tiers`: design fable, build opus, words, mend sonnet, lookup haiku. `start` exports the build tier as `CLAUDE_CODE_SUBAGENT_MODEL`.

| profile | for |
|---|---|
| `starter` | the default: the meter on; no charter, priority, pacing or respawn |
| `frontier` | everything on the seat, full effort |
| `balanced` | Opus main thread, Sonnet subagents |
| `local` | seat main thread, local subagents via `agentik-agents local` |
| `local-only` | main thread and subagents on the local model; posture `off` |
| `scratch` | a test project; posture `off`, no charter |
| `review` | read-only: Read, Glob, Grep; permission mode `plan` |
| `packets` | writes packets and designs, never builds |
| `builder` | what the relay spawns; posture `deny` |
| `orchestrator` | large, complex work: Fable 5.1 on its 1M window |
| `orchestrator-opus` | small and medium orchestrated work: Opus 5.5 on its 1M window |

- `agentik session start <profile>` launches Claude Code with that profile using flags, never `settings.json`. `--max-turns N` sets `CLAUDE_SESSION_MAX_TURNS`, a cap on the turn ceiling. At a terminal on the seat lane, outside any session, `start` runs under the launcher the same way `run` does, so a RESPAWN close restarts the sitting with `run.prompt`, never the first prompt. With `--no-launcher`, or wherever no launcher can hold it, it sets `CLAUDE_SESSION_DEPTH` to the parent's depth plus one. A nested `start` exits 2 unless you pass `--nested`.
- `agentik session set <knob> <value>` changes only this session; a launch-time knob prints its in-session form, if any. `set tier.<role> <model>` and `set cap <model>` (each takes `--until`) hold the tiers. `--save` writes a tier to a layer file, and `posture` applies at once. `set fill <reset|opus> [--until <zoned time>]` is the owner's word alone: it gives an orchestrator a 1M main thread for this session, never past the week's reset. `run` hands it on, and `set fill off` ends it from any seat.
- A session's profile is its role. SessionStart reads it from `CLAUDE_SESSION_PROFILE` (or `CLAUDE_SESSION_CONFIG`, set by `start`); failing that, from `session.profile` in `config.local.yaml`, then `config.yaml`, then the user's `defaults.profile`; failing all of those, `starter`. Naming `frontier` takes on the sitting discipline. A helper (`CLAUDE_SESSION_HELPER=1`) inherits the profile but resolves as `builder`.
- The measured window (`context.window`) decides the ceilings. A model change moves the window, the ceilings, and the context-percent reading at its next measurement. Before the first measurement, the `models:` table in `profiles.yaml` decides instead: fable and mythos get 1M; a bare `opus` gets 200k, or 1M when written as `opus[1m]`; sonnet and haiku get 200k.
- The role decides the ceilings: `ceilings` for the 200k window, `ceilings_1m` for the 1M window. Every role gets 400 turns and 180000 context tokens on the 200k window, 400000 on the 1M window; `builder` keeps 180000 on both.
- Precedence, field by field: a user or project layer's `ceilings` (both windows) or `ceilings_1m` (the 1M window) wins first; then the role's own ceilings; then the shipped defaults; the turn cap (`CLAUDE_SESSION_MAX_TURNS`) applies last.

An orchestrator session (quote `opus[1m]`, since zsh treats brackets as a glob):

```sh
CLAUDE_SESSION_PROFILE=orchestrator claude --model fable
CLAUDE_SESSION_PROFILE=orchestrator-opus claude --model 'opus[1m]'
```

A repo that always orchestrates sets this in `.claude/agentik/config.local.yaml`: `session: {profile: orchestrator-opus}`.

House rules: by default, the plugin denies `Workflow` and denies a helper running above its session's model family. Setting `house_rules: off` under the user file's `defaults:` turns both off, except under a profile stating `house_rules: keep`, as all six profiles in the suite do. `agentik session rules` reports which rule holds.

## Budget

- After each tool call, PostToolUse reads the transcript's new lines, writes `meter.json` (each ceiling's used share), re-picks the window (the engine's choice first), and records `window_source` and `limits_source`.
- Zones run by the larger of the two shares: clear from 0%, notice at 80%, wind-down at 90%, reserve at 92%, exhausted at 100%.
- `CHECKPOINT: ...` fires at the profile's `checkpoint_at` (80%), then every tenth tool call: bring the charter current, commit, and run `agentik session checkpoint`. Under `agentik session run`, a burst's `ALL IN` past `burst.line` (50% of context) triggers it too.
- `EXIT: ...` fires at 100%: land the act in flight, then exit.
- A RESPAWN close is the sitting's last act, run by Bash: `agentik-session checkpoint --respawn --charter <file>` reads only the charter's `## Next act` section, which must open on `RESPAWN` (otherwise it exits 2 and writes nothing); it checkpoints, writes `sessions/<session_id>/respawn.json`, then ends the turn. `--state <s>` hands the successor a checked state file. PostToolUse confirms the mark only for the main thread's own Bash calls.
- `respawn` (`cap: 40`, `floor: 600`, `settle: 60`) follows a chain's guards and layers like any other session key.
- `agentik session run` is the respawn chain: each start reuses the same `claude` arguments with a fresh `--session-id`. After a confirmed RESPAWN, once `settle` idle seconds pass with no helper open, it ends the sitting, waits 10 s, and starts the next; it never compacts, resumes, or crash-restarts. A restart can be held by the cap (restarts per 24 h), the floor (a sitting's minimum age), or a STOP file (`respawn/[<chain>/]STOP`); `status` names which one. Every stop except a hangup prints a restart line. When no first prompt or `--model` is given, it adds `run.prompt` (none without an agentik setup: a `history/sittings/` folder in a git repo, or records) or `run.model` (`null` meaning the profile's own model). `--profile NAME` names the chain's profile. Under `starter`, a bare `run` points instead to `agentik session setup` and exits 2. An unsent prompt (`draft.json`) holds up the end of the chain; a successor restores it.
- The spawn gate (a PreToolUse hook) behaves by posture: `off` stays silent; `signal` (the default) speaks but never blocks; `ask` asks first starting at wind-down; `deny` also refuses a spawn once in the reserve zone.
- `agentik session status` prints the one-line meter. `report` reads the SessionEnd ledger at `<state>/ledger.jsonl`, one row per ended session (if resumed, its last row). `--chains` prints a chain's restart and stop lines; `--hooks` prints only this plugin's hooks, per event: count, p50, p95, and nonzero exits (`hooks.jsonl`), then `claude_md_bytes`.

## Priority and pacing

- Two session keys apply: `session.priority` (S1 harm, S2 blocks the goal, S3 the build order, S4 everything else) and `session.pacing`. Pacing times the wakeup to the act's last tool call; a pending helper also counts as a wake. A wait is stated as `WAITING <n>: <what>; <how to tell>; by <who>; est <zoned time|none>`, and stalls at `waiting`; fill stays off.
- SessionStart's line carries both in a single block of at most 320 bytes. `agentik session rules` prints both in full, as resolved.
- Any layer can override them, field by field; `set` cannot. A level's text is quoted, since it contains ": ". No hook enforces either key.

## Sharing the resolved configuration

Layers apply lowest first: the shipped profiles; `~/.claude/agentik/profiles.yaml`; the repo's `.claude/agentik/config.yaml`, then `config.local.yaml` beside it (gitignored); the launch profile; the session's overlay; the invocation.

SessionStart writes the result to `${XDG_STATE_HOME:-~/.local/state}/agentik-session/sessions/<session_id>/resolved.json`, shaped as `{"provider": {plugin, version, profile, resolved_at, inputs: [{path, sha256}]}, "<plugin>": {...}}`.

A dependent plugin takes `session_id` from the hook's stdin or `$CLAUDE_CODE_SESSION_ID`, accepts the file only when `provider.version` is in range, reads only its own section, never writes it, and runs on its own when no file exists. `agentik session config show --resolved` prints this session's file.

The sibling plugins `decisions`, `respeak`, and `relay` are optional. This plugin needs none of them and works with any version of each. `agentik session doctor` notes when one is absent and what it would add.

## The charter

One file per sitting: `history/sittings/<date>-<n>.md` (the profile's `charter.dir`).

- `agentik session charter open "<goal>"` writes it.
- `agentik session charter check <file>` exits 2 and names the failing part, or exits 1 when the charter is red.
- `agentik session charter close --exit "<text>"` appends the meter's exit line.
- With `session.priority` on, `open` writes `- open by level: none yet` under Handover, meaning open items listed by level, highest first.
- `check` and `close` warn on a missing line, or on a `WAITING` line that is misshapen or still at `waiting`.

Six parts, all under 4,096 bytes: a title; a table (goal, budget, pin, window, agents); `## Done-ness`; `## Handover`; `## While waiting`, which holds `- none` or ready/owed lines (a wait next to an S1-to-S3 item, or an owed line, is red); and `## Next act`.

## Reading records

- `scripts/record FILE --sections` lists a record's sections. `--section SPEC` prints the named ones: an index like `3`, a list like `3,5`, a range like `3-5`, or a heading prefix like `'§5'`.
- It exits 3 past `--max-bytes` (8192) without `--force`, naming the subsections to ask for instead.

## The gate queue

Gates queue one per repo under a load ceiling (RUNBOOK §5), cut off at `gate.wall`.

- `gate run <repo> [--lock PATH]... -- <command>` prints `queued <id>`, then prints `est <m> min` on stderr (the median of the key's last 3 to 5 green runs; none under 3). An existing lock path, or a running gate's own lock, holds up a new run.
- Wake on a background `gate wait <id>` or on the hook's line; successors re-arm `## Gates`. It exits 0 on success, 2 when there is no such id, or 1 on timeout. `gate wait <id> --strict` exits with the job's own code: 124 for the wall, 125 for a dead runner, 126 for a lock past it. Results keep `head`.
- `gate land` marks red a nested worktree, a branch behind main, or a bad merge file.

## The unattended loop

`agentik session unattended run <repo> [--rows a,b] [--until HH:MM] [--max-rows N] [--land PATH]` runs the rows in `relay/queue.yaml` in order, each as a `claude -p` builder in its own worktree, never alongside a relay run.

- After each turn, the packet's acceptance lines run in a fresh tree. A failing line resumes the session in a continuation that names it, up to two times, then the row goes red as `acceptance`. The builder's `--effort` comes from the row's `effort`, else from the `builder` profile's, else `high`.
- A `merge-on-green` row lands as one gate job through `--land` or `<repo>/scripts/land`. A verdict other than the log's `ok` or `red <step>` reads as red `gate-unrun`.
- It exits 0 at the queue's end, at `--until`, or at `--max-rows`; it exits 3 on a limit, an auth error, or the run's `stop` file. `status` and `report` read its ledger.

## Design of record

- `design/overhaul-r1.md`: this version's design.
- `design/conventions.md`: the sibling plugins' shared conventions.
- `design/packets/`: a packet per build row.
- A sitting's decisions: its charter's `## Handover`.

## Tests

- `make test` runs the whole suite, against a fake `claude` on PATH, spending no quota.
- For one file: `.venv/bin/python -m pytest -q tests/<file>.py`. `tests/test_readme.py` checks this README.
- `make check` is the gate: test, lint, doclint, hygiene, validate (`claude plugin validate`), then README freshness, checked against `design/readme/rendered.sha256` (`readme: stale` exits 2).
- `make readme` renders this README from `design/readme/source.md` (respeak, technical mode) and writes both sidecar lines. Edit the source, never the README.

## Conventions shared with the sibling plugins

`session`, `decisions`, `respeak`, and `relay` each work on their own, under shared conventions.

- `scripts/hygiene` (public hygiene) and `scripts/doclint` (docs) are byte-identical across the four repos.
- The README sidecar, `design/readme/rendered.sha256`, holds two `shasum -a 256` lines.
- Siblings are named by plugin id only.

## Status

Status: version `v2.0.0-alpha.293`, rendered `2026-12-09`, `9470` tests in the suite.

## Credit

Two ideas come from [claude-nextsession](https://github.com/pcx-wave/claude-nextsession) by pcx-wave (MIT): the reset time read from Claude Code's statusline `rate_limits` payload, and a working `claude --resume` line built from a headless run's JSON `session_id`. The implementation here is new.

## License

MIT
