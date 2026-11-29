# agentik-session

<img src="assets/icon.svg" alt="" width="56" align="left">

`session` is a Claude Code plugin that gives each session a budget it can see. The budget is a meter over context and turns, a checkpoint at 80%, and a note of what is done and what is next.

Use it when a session runs long enough to lose its thread.

Install it in a terminal, then type the second line in a new Claude Code session:

```
claude plugin marketplace add agentik-dev/agentik-commons; claude plugin install session@agentik
/session:status
```

It needs Claude Code and the system's Python 3.9+, and it refuses Claude Code's Workflow tool. It has no clone and no package: it works alone.
It is part of [agentik](https://github.com/agentik-dev), which covers the other tools and how to leave.

## Why it exists

The plugin gives each session one named profile, a budget with a stop, and a written charter. Together these answer "how much may this session spend, and what happens when it runs out".

## Install

```bash
claude plugin marketplace add agentik-dev/agentik-commons
claude plugin install session@agentik
```

- The plugin ships its own code, at `plugin/lib/claude_session/`, and runs it under `/usr/bin/python3`. Hooks never use PATH, so a session keeps its version until it respawns.
- `/session:install-cli` gives the terminal a CLI. A fresh Mac's relay band needs this: it freezes the plugin's `lib/` under `~/.local/share/agentik-session/<hash>/` and writes `~/.local/bin/agentik-session`, which runs with `-I` under `/usr/bin/python3`. Run `make install` from a clone; a dirty tree exits 2.
- Then run `agentik session doctor`. It checks the tool, the plugin, and the hooks; notes any absent optional sibling; and lists the instruction files that the repo's last session loaded. Exit 2 names the failing check and its remedy.
- To upgrade, run `claude plugin update session@agentik`. New sessions pick up the update right away; live sessions pick it up at their respawn. A new session also moves a launcher forward.
- At run time, the tool uses only Python's standard library.

## Commands and skills

Each command wraps one CLI verb.

| command | example | what it does |
|---|---|---|
| `/session:status` | `/session:status --json` | shows this session's meter: context, turns, and zone |
| `/session:profile` | `/session:profile builder` | lists the profiles, or shows one profile resolved for this repo |
| `/session:set` | `/session:set posture ask` | changes one setting for this session |
| `/session:checkpoint` | `/session:checkpoint -m "act 2 landed" --commit a.md` | marks a point ready for handoff; `--commit` takes only the named paths |
| `/session:doctor` | `/session:doctor` | checks the setup |
| `/session:report` | `/session:report --since 2026-09-01` | shows the ledger, one row per ended session |
| `/session:gate` | `/session:gate --json` | shows the gate queue: what is running, what is queued, and the last five that finished |
| `/session:install-cli` | `/session:install-cli` | writes the terminal's launcher |

Skills:

- `session`: covers profiles, session-only settings, the budget (the meter, the zones, CHECKPOINT and EXIT), the charter, and the priority and pacing rules.
- `read`, invoked as `/session:read <file> [SPEC]`, reads a markdown record by sections rather than all at once. For example: `/session:read design/overhaul-r1.md '§5'`.
- `unattended`, invoked as `/session:unattended [report]`, shows the status or report of the newest run; it never starts a new one.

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
| `charter` | `agentik session charter open "render the README"` |
| `budget` | `agentik session budget` |
| `rules` | `agentik session rules` |
| `run` | `agentik session run --chain loop -- --model 'opus[1m]' "/loop 30m check in"` |
| `gate` | `agentik session gate run . -- make check` |
| `reconcile` | `agentik session reconcile` |
| `unattended` | `agentik session unattended run . --until 06:30` |
| `akt` | `akt --dry-run`; `akt` is `run --`, alone with `run.prompt` (needs `history/sittings/`) |

Hooks (`plugin/hooks/hooks.json`) include SessionStart; PreToolUse, which runs on every tool (it gates `Agent|Task`, denies `Workflow`, and refuses writes to files that the checkout's, a folder's, or the user's gate list names, with `*` allowed in one path segment); PostToolUse; PostToolUseFailure; PostToolBatch; UserPromptSubmit; Stop; SessionEnd; and PreCompact, which blocks an automatic compaction (a sitting restarts instead, and `starter` allows the compaction) but never blocks a typed `/compact`.

## Profiles

Profiles ship in `plugin/lib/claude_session/profiles.yaml`. The `defaults` entry carries every field, and a profile names only the fields it changes. Each profile holds `tiers`: design: fable, build: opus, words, mend: sonnet, lookup: haiku. `start` exports the build tier's model as `CLAUDE_CODE_SUBAGENT_MODEL`.

| profile | for |
|---|---|
| `starter` | the default profile when none is named: turns the meter on, with no charter, priority, pacing, or respawn |
| `frontier` | turns on everything the seat offers, at full effort |
| `balanced` | runs the main thread on Opus and subagents on Sonnet |
| `local` | runs the main thread on the seat and subagents locally via `agentik-agents local` |
| `local-only` | runs the main thread and subagents on the local model, with posture `off` |
| `scratch` | for a test project: posture `off`, and no charter required |
| `review` | read-only: allows Read, Glob, and Grep, with permission mode `plan` |
| `packets` | writes packets and designs, and never builds |
| `builder` | what the relay spawns, with posture `deny` |
| `orchestrator` | for large, complex work: runs Fable 5.1 on its 1M window |
| `orchestrator-opus` | for small and medium orchestrated projects: runs Opus 5.5 on its 1M window |

- `agentik session start <profile>` launches Claude Code with that profile, using flags only, never `settings.json`. `--max-turns N` sets `CLAUDE_SESSION_MAX_TURNS`, which caps the turn ceiling. `start` sets `CLAUDE_SESSION_DEPTH` to the parent session's depth plus one. A nested `start` exits 2 unless it passes `--nested`.
- `agentik session set <knob> <value>` changes this session only. Launch-time knobs print their in-session equivalent. `set tier.<role> <model>` and `set cap <model>` (each takes `--until`) hold the session's tiers. `--save` writes a tier to a layer file. `posture` applies at once. `set fill <reset|opus> [--until <zoned time>]` is the owner's word alone: it extends an orchestrator's 1M main thread for this session, and never past the week's reset. `run` hands the fill setting on to the next session. `set fill off` ends it from any seat.
- A session's profile sets its role. The SessionStart hook takes the profile name from `CLAUDE_SESSION_PROFILE` (or from `CLAUDE_SESSION_CONFIG`, which `agentik session start` sets). Failing that, it reads `session.profile` from `config.local.yaml`, then from `config.yaml`, then from the user's `defaults.profile`, and falls back to `starter`. Naming `frontier` there also takes up the sitting discipline. A helper (`CLAUDE_SESSION_HELPER=1`) inherits that variable but resolves to the `builder` profile.
- Claude Code's measured window (`context.window`) decides this: a model change moves the window, the ceilings, and the context percentage at its next measurement. Before that first measurement, `profiles.yaml`'s `models:` table decides instead: fable and mythos get a 1M window; a bare `opus` gets 200k, or 1M when named `opus[1m]`; sonnet and haiku get 200k. Opus's window comes from the SessionStart payload's `model` field, then the profile's model, then `ANTHROPIC_MODEL`, then the settings'.
- The role decides the ceilings: `ceilings` applies on a 200k window, `ceilings_1m` on a 1M window. Every role gets 180000 context tokens and 400 turns on both windows, except the two orchestrator roles, which get 400000 context tokens and 400 turns on the 1M window.
- Precedence order: a user or project layer that sets `ceilings` (for both windows) or `ceilings_1m` (for the 1M window) wins, field by field. Next comes the role's ceilings for the resolved window, then the shipped defaults. The turn cap (`CLAUDE_SESSION_MAX_TURNS`) applies last.

Start an orchestrator session like this (quote `opus[1m]`, since zsh reads brackets as a glob):

```sh
CLAUDE_SESSION_PROFILE=orchestrator claude --model fable
CLAUDE_SESSION_PROFILE=orchestrator-opus claude --model 'opus[1m]'
```

A repo that should always orchestrate names this in `.claude/agentik/config.local.yaml`: `session: {profile: orchestrator-opus}`.

## Budget

- After each tool call, the PostToolUse hook reads the transcript's new lines and writes `meter.json` (the used share of the context and turn ceilings). It re-picks the window, the engine's figure first, and records `window_source` and `limits_source`.
- Zones are set by the larger of the two shares: clear from 0%, notice at 80%, wind-down at 90%, reserve at 92%, exhausted at 100%.
- `CHECKPOINT: ...` appears at the profile's `checkpoint_at` (80%), then every tenth tool call after that: bring the charter current, commit, and run `agentik session checkpoint`. Under `agentik session run`, a burst's `ALL IN` past `burst.line` (25% of context) also triggers a checkpoint.
- `EXIT: ...` appears at 100%: land the act in flight, then exit.
- A RESPAWN close is the sitting's last act, run by Bash: `agentik-session checkpoint --respawn --charter <file>` reads only the charter's `## Next act` section, whose first line must open on `RESPAWN` (otherwise it exits 2 and writes nothing). It then checkpoints, writes `sessions/<session_id>/respawn.json`, and ends the turn. `--state <s>` hands the successor a checked state file. PostToolUse confirms the mark only for the main thread's own Bash calls.
- `respawn` (`cap: 40`, `floor: 600`, `settle: 60`) holds a chain's guards, and layers like any other session key.
- `agentik session run` is the respawn chain: it uses the same `claude` arguments at each start, with a fresh `--session-id`. Once a RESPAWN is confirmed, the turn has stood for `settle` seconds, and no helper call is open, it ends the sitting, waits 10 s, writes a restart line, and starts the next one. It never compacts, resumes, or restarts after a crash. A restart is held back by the cap (restarts in any 24 h), the floor (a sitting's minimum age), or a STOP file (`respawn/STOP` or `respawn/<chain>/STOP`); `status` names which one. With no first prompt or `--model` given, it adds `run.prompt` or `run.model` (`null` means the profile's own).
- The spawn gate (the PreToolUse hook) behaves by posture: `off` stays silent; `signal` (the default) speaks but never blocks; `ask` asks first from wind-down onward; `deny` also refuses a spawn in the reserve zone.
- `agentik session status` prints the one-line meter. `agentik session report` reads the SessionEnd hook's ledger, `<state>/ledger.jsonl`, with one row per ended session (or, if resumed, its last row). `report --chains` prints a chain's restart and stop lines. `report --hooks` prints only this plugin's hooks: the per-event count, p50, p95, and nonzero exits from `hooks.jsonl`, then `claude_md_bytes`.

## Priority and pacing

- Two session keys apply: `session.priority` (S1 is harm, S2 blocks the goal, S3 is the build order, S4 is everything else) and `session.pacing`. Pacing works like this: the wakeup rides the act's last tool call; a pending helper call is the wake; a wait is stated as `WAITING <n>: <what>; <how to tell>; by <who>; est <zoned time|none>`, and is STALLED at `waiting`; fill stays off.
- SessionStart's line carries both in one block of at most 320 bytes. `agentik session rules` prints both of them in full, as resolved.
- Any layer can override them, field by field; `set` cannot. A level's text is quoted, because it contains ": ".

## Sharing the resolved configuration

The configuration is layered, lowest first: the shipped profiles, `~/.claude/agentik/profiles.yaml`, the repo's `.claude/agentik/config.yaml`, then `config.local.yaml` beside it (gitignored), the launch profile, the session's overlay, and finally the invocation.

At SessionStart, the plugin writes the result to `${XDG_STATE_HOME:-~/.local/state}/agentik-session/sessions/<session_id>/resolved.json`, shaped as `{"provider": {plugin, version, profile, resolved_at, inputs: [{path, sha256}]}, "<plugin>": {...}}`.

A dependent plugin reads `session_id` from the hook's stdin or from `$CLAUDE_CODE_SESSION_ID`. It accepts the resolved file only when `provider.version` falls in its supported range, reads only its own section, and never writes to the file; with no file present, it runs alone. `agentik session config show --resolved` prints this session's file.

The sibling plugins (`decisions`, `respeak`, and `relay`) are optional: this plugin works with none of them installed, and accepts any version of each. `agentik session doctor` notes when one is absent and names what it would add.

## The charter

The charter is one file per sitting, `history/sittings/<date>-<n>.md` (set by the profile's `charter.dir`).

- `agentik session charter open "<goal>"` writes the charter.
- `agentik session charter check <file>` exits 2 and names the failing part, or exits 1 on a red status.
- `agentik session charter close --exit "<text>"` appends the exit line taken from the meter.
- With `session.priority` turned on, `open` writes `- open by level: none yet` under Handover, which lists open items by level, highest first.
- `check` and `close` warn on a missing line, or on a `WAITING` line that is misshapen or stuck at `waiting`.

The charter has six parts, under 4,096 bytes: a title; a table (goal, budget, pin, window, agents); `## Done-ness`; `## Handover`; `## While waiting`, which holds `- none` or ready/owed lines (a wait beside an S1-to-S3 item, or an owed line, is red); and `## Next act`.

## Reading records

- `scripts/record FILE --sections` lists a markdown record's sections. `scripts/record FILE --section SPEC` prints the named ones: an index like `3`, a list like `3,5`, a range like `3-5`, or a heading prefix like `'§5'`.
- It exits 3 past `--max-bytes` (8192) without `--force`; the refusal names the subsections to ask for instead.

## The gate queue

Gates queue one per repo, under a load ceiling (RUNBOOK §5), and are cut off at `gate.wall`.

- `gate run <repo> [--lock PATH]... -- <command>` prints `queued <id>`, then prints `est <m> min` on stderr (the median of the key's last 3 to 5 green runs; none under 3). An existing lock path, or a running gate's own lock, holds the job back.
- Wake on a background `gate wait <id>` call, or on the hook's line; successors re-arm `## Gates`. It exits 0 on success, 2 when there is no such id, or 1 on timeout. `gate wait <id> --strict` reports the job's own exit: 124 for the wall, 125 for a dead runner, 126 for a lock held past it. Results keep `head`.
- `gate land` marks red a nested worktree, a branch behind main, or a bad merge file.

## The unattended loop

`agentik session unattended run <repo> [--rows a,b] [--until HH:MM] [--max-rows N] [--land PATH]` runs the rows of `relay/queue.yaml` in order, each as a `claude -p` builder in its own worktree, and never alongside a relay run.

- A `merge-on-green` row lands as one gate job, through `--land` or `<repo>/scripts/land`. A verdict other than the log's `ok` or `red <step>` reads as red `gate-unrun`.
- It exits 0 at the queue's end, at `--until`, or at `--max-rows`. It exits 3 on a limit, an auth error, or the run's `stop` file. `status` and `report` read its ledger.

## Design of record

- `design/overhaul-r1.md` holds the design of this version.
- `design/conventions.md` holds the conventions shared with the sibling plugins.
- `design/packets/` holds one packet per build row, each with its own acceptance lines.
- Each sitting's decisions live in the `## Handover` section of its charter, under `history/sittings/`.

## Tests

- `make test` runs the whole suite, with a fake `claude` on PATH, and spends no quota.
- For targeted runs, use `.venv/bin/python -m pytest -q tests/<file>.py`; `tests/test_readme.py` checks this README.
- `make check` is the gate. It runs test, lint, doclint, hygiene, and validate (`claude plugin validate`), then checks README freshness against `design/readme/rendered.sha256` (`readme: stale` exits 2). It is bounded: one run per tree (`.check.lock`), an 1800 s wall, and it holds off above a load of 4 x cores.
- `make readme` renders this README from `design/readme/source.md` through respeak's technical mode, and writes both sidecar lines. Edit the source file, never the README itself.

## Conventions shared with the sibling plugins

`session`, `decisions`, `respeak`, and `relay` each work alone, under a set of shared conventions.

- `scripts/hygiene` (the public-hygiene scan) and `scripts/doclint` (the doc gate) stay byte-identical across the four repos.
- The README sidecar is `design/readme/rendered.sha256`, holding two `shasum -a 256` lines.
- The packet shape has six sections, including a `verify` row, the gate line, and targeted acceptance lines.
- Siblings are named only by plugin id.

## Status

Status: version `v2.0.0-alpha.218`, rendered `2026-11-17`, `7409` tests in the suite.

## Credit

The two ideas this started from come from [claude-nextsession](https://github.com/pcx-wave/claude-nextsession), by pcx-wave (MIT): reading the reset time out of Claude Code's statusline `rate_limits` payload, and lifting `session_id` from a headless run's JSON to emit a working `claude --resume` line. The implementation here is new.

## License

MIT
