# agentik-session

<img src="assets/icon.svg" alt="" width="56" align="left">

`session` is a Claude Code plugin that gives each session a budget it can see: a meter over context and turns, a checkpoint at 80%, and a note of what is done and what is next.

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

- The plugin carries its own code (`plugin/lib/claude_session/`) and runs it under `/usr/bin/python3`. Hooks never use PATH, so a session keeps its version until it respawns.
- `/session:install-cli` gives the terminal a CLI; a fresh Mac's relay band needs it. It freezes the plugin's `lib/` under `~/.local/share/agentik-session/<hash>/` and writes `~/.local/bin/agentik-session`, which runs with `-I` under `/usr/bin/python3`. From a clone, run `make install`; a dirty tree exits 2.
- Running `agentik session doctor` checks the tool, the plugin, and the hooks. It notes an absent optional sibling and lists the instruction files the repo's last session loaded. Exit 2 names the failing check and its remedy.
- To upgrade, run `claude plugin update session@agentik`. New sessions pick it up right away; a live session picks it up at its respawn. A new session moves a launcher forward.
- At run time the tool is stdlib Python only.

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
- `read`, invoked as `/session:read <file> [SPEC]`: reads a markdown record section by section, never the whole file. Example: `/session:read design/overhaul-r1.md '§5'`.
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
| `akt` | `akt --dry-run`; `akt` is `run --`, alone with `run.prompt` (needs `history/sittings/`) |

Hooks (`plugin/hooks/hooks.json`) cover SessionStart, PreToolUse, PostToolUse, PostToolUseFailure, PostToolBatch, UserPromptSubmit, Stop, SessionEnd, and PreCompact. PreToolUse runs on every tool: it gates `Agent|Task`, denies `Workflow`, and refuses writes to files that the checkout's, a folder's, or the user's gate list names, with `*` in one segment. PreCompact blocks an automatic compaction (a sitting restarts instead; `starter` allows it), but it never blocks a typed `/compact`.

## Profiles

Profiles ship in `plugin/lib/claude_session/profiles.yaml`. The `defaults` entry carries every field, and a profile names only what it changes. Each profile holds `tiers`: design fable, build opus, words, mend sonnet, lookup haiku. `start` exports build as `CLAUDE_CODE_SUBAGENT_MODEL`.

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

- `agentik session start <profile>` launches Claude Code with that profile, using flags only, never `settings.json`. `--max-turns N` sets `CLAUDE_SESSION_MAX_TURNS`, which caps the turn ceiling. `start` sets `CLAUDE_SESSION_DEPTH` to the parent's depth plus one. A nested `start` exits 2 without `--nested`.
- `agentik session set <knob> <value>` changes this session only. `set tier.<role> <model>` and `set cap <model>` (each with `--until`) hold the session's tiers. `--save` writes a tier to a layer file, and `posture` applies at once. `set fill <reset|opus> [--until <zoned time>]` is the owner's word alone: it sets an orchestrator's 1M main thread, for this session, never past the week's reset. `run` hands it on, and `set fill off` ends it from any seat.
- A session's profile is its role. The SessionStart hook takes the name from `CLAUDE_SESSION_PROFILE`, then from `session.profile` in `config.local.yaml`, then in `config.yaml`, then from the user's `defaults.profile`, and otherwise from `starter`. Naming `frontier` there takes up the sitting discipline. A helper (`CLAUDE_SESSION_HELPER=1`) inherits that variable but resolves as `builder`.
- Claude Code's measured window (`context.window`) decides this: a model change moves the window, the ceilings, and the ctx % at its next measure. Before the first measure, `profiles.yaml`'s `models:` table applies: fable and mythos get 1M; a bare `opus` gets 200k, or 1M as `opus[1m]`; sonnet and haiku get 200k.
- The role decides the ceilings: `ceilings` applies on a 200k window, `ceilings_1m` on 1M. Every role gets 400 turns on both windows: 180000 context tokens on 200k, and 400000 on 1M. The exception is `builder`, which keeps 180000 on both.
- Precedence runs in this order: a user or project layer's `ceilings` (both windows) or `ceilings_1m` (1M) wins, field by field; then the role's own setting for the window; then the shipped defaults; and the turn cap (`CLAUDE_SESSION_MAX_TURNS`) last.

To start an orchestrator session, quote `opus[1m]` (zsh reads brackets as a glob):

```sh
CLAUDE_SESSION_PROFILE=orchestrator claude --model fable
CLAUDE_SESSION_PROFILE=orchestrator-opus claude --model 'opus[1m]'
```

A repo that always orchestrates names it in `.claude/agentik/config.local.yaml`: `session: {profile: orchestrator-opus}`.

By default, house rules make the plugin deny `Workflow` and deny a helper above its session's model family. `house_rules: off` under `defaults:` in the user file turns both off, except under a profile that states `house_rules: keep`, as the suite's own six profiles do. `agentik session rules` says which rule holds.

## Budget

- After each tool call, the PostToolUse hook reads the transcript's new lines and writes `meter.json` (the used share of the context and turns ceilings). It re-picks the window, checking the engine's choice first, and records `window_source` and `limits_source`.
- Zones run by the larger share: clear from 0%, notice at 80%, wind-down at 90%, reserve at 92%, exhausted at 100%.
- `CHECKPOINT: ...` fires at the profile's `checkpoint_at` (80%), then every tenth tool call: bring the charter current, commit, and run `agentik session checkpoint`. Under `agentik session run`, a burst's `ALL IN` past `burst.line` (50% of context) triggers it too.
- `EXIT: ...` fires at 100%: land the act in flight, then exit.
- A RESPAWN close is the sitting's last act, done by Bash: `agentik-session checkpoint --respawn --charter <file>` reads only its `## Next act` section, whose first line must open on `RESPAWN` (otherwise exit 2, with no write). It checkpoints, writes `sessions/<session_id>/respawn.json`, then ends the turn. `--state <s>` hands the successor a checked state file. PostToolUse confirms the mark only for the main thread's own Bash call.
- `respawn` (`cap: 40`, `floor: 600`, `settle: 60`) holds a chain's guards and layers, like any other session key.
- `agentik session run` is the respawn chain: it uses the same `claude` arguments at each start, with a fresh `--session-id`. Once a RESPAWN is confirmed, the turn has stood for `settle` seconds, and no helper call is open, the chain ends the sitting, waits 10 s, and starts the next one. It never compacts, resumes, or restarts after a crash. A restart is held back by the cap (restarts in any 24 h), the floor (a sitting's minimum age), or a STOP file (`respawn/STOP`, `respawn/<chain>/STOP`); `status` names which one. With no first prompt or `--model` given, it adds `run.prompt` or `run.model` (`null` means the profile's own). `--profile NAME` names its profile. Under `starter`, a bare `run` prints the lines that turn the loop on (`agentik session setup`), then exits 2. An unsent prompt (`draft.json`) holds the end; a successor restores it.
- The spawn gate (the PreToolUse hook) works by posture: `off` stays silent; `signal` (the default) speaks but never blocks; `ask` asks first from wind-down on; `deny` also refuses a spawn in the reserve.
- `agentik session status` prints the one-line meter. `agentik session report` reads the SessionEnd hook's ledger, `<state>/ledger.jsonl`, with one row per ended session (its last row, if resumed). `report --chains` prints a chain's restart and stop lines. `report --hooks` prints only this plugin's hooks: per-event count, p50, p95, and nonzero exits from `hooks.jsonl`, then `claude_md_bytes`.

## Priority and pacing

- There are two session keys. `session.priority` ranks S1 harm, S2 blocks the goal, S3 the build order, and S4 the rest. `session.pacing` says the wakeup rides the act's last tool call, that a pending helper is the wake, and that a wait is reported as `WAITING <n>: <what>; <how to tell>; by <who>; est <zoned time|none>`, STALLED at `waiting`, with fill off.
- SessionStart's line carries both in one block of at most 320 bytes. `agentik session rules` prints both in full, as resolved.
- Any layer can override them, field by field, but `set` cannot. A level's text is quoted, since it holds ": ". No hook enforces either rule.

## Sharing the resolved configuration

The configuration layers from lowest to highest: the shipped profiles; `~/.claude/agentik/profiles.yaml`; the repo's `.claude/agentik/config.yaml`, then `config.local.yaml` beside it (gitignored); the launch profile; the session's overlay; and the invocation.

At SessionStart, the plugin writes the result to `${XDG_STATE_HOME:-~/.local/state}/agentik-session/sessions/<session_id>/resolved.json`, shaped `{"provider": {plugin, version, profile, resolved_at, inputs: [{path, sha256}]}, "<plugin>": {...}}`.

A dependent plugin takes `session_id` from hook stdin or from `$CLAUDE_CODE_SESSION_ID`. It accepts the file only when `provider.version` is in its range, reads its own section, and never writes to it; with no file present, it runs alone. `agentik session config show --resolved` prints this session's file.

The sibling plugins (`decisions`, `respeak`, and `relay`) are optional. This plugin works with none of them and accepts any version of each. `agentik session doctor` notes an absent one and what it would add.


## The charter

There is one file per sitting, `history/sittings/<date>-<n>.md` (the profile's `charter.dir`).

- `agentik session charter open "<goal>"` writes it.
- `agentik session charter check <file>` exits 2, naming the failing part, or 1 when it is red.
- `agentik session charter close --exit "<text>"` appends the exit line from the meter.
- With `session.priority` on, `open` writes `- open by level: none yet` under Handover, listing open items by level, highest first.
- `check` and `close` warn on a missing line, or on a `WAITING` line that is misshapen or stuck at `waiting`.

The charter has six parts, under 4,096 bytes: a title; a table (goal, budget, pin, window, agents); `## Done-ness`; `## Handover`; `## While waiting`, holding `- none` or ready/owed lines (a wait beside an S1 to S3 line, or an owed line, is red); and `## Next act`.

## Reading records

- `scripts/record FILE --sections` lists a markdown record's sections. `scripts/record FILE --section SPEC` prints the named ones: an index like `3`, a list like `3,5`, a range like `3-5`, or a heading prefix like `'§5'`.
- It exits 3 past `--max-bytes` (8192) without `--force`; the refusal names the subsections to ask for instead.

## The gate queue

Gates queue one per repo, under a load ceiling (RUNBOOK §5), cut at `gate.wall`.

- `gate run <repo> [--lock PATH]... -- <command>` prints `queued <id>`, then prints `est <m> min` on stderr (the median of the key's last 3 to 5 greens; none under 3). An existing lock path, or a running gate's lock, holds it back.
- Wake on a background `gate wait <id>` call, or on the hook's line; successors re-arm `## Gates`. It exits 0 on success, 2 when no such id exists, or 1 on timeout. `gate wait <id> --strict` instead reports the job's own code: 124 the wall, 125 a dead runner, 126 a lock past it. Results keep `head`.
- `gate land` reports red for a nested worktree, a branch behind main, or a bad merge file.

## The unattended loop

`agentik session unattended run <repo> [--rows a,b] [--until HH:MM] [--max-rows N] [--land PATH]` runs `relay/queue.yaml`'s rows in order. Each row runs as a `claude -p` builder in its own worktree, and never runs beside a relay run.

- A `merge-on-green` row lands as one gate job, through `--land` or `<repo>/scripts/land`. A verdict other than the log's `ok` or `red <step>` reads as red `gate-unrun`.
- It exits 0 at the queue's end, or at `--until` or `--max-rows`. It exits 3 on a limit, an auth error, or the run's `stop` file; `status` and `report` read its ledger.

## Design of record

- `design/overhaul-r1.md`: the design of this version.
- `design/conventions.md`: the conventions shared by the sibling plugins.
- `design/packets/`: one packet per build row, each with its acceptance lines.
- Each sitting's decisions: the `## Handover` of its charter under `history/sittings/`.

## Tests

- `make test` runs the whole suite, using a fake `claude` on PATH, spending no quota.
- For targeted runs: `.venv/bin/python -m pytest -q tests/<file>.py`. `tests/test_readme.py` checks this README.
- `make check` is the gate: it runs test, lint, doclint, hygiene, and validate (`claude plugin validate`), then checks README freshness against `design/readme/rendered.sha256` (`readme: stale` exits 2).
- `make readme` renders this README from `design/readme/source.md` through respeak's technical mode, and writes both sidecar lines. Edit the source, never the README.

## Conventions shared with the sibling plugins

`session`, `decisions`, `respeak` and `relay` each work alone, under shared conventions.

- `scripts/hygiene` (the public-hygiene scan) and `scripts/doclint` (the doc gate) stay byte-identical across the four repos.
- The README sidecar is `design/readme/rendered.sha256`, holding two `shasum -a 256` lines.
- Siblings are named by plugin id only.

## Status

Status: version `v2.0.0-alpha.279`, rendered `2026-12-04`, `9424` tests in the suite.

## Credit

Two ideas started this: reading the reset time out of Claude Code's statusline `rate_limits` payload, and lifting `session_id` from a headless run's JSON to emit a working `claude --resume` line. Both come from [claude-nextsession](https://github.com/pcx-wave/claude-nextsession) by pcx-wave (MIT). The implementation here is new.

## License

MIT
