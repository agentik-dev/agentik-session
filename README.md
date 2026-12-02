# agentik-session

<img src="assets/icon.svg" alt="" width="56" align="left">

`session` is a Claude Code plugin that gives each session a budget it can see: a meter over context and turns, a checkpoint at 80%, and a note of what is done and what is next.

Use it when a session runs long enough to lose its thread.

Install it in a terminal, then type the second line in a new Claude Code session:

```
claude plugin marketplace add agentik-dev/agentik-commons; claude plugin install session@agentik
/session:status
```

It needs Claude Code and the system's Python 3.9+, and it refuses Claude Code's Workflow tool. No clone, no package: it works alone.
Part of [agentik](https://github.com/agentik-dev): the other tools, and how to leave.

## Why it exists

The plugin gives each session one named profile, a budget with a stop and a written charter. Its family answers "how much may this session spend, and what happens when it runs out".

## Install

```bash
claude plugin marketplace add agentik-dev/agentik-commons
claude plugin install session@agentik
```

- The plugin carries its code (`plugin/lib/claude_session/`) and runs it under `/usr/bin/python3`. Hooks never use PATH, so a session keeps its version until it respawns.
- `/session:install-cli` gives the terminal a CLI. A fresh Mac's relay band needs this: the command freezes the plugin's `lib/` under `~/.local/share/agentik-session/<hash>/` and writes `~/.local/bin/agentik-session`, which runs with `-I` under `/usr/bin/python3`. From a clone, run `make install`; a dirty tree exits with code 2.
- Run `agentik session doctor` next. It checks the tool, the plugin and the hooks; notes any missing optional sibling; and lists the instruction files the repo's last session loaded. If it exits with code 2, it names the failing check and the fix.
- To upgrade, run `claude plugin update session@agentik`. New sessions pick up the update immediately; sessions already running pick it up at their next respawn. A new session also moves a launcher forward.
- At run time, the tool uses only Python's standard library.

## Commands and skills

Each command wraps one CLI verb.

| command | example | what it does |
|---|---|---|
| `/session:status` | `/session:status --json` | this session's meter: context, turns, zone |
| `/session:profile` | `/session:profile builder` | list the profiles, or show one resolved for this repo |
| `/session:set` | `/session:set posture ask` | change one setting for this session |
| `/session:checkpoint` | `/session:checkpoint -m "act 2 landed" --commit a.md` | mark a handoff-ready point; `--commit` takes the named paths alone |
| `/session:doctor` | `/session:doctor` | check the setup |
| `/session:report` | `/session:report --since 2026-09-01` | the ledger, one row per ended session |
| `/session:gate` | `/session:gate --json` | the gate queue: running, queued, the last five done |
| `/session:install-cli` | `/session:install-cli` | write the terminal's launcher |

Skills:

- `session`: profiles, session-only settings, the budget (the meter, the zones, CHECKPOINT and EXIT), the charter, and the priority and pacing rules.
- `read`, invoked as `/session:read <file> [SPEC]`: reads a markdown record by section rather than loading the whole file. Example: `/session:read design/overhaul-r1.md '§5'`.
- `unattended`, invoked as `/session:unattended [report]`: shows the newest run's status or report. It never starts a run.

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

Hooks (`plugin/hooks/hooks.json`) cover SessionStart; PreToolUse on every tool, which gates `Agent|Task`, denies `Workflow`, and refuses writes to any file named on the checkout's, a folder's, or the user's gate list (`*` in one path segment); PostToolUse; PostToolUseFailure; PostToolBatch; UserPromptSubmit; Stop; SessionEnd; and PreCompact, which blocks an automatic compaction (a sitting restarts instead, and `starter` allows it) but never blocks a typed `/compact`.

## Profiles

Profiles ship in `plugin/lib/claude_session/profiles.yaml`. The `defaults` entry carries every field, and a profile names only the fields it changes. Each profile holds `tiers`: design fable, build opus, words, mend sonnet, lookup haiku. `start` exports the build tier as `CLAUDE_CODE_SUBAGENT_MODEL`.

| profile | for |
|---|---|
| `starter` | the default when nothing names one: the meter on; no charter, priority, pacing or respawn |
| `frontier` | everything on the seat, full effort |
| `balanced` | Opus main thread, Sonnet subagents |
| `local` | seat main thread, local subagents via `agentik-agents local` |
| `local-only` | main thread and subagents on the local model; posture `off` |
| `scratch` | a test project; posture `off`, no charter required |
| `review` | read-only: Read, Glob, Grep; permission mode `plan` |
| `packets` | writes packets and designs, never builds |
| `builder` | what the relay spawns; posture `deny` |
| `orchestrator` | large, complex work: Fable 5.1 on its 1M window |
| `orchestrator-opus` | small and medium orchestrated projects: Opus 5.5 on its 1M window |

- `agentik session start <profile>` launches Claude Code with that profile, using flags only, never `settings.json`. `--max-turns N` sets `CLAUDE_SESSION_MAX_TURNS`, which caps the turn ceiling. `start` also sets `CLAUDE_SESSION_DEPTH` to the parent session's depth plus one; a nested `start` exits with code 2 unless you pass `--nested`.
- `agentik session set <knob> <value>` changes this session only. A launch-time knob, when set this way, prints its in-session equivalent. `set tier.<role> <model>` and `set cap <model>` (each takes `--until`) hold the session's tiers; `--save` writes a tier to a layer file; `posture` applies immediately. `set fill <reset|opus> [--until <zoned time>]` is the owner's call alone: it extends an orchestrator's 1M-token main thread, for this session only, never past the week's reset. `run` carries that setting forward to its chain. `set fill off` ends it from any seat.
- A session's profile is its role. The SessionStart hook picks the name from `CLAUDE_SESSION_PROFILE` (or from `CLAUDE_SESSION_CONFIG`, which `agentik session start` sets); failing that, from `session.profile` in `config.local.yaml`, then in `config.yaml`, then from the user's `defaults.profile`; failing all of those, `starter`. Naming `frontier` at any of those layers takes on the sitting discipline. A helper (`CLAUDE_SESSION_HELPER=1`) inherits that same variable but resolves as `builder`.
- Claude Code's measured window (`context.window`) decides the ceilings. A model change moves the window, the ceilings, and the context-percent reading at the next measurement. Before that first measurement, `profiles.yaml`'s `models:` table decides instead: fable and mythos get a 1M window; a bare `opus` gets 200k, or 1M when written as `opus[1m]`; sonnet and haiku get 200k. Opus's model name comes, in order, from the SessionStart payload's `model`, the profile's setting, `ANTHROPIC_MODEL`, and the settings file.
- The role decides the ceilings: `ceilings` applies on a 200k window, `ceilings_1m` on a 1M window. Every role gets 400 turns on both windows, with 180000 context tokens on the 200k window and 400000 on the 1M window, except `builder`, which keeps 180000 context tokens on both.
- Precedence order: a user or project layer that sets `ceilings` (applies to both windows) or `ceilings_1m` (the 1M window) wins, field by field; then the role's ceilings for the resolved window; then the shipped defaults. The turn cap (`CLAUDE_SESSION_MAX_TURNS`) applies last.

Start an orchestrator session (quote `opus[1m]`: zsh reads brackets as a glob):

```sh
CLAUDE_SESSION_PROFILE=orchestrator claude --model fable
CLAUDE_SESSION_PROFILE=orchestrator-opus claude --model 'opus[1m]'
```

A repo that should always orchestrate names that in `.claude/agentik/config.local.yaml`: `session: {profile: orchestrator-opus}`.

## Budget

- After each tool call, the PostToolUse hook reads the transcript's new lines, writes `meter.json` (the used share of the context and turn ceilings), re-picks the window, checking the engine first, and records `window_source` and `limits_source`.
- The zones, set by whichever share (context or turns) is larger, are: clear from 0%, notice at 80%, wind-down at 90%, reserve at 92%, exhausted at 100%.
- `CHECKPOINT: ...` fires at the profile's `checkpoint_at` (80%), then every tenth tool call after that: bring the charter current, commit, and run `agentik session checkpoint`. Under `agentik session run`, a burst's `ALL IN` past `burst.line` (25% of context) also triggers it.
- `EXIT: ...` fires at 100%: land the act in flight and exit.
- A RESPAWN close is the sitting's last act, done by Bash: `agentik-session checkpoint --respawn --charter <file>` reads only the charter's `## Next act` section. If that section's first line does not open on `RESPAWN`, the command exits with code 2 and writes nothing; otherwise it checkpoints, writes `sessions/<session_id>/respawn.json`, and the turn ends. `--state <s>` hands the successor a checked state file. PostToolUse confirms the mark only for the main thread's own Bash call.
- `respawn` (`cap: 40`, `floor: 600`, `settle: 60`) holds a chain's guard values, and layers like any other session key.
- `agentik session run` is the respawn chain: it passes the same `claude` arguments at each start, with a fresh `--session-id`. Once a RESPAWN is confirmed and the turn has stood for `settle` seconds with no helper call open, it ends the sitting, waits 10 s, writes a restart line, and starts the next one. It never compacts, resumes, or restarts after a crash. A restart is held back by the cap (restarts in any 24 h), the floor (a sitting's minimum age), or a STOP file (`respawn/STOP`, `respawn/<chain>/STOP`); `status` names which one. When no first prompt or `--model` is given, it adds `run.prompt` or `run.model` (`null` means the profile's).
- The spawn gate (a PreToolUse hook) behaves by posture: `off` stays silent; `signal` (the default) speaks but never blocks; `ask` asks first from wind-down onward; `deny` also refuses a spawn in the reserve zone.
- `agentik session status` prints the one-line meter. `agentik session report` reads the SessionEnd hook's ledger, `<state>/ledger.jsonl`, with one row per ended session (its last row, if resumed). `report --chains` prints a chain's restart and stop lines. `report --hooks` prints only this plugin's hooks: per-event count, p50, p95, and nonzero exits from `hooks.jsonl`, then `claude_md_bytes`.

## Priority and pacing

- Two session keys apply: `session.priority` (S1 harm, S2 blocks the goal, S3 the build order, S4 the rest) and `session.pacing` (the wakeup rides on the act's last tool call; a pending helper call is the wake; a wait is written as `WAITING <n>: <what>; <how to tell>; by <who>; est <zoned time|none>`, STALLED while `waiting`; fill off).
- SessionStart's line carries both in one block of at most 320 bytes. `agentik session rules` prints both in full, as resolved.
- Any layer can override them, field by field; `set` cannot. A level's text is quoted, since it holds ": ".

## Sharing the resolved configuration

The configuration is layered, lowest first: the shipped profiles; `~/.claude/agentik/profiles.yaml`; the repo's `.claude/agentik/config.yaml`, then `config.local.yaml` beside it (gitignored); the launch profile; the session's overlay; and the invocation.

At SessionStart the plugin writes the result to `${XDG_STATE_HOME:-~/.local/state}/agentik-session/sessions/<session_id>/resolved.json`, shaped `{"provider": {plugin, version, profile, resolved_at, inputs: [{path, sha256}]}, "<plugin>": {...}}`.

A dependent plugin takes `session_id` from hook stdin or from `$CLAUDE_CODE_SESSION_ID`. It accepts the file only when `provider.version` falls in its supported range, reads only its own section, and never writes to it; with no file present, it runs alone. `agentik session config show --resolved` prints this session's resolved file.

The sibling plugins, `decisions`, `respeak`, and `relay`, are optional: this plugin works with none of them installed and accepts any version of each. `agentik session doctor` notes when one is absent and what it would add.

## The charter

Each sitting gets one file, `history/sittings/<date>-<n>.md` (the profile's `charter.dir`).

- `agentik session charter open "<goal>"` writes the file.
- `agentik session charter check <file>` exits with code 2, naming the failing part, or code 1 on a red item.
- `agentik session charter close --exit "<text>"` appends the exit line from the meter.
- With `session.priority` turned on, `open` writes `- open by level: none yet` under Handover, which lists open items by level, highest first.
- `check` and `close` warn on a missing line, and on a `WAITING` line that is malformed or still stuck at `waiting`.

The charter has six parts, under 4,096 bytes total: a title; a table (goal, budget, pin, window, agents); `## Done-ness`; `## Handover`; `## While waiting`, which holds `- none` or ready/owed lines (a wait next to an S1-to-S3 item, or an owed line, is red); and `## Next act`.

## Reading records

- `scripts/record FILE --sections` lists a markdown record's sections. `scripts/record FILE --section SPEC` prints the ones you name: an index like `3`, a list like `3,5`, a range like `3-5`, or a heading prefix like `'§5'`.
- It exits with code 3 past `--max-bytes` (8192) unless you pass `--force`; the refusal names the subsections to ask for instead.

## The gate queue

Gates queue one job per repo, under a load ceiling (RUNBOOK §5), cut off at `gate.wall`.

- `gate run <repo> [--lock PATH]... -- <command>` prints `queued <id>`, then prints `est <m> min` on stderr (the median of that key's last 3 to 5 green runs; none under 3 runs). An existing lock path, or the lock of a running gate, holds the job back.
- Wake on a background `gate wait <id>` or on the hook's line; successors re-arm `## Gates`. It exits 0 on success, 2 when no such id exists, or 1 on timeout. `gate wait <id> --strict` instead returns the job's own exit code: 124 for the wall, 125 for a dead runner, 126 for a lock held past it. Results keep `head`.
- `gate land` marks red a nested worktree, a branch behind main, or a bad merge file.

## The unattended loop

`agentik session unattended run <repo> [--rows a,b] [--until HH:MM] [--max-rows N] [--land PATH]` runs `relay/queue.yaml`'s rows in order, each as a `claude -p` builder in its own worktree, never alongside a relay run.

- A `merge-on-green` row lands as a single gate job, through `--land` or `<repo>/scripts/land`. A verdict other than the log's `ok` or `red <step>` reads as red `gate-unrun`.
- It exits 0 at the queue's end, at `--until`, or at `--max-rows`; it exits 3 on a limit, an auth error, or the run's `stop` file. `status` and `report` read its ledger.

## Design of record

- `design/overhaul-r1.md`: the design of this version.
- `design/conventions.md`: the conventions shared by the sibling plugins.
- `design/packets/`: one packet per build row, each with its acceptance lines.
- Each sitting's decisions live in the `## Handover` section of its charter, under `history/sittings/`.

## Tests

- `make test` runs the whole suite, with a fake `claude` on PATH, spending no quota.
- For targeted runs: `.venv/bin/python -m pytest -q tests/<file>.py`. `tests/test_readme.py` checks this README.
- `make check` is the gate: it runs test, lint, doclint, hygiene, and validate (`claude plugin validate`), then checks README freshness against `design/readme/rendered.sha256` (`readme: stale` exits with code 2). It is bounded: one run per tree (`.check.lock`), a 1800 s wall, held off above a load of 4 times the core count.
- `make readme` renders this README from `design/readme/source.md` through respeak's technical mode and writes both sidecar lines. Edit the source, never the README.

## Conventions shared with the sibling plugins

`session`, `decisions`, `respeak` and `relay` each work alone, under shared conventions.

- `scripts/hygiene` (the public-hygiene scan) and `scripts/doclint` (the doc gate) are byte-identical across the four repos.
- The README sidecar is `design/readme/rendered.sha256`, holding two `shasum -a 256` lines.
- The packet shape: six sections, a `verify` row, the gate line, targeted acceptance lines.
- Siblings are named by plugin id only.

## Status

Status: version `v2.0.0-alpha.239`, rendered `2026-11-30`, `7799` tests in the suite.

## Credit

The two ideas this started from come from [claude-nextsession](https://github.com/pcx-wave/claude-nextsession) by pcx-wave (MIT): reading the reset time out of Claude Code's statusline `rate_limits` payload, and lifting `session_id` from a headless run's JSON to emit a working `claude --resume` line. The implementation here is new.

## License

MIT
