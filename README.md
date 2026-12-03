# agentik-session

<img src="assets/icon.svg" alt="" width="56" align="left">

`session` is a Claude Code plugin. It gives each session a budget it can see: a meter over context and turns, a checkpoint at 80%, and a note of what is done and what is next.

Use it when a session runs long enough to lose its thread.

Install it in a terminal, then type the second line in a new Claude Code session:

```
claude plugin marketplace add agentik-dev/agentik-commons; claude plugin install session@agentik
/session:status
```

It needs Claude Code and the system's Python 3.9+, and it refuses Claude Code's Workflow tool. It needs no clone and no package: it works alone.
Part of [agentik](https://github.com/agentik-dev): the other tools, and how to leave.

## Why it exists

The plugin gives each session one named profile, a budget with a stop, and a written charter. Its family answers "how much may this session spend, and what happens when it runs out".

## Install

```bash
claude plugin marketplace add agentik-dev/agentik-commons
claude plugin install session@agentik
```

- The plugin carries its own code (`plugin/lib/claude_session/`) and runs it under `/usr/bin/python3`. Hooks never use PATH, so a session keeps the same version until it respawns.
- `/session:install-cli` gives the terminal a CLI. A fresh Mac's relay band needs this: the command freezes the plugin's `lib/` under `~/.local/share/agentik-session/<hash>/` and writes `~/.local/bin/agentik-session`, run with `-I` under `/usr/bin/python3`. From a clone, run `make install`; a dirty tree exits with code 2.
- Then run `agentik session doctor`. It checks the tool, the plugin, and the hooks; notes any absent optional sibling; and lists the instruction files the repo's last session loaded. Exit code 2 names the failing check and its remedy.
- To upgrade, run `claude plugin update session@agentik`. New sessions pick up the update right away; sessions already running pick it up at their respawn. A new session also moves a launcher forward.
- At run time, the tool uses only the Python standard library.

## Commands and skills

Each command wraps one CLI verb.

| command | example | what it does |
|---|---|---|
| `/session:status` | `/session:status --json` | this session's meter: context, turns, and zone |
| `/session:profile` | `/session:profile builder` | list the profiles, or show the one resolved for this repo |
| `/session:set` | `/session:set posture ask` | change one setting for this session |
| `/session:checkpoint` | `/session:checkpoint -m "act 2 landed" --commit a.md` | mark a handoff-ready point; `--commit` takes only the named paths |
| `/session:doctor` | `/session:doctor` | check the setup |
| `/session:report` | `/session:report --since 2026-09-01` | the ledger, one row per ended session |
| `/session:gate` | `/session:gate --json` | the gate queue: running, queued, and the last five done |
| `/session:install-cli` | `/session:install-cli` | write the terminal's launcher |

Skills:

- `session`: profiles, session-only settings, the budget (the meter, the zones, CHECKPOINT and EXIT), the charter, and the priority and pacing rules.
- `read`, invoked as `/session:read <file> [SPEC]`: reads a markdown record section by section, never all at once. Example: `/session:read design/overhaul-r1.md '§5'`.
- `unattended`, invoked as `/session:unattended [report]`: shows the newest run's status or report; it never starts a run.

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
| `akt` | `akt --dry-run`; `akt` is `run --`, used alone with `run.prompt` (it needs `history/sittings/`) |

Hooks (`plugin/hooks/hooks.json`) cover SessionStart; PreToolUse on every tool (it gates `Agent|Task`, denies `Workflow`, and refuses writes to files that the checkout's, a folder's, or the user's gate list names, with `*` matching one path segment); PostToolUse, PostToolUseFailure, PostToolBatch, UserPromptSubmit, Stop, and SessionEnd; and PreCompact, which blocks an automatic compaction (a sitting restarts instead; `starter` allows it) but never a typed `/compact`.

## Profiles

Profiles ship in `plugin/lib/claude_session/profiles.yaml`. The `defaults` entry carries every field, and each profile names only what it changes. Each profile holds `tiers`: design fable, build opus, words, mend sonnet, and lookup haiku. `start` exports the build tier as `CLAUDE_CODE_SUBAGENT_MODEL`.

| profile | for |
|---|---|
| `starter` | the default when nothing names a profile: the meter is on, and there is no charter, priority, pacing, or respawn |
| `frontier` | everything available on the seat, at full effort |
| `balanced` | Opus runs the main thread; Sonnet runs the subagents |
| `local` | the seat runs the main thread; subagents run locally via `agentik-agents local` |
| `local-only` | main thread and subagents both run on the local model; posture `off` |
| `scratch` | for a test project; posture `off`, and no charter is required |
| `review` | read-only, limited to Read, Glob, and Grep; permission mode `plan` |
| `packets` | writes packets and designs; it never builds |
| `builder` | what the relay spawns; posture `deny` |
| `orchestrator` | large, complex work, running Fable 5.1 on its 1M window |
| `orchestrator-opus` | small and medium orchestrated projects, running Opus 5.5 on its 1M window |

- `agentik session start <profile>` launches Claude Code with that profile, using flags only, never `settings.json`. `--max-turns N` sets `CLAUDE_SESSION_MAX_TURNS`, which caps the turn ceiling. `start` sets `CLAUDE_SESSION_DEPTH` to the parent's depth plus one. A nested `start` exits with code 2 unless you pass `--nested`.
- `agentik session set <knob> <value>` changes only this session. Launch-time knobs print their in-session equivalent. `set tier.<role> <model>` and `set cap <model>` (each takes `--until`) hold the session's tiers. `--save` writes a tier to a layer file, and `posture` applies at once. `set fill <reset|opus> [--until <zoned time>]` is the owner's word alone: it fills an orchestrator's 1M main thread, for this session, never past the week's reset. `run` hands it on, and `set fill off` ends it from any seat.
- A session's profile is its role. The SessionStart hook takes the name from `CLAUDE_SESSION_PROFILE` (or from `CLAUDE_SESSION_CONFIG`, which `agentik session start` sets); failing that, from `session.profile` in `config.local.yaml`, then in `config.yaml`, then from the user's `defaults.profile`; failing all of those, from `starter`. Naming `frontier` there takes up the sitting discipline. A helper (`CLAUDE_SESSION_HELPER=1`) inherits that variable but resolves as `builder`.
- Claude Code's measured window (`context.window`) decides this: a model change moves the window, the ceilings, and the context percentage at its next measurement. Before that first measurement, `profiles.yaml`'s `models:` table decides instead: fable and mythos get 1M; a bare `opus` gets 200k, or 1M when written as `opus[1m]`; sonnet and haiku get 200k. Opus itself is resolved from the SessionStart payload's `model` field, then the profile's, then `ANTHROPIC_MODEL`, then the settings'.
- The role decides the ceilings: `ceilings` applies on a 200k window, `ceilings_1m` on a 1M window. Every role gets 400 turns on both windows, with 180000 context tokens on the 200k window and 400000 on the 1M window, except `builder`, which keeps 180000 on both.
- Precedence works like this: a user or project layer that sets `ceilings` (for both windows) or `ceilings_1m` (for the 1M window) wins, field by field. Next comes the role's ceilings for the resolved window, then the shipped defaults. The turn cap (`CLAUDE_SESSION_MAX_TURNS`) applies last.

To start an orchestrator session, quote `opus[1m]`, since zsh reads brackets as a glob:

```sh
CLAUDE_SESSION_PROFILE=orchestrator claude --model fable
CLAUDE_SESSION_PROFILE=orchestrator-opus claude --model 'opus[1m]'
```

A repo that always orchestrates names this in `.claude/agentik/config.local.yaml`: `session: {profile: orchestrator-opus}`.

## Budget

- After each tool call, the PostToolUse hook reads the transcript's new lines and writes `meter.json` (the used share of the context and turn ceilings). It re-picks the window, checking the engine first, and records `window_source` and `limits_source`.
- Zones follow whichever share is larger: clear from 0%, notice at 80%, wind-down at 90%, reserve at 92%, exhausted at 100%.
- `CHECKPOINT: ...` fires at the profile's `checkpoint_at` (80%), then every tenth tool after that: bring the charter current, commit, run `agentik session checkpoint`. Under `agentik session run`, a burst's `ALL IN` past `burst.line` (25% of context) triggers it too.
- `EXIT: ...` fires at 100%: land the act in flight, then exit.
- A RESPAWN close is the sitting's last act, carried out by Bash: `agentik-session checkpoint --respawn --charter <file>` reads only the charter's `## Next act` section. If its first line does not open on `RESPAWN`, the command exits 2 and writes nothing; otherwise it checkpoints, writes `sessions/<session_id>/respawn.json`, and ends the turn. `--state <s>` hands the successor a checked state file. PostToolUse confirms the mark only for the main thread's own Bash calls.
- `respawn` (`cap: 40`, `floor: 600`, `settle: 60`) holds a chain's guards, and it layers like any other session key.
- `agentik session run` is the respawn chain: it uses the same `claude` arguments at each start, with a fresh `--session-id`. Once a RESPAWN is confirmed and the turn has stood for `settle` seconds with no helper call open, it ends the sitting, waits 10 s, writes a restart line, and starts the next one. It never compacts, resumes, or restarts after a crash. A restart is held back by the cap (restarts in any 24 h), the floor (a sitting's minimum age), or a STOP file (`respawn/STOP`, `respawn/<chain>/STOP`); `status` names which one. With no first prompt or `--model` given, it adds `run.prompt` or `run.model` (`null` means the profile's). An unsent prompt (`draft.json`) holds the end; a successor restores it.
- The spawn gate (a PreToolUse hook) works by posture: `off` stays silent; `signal` (the default) speaks but never blocks; `ask` asks first from wind-down onward; `deny` also refuses a spawn in the reserve.
- `agentik session status` prints the one-line meter. `agentik session report` reads the SessionEnd hook's ledger, `<state>/ledger.jsonl`, with one row per ended session (if resumed, its last row). `report --chains` prints a chain's restart and stop lines. `report --hooks` prints only this plugin's hooks: per-event count, p50, p95, and nonzero exits from `hooks.jsonl`, then `claude_md_bytes`.

## Priority and pacing

- There are two session keys: `session.priority` (S1 harm, S2 blocks the goal, S3 the build order, S4 everything else) and `session.pacing`. Pacing says the wakeup rides the act's last tool call; a pending helper is the wake; a wait is stated as `WAITING <n>: <what>; <how to tell>; by <who>; est <zoned time|none>`, and it is STALLED at `waiting`; fill is off.
- SessionStart's line carries both keys in one block of at most 320 bytes. `agentik session rules` prints both in full, as resolved.
- Any layer overrides both keys, field by field; `set` does not. A level's text is quoted, since it holds ": ". No hook enforces either one.

## Sharing the resolved configuration

The configuration is layered, lowest first: the shipped profiles; `~/.claude/agentik/profiles.yaml`; the repo's `.claude/agentik/config.yaml`, then `config.local.yaml` beside it (gitignored); the launch profile; the session's overlay; and finally the invocation.

At SessionStart, the plugin writes the result to `${XDG_STATE_HOME:-~/.local/state}/agentik-session/sessions/<session_id>/resolved.json`, shaped as `{"provider": {plugin, version, profile, resolved_at, inputs: [{path, sha256}]}, "<plugin>": {...}}`.

A dependent plugin takes `session_id` from hook stdin or from `$CLAUDE_CODE_SESSION_ID`. It accepts the file only when `provider.version` falls in its supported range, reads only its own section, and never writes to the file; with no file present, it runs alone. `agentik session config show --resolved` prints this session's file.

The sibling plugins, `decisions`, `respeak` and `relay`, are optional: this plugin works with none of them and accepts any version of each. `agentik session doctor` notes an absent one and names what it would add.


## The charter

There is one file per sitting, `history/sittings/<date>-<n>.md` (the profile's `charter.dir`).

- `agentik session charter open "<goal>"` writes the charter.
- `agentik session charter check <file>` exits with code 2, naming the failing part, or with code 1 on a red result.
- `agentik session charter close --exit "<text>"` appends the exit line taken from the meter.
- With `session.priority` turned on, `open` writes `- open by level: none yet` under Handover, listing open items by level, highest first.
- `check` and `close` warn on a missing line, or on a `WAITING` entry that is misshapen or still at `waiting`.

The charter has six parts, all under 4,096 bytes: a title; a table (goal, budget, pin, window, agents); `## Done-ness`; `## Handover`; `## While waiting`, holding `- none` or ready/owed lines (a wait beside an S1 to S3 item, or an owed line, is red); and `## Next act`.

## Reading records

- `scripts/record FILE --sections` lists a markdown record's sections. `scripts/record FILE --section SPEC` prints the named ones: an index like `3`, a list like `3,5`, a range like `3-5`, or a heading prefix like `'§5'`.
- It exits with code 3 past `--max-bytes` (8192) unless you pass `--force`; the refusal names the subsections to ask for instead.

## The gate queue

Gates queue one per repo, under a load ceiling (RUNBOOK §5), cut at `gate.wall`.

- `gate run <repo> [--lock PATH]... -- <command>` prints `queued <id>`, then prints `est <m> min` on stderr (the median of the key's last 3 to 5 green runs; never fewer than 3). An existing lock path, or a running gate's own lock, holds it back.
- Wake on a background `gate wait <id>`, or on the hook's line; successors re-arm `## Gates`. It exits 0 on success, 2 when there is no such id, or 1 on timeout. `gate wait <id> --strict` reports the job's own exit: 124 for the wall, 125 for a dead runner, 126 for a lock held past it. Results keep only the `head`.
- `gate land` marks red a nested worktree, a branch behind main, or a bad merge file.

## The unattended loop

`agentik session unattended run <repo> [--rows a,b] [--until HH:MM] [--max-rows N] [--land PATH]` runs `relay/queue.yaml`'s rows in order, each as a `claude -p` builder in its own worktree, never alongside a relay run.

- A `merge-on-green` row lands as one gate job through `--land` or `<repo>/scripts/land`. A verdict other than the log's `ok` or `red <step>` reads as red `gate-unrun`.
- Exit 0 at the queue's end, at `--until`, or at `--max-rows`. Exit 3 on a limit, an auth error, or the run's `stop` file. `status` and `report` read its ledger.

## Design of record

- `design/overhaul-r1.md` holds the design of this version.
- `design/conventions.md` holds the conventions shared by the sibling plugins.
- `design/packets/` holds one packet per build row, each with its own acceptance lines.
- Each sitting's decisions live in the `## Handover` section of its charter, under `history/sittings/`.

## Tests

- `make test` runs the whole suite, with a fake `claude` on PATH, spending no quota.
- For targeted runs: `.venv/bin/python -m pytest -q tests/<file>.py`. `tests/test_readme.py` checks this README.
- `make check` is the gate: it runs test, lint, doclint, hygiene, and validate (`claude plugin validate`), then checks README freshness against `design/readme/rendered.sha256` (`readme: stale` exits 2). It is bounded: one run per tree (`.check.lock`), a 1800 s wall, and it holds off above a load of 4 x cores.
- `make readme` renders this README from `design/readme/source.md` through respeak's technical mode, and writes both sidecar lines. Edit the source, never the README directly.

## Conventions shared with the sibling plugins

`session`, `decisions`, `respeak`, and `relay` each work alone, under shared conventions.

- `scripts/hygiene` (the public-hygiene scan) and `scripts/doclint` (the doc gate) are byte-identical across all four repos.
- The README sidecar, `design/readme/rendered.sha256`, holds two `shasum -a 256` lines.
- The packet shape has six sections: a `verify` row, the gate line, and targeted acceptance lines.
- Siblings are named by plugin id only.

## Status

Status: version `v2.0.0-alpha.257`, rendered `2026-12-01`, `8814` tests in the suite.

## Credit

This started from two ideas — reading the reset time out of Claude Code's statusline `rate_limits` payload, and lifting `session_id` from a headless run's JSON to emit a working `claude --resume` line — both from [claude-nextsession](https://github.com/pcx-wave/claude-nextsession) by pcx-wave (MIT). The implementation here is new.

## License

MIT
