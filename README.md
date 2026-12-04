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
Part of [agentik](https://github.com/agentik-dev): the other tools, and how to leave it.

## Why it exists

The plugin gives each session one named profile, a budget with a stop, and a written charter. Its family of tools answers one question: "how much may this session spend, and what happens when it runs out".

## Install

```bash
claude plugin marketplace add agentik-dev/agentik-commons
claude plugin install session@agentik
```

- The plugin carries its own code (`plugin/lib/claude_session/`) and runs it under `/usr/bin/python3`. Hooks never use PATH, so a session keeps the same version until it respawns.
- `/session:install-cli` gives the terminal a CLI, which a fresh Mac's relay band needs: it freezes the plugin's `lib/` under `~/.local/share/agentik-session/<hash>/` and writes `~/.local/bin/agentik-session`, which runs with `-I` under `/usr/bin/python3`. Run `make install` from a clone; a dirty tree exits 2.
- Then run `agentik session doctor`. It checks the tool, the plugin, and the hooks. It notes any missing optional sibling plugin, and lists the instruction files the repo's last session loaded. If it exits with code 2, it names the failing check and its fix.
- To upgrade, run `claude plugin update session@agentik`. New sessions pick up the update right away; sessions already running pick it up at their next respawn. A new session also moves a launcher forward.
- At run time, the tool uses only Python's standard library.

## Commands and skills

Each command wraps one CLI verb.

| command | example | what it does |
|---|---|---|
| `/session:status` | `/session:status --json` | this session's meter: context, turns, and zone |
| `/session:profile` | `/session:profile builder` | lists the profiles, or shows the one resolved for this repo |
| `/session:set` | `/session:set posture ask` | changes one setting for this session |
| `/session:checkpoint` | `/session:checkpoint -m "act 2 landed" --commit a.md` | marks a point ready for handoff; `--commit` takes only the named paths |
| `/session:doctor` | `/session:doctor` | checks the setup |
| `/session:report` | `/session:report --since 2026-09-01` | lists the ledger, one row per ended session |
| `/session:gate` | `/session:gate --json` | shows the gate queue: running, queued, and the last five done |
| `/session:install-cli` | `/session:install-cli` | writes the terminal's launcher |

Skills:

- `session`: profiles, session-only settings, the budget (the meter, the zones, CHECKPOINT and EXIT), the charter, and the priority and pacing rules.
- `read`, invoked as `/session:read <file> [SPEC]`: reads a markdown record by sections, never the whole record. Example: `/session:read design/overhaul-r1.md '§5'`.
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

Hooks (`plugin/hooks/hooks.json`) cover SessionStart, PreToolUse on every tool, PostToolUse, PostToolUseFailure, PostToolBatch, UserPromptSubmit, Stop, SessionEnd, and PreCompact. PreToolUse gates `Agent|Task`, denies `Workflow`, and refuses writes to files that the checkout's, a folder's, or the user's gate list names, including a `*` in one path segment. PreCompact blocks an automatic compaction (a sitting restarts instead, and `starter` allows it), but it never blocks a typed `/compact`.

## Profiles

Profiles ship in `plugin/lib/claude_session/profiles.yaml`. The `defaults` entry carries every field; a profile names only what it changes. Each profile holds `tiers`: design uses fable, build uses opus, words, mend uses sonnet, and lookup uses haiku; `start` exports build as `CLAUDE_CODE_SUBAGENT_MODEL`.

| profile | for |
|---|---|
| `starter` | the default when no profile is named: the meter is on, with no charter, priority, pacing, or respawn |
| `frontier` | everything on the seat, at full effort |
| `balanced` | the main thread runs on Opus, subagents on Sonnet |
| `local` | the main thread runs on the seat; subagents run locally, via `agentik-agents local` |
| `local-only` | main thread and subagents both run on the local model; posture `off` |
| `scratch` | for a test project; posture `off`, with no charter required |
| `review` | read-only access to Read, Glob, and Grep; permission mode `plan` |
| `packets` | writes packets and designs; it never builds |
| `builder` | the profile the relay spawns; posture `deny` |
| `orchestrator` | for large, complex work: Fable 5.1 on its 1M window |
| `orchestrator-opus` | for small and medium orchestrated projects: Opus 5.5 on its 1M window |

- `agentik session start <profile>` launches Claude Code with that profile, using flags only, never `settings.json`. `--max-turns N` sets `CLAUDE_SESSION_MAX_TURNS`, which caps the turn ceiling. `start` sets `CLAUDE_SESSION_DEPTH` to the parent's depth plus one. A nested `start` exits 2 without `--nested`.
- `agentik session set <knob> <value>` changes this session only. Launch-time knobs print their in-session equivalent. `set tier.<role> <model>` and `set cap <model>` (each with `--until`) hold the session's tiers. `--save` writes a tier to a layer file. `posture` applies immediately. `set fill <reset|opus> [--until <zoned time>]` is the owner's word alone: it affects an orchestrator's 1M main thread, in this session, never past the week's reset. `run` hands it on. `set fill off` ends it from any seat.
- A session's profile is its role. The SessionStart hook picks the name in this order: `CLAUDE_SESSION_PROFILE`, then `session.profile` in `config.local.yaml`, then in `config.yaml`, then the user's `defaults.profile`, else `starter`. Naming `frontier` there brings the sitting discipline with it. A helper (`CLAUDE_SESSION_HELPER=1`) inherits that variable but resolves as `builder`.
- Claude Code's measured window (`context.window`) decides: a model change moves the window, the ceilings, and the context percentage at the next measurement. Before that first measurement, the `models:` table in `profiles.yaml` applies: fable and mythos get 1M; a bare `opus` gets 200k, or 1M when written as `opus[1m]`; sonnet and haiku get 200k. Opus's exact version comes from the SessionStart payload's `model` field, then the profile's, then `ANTHROPIC_MODEL`, then the settings'.
- The role decides the ceilings: `ceilings` applies on a 200k window, `ceilings_1m` on a 1M window. Every role gets 400 turns on both windows: 180000 context tokens on the 200k window and 400000 on the 1M window, except `builder`, which keeps 180000 on both.
- Precedence order: a user or project layer that sets `ceilings` (both windows) or `ceilings_1m` (the 1M window) wins first, field by field. Next comes the role's ceilings for the resolved window, then the shipped defaults. The turn cap (`CLAUDE_SESSION_MAX_TURNS`) applies last.

Start an orchestrator session (quote `opus[1m]`, since zsh reads brackets as a glob):

```sh
CLAUDE_SESSION_PROFILE=orchestrator claude --model fable
CLAUDE_SESSION_PROFILE=orchestrator-opus claude --model 'opus[1m]'
```

A repo that always orchestrates names the profile in `.claude/agentik/config.local.yaml`: `session: {profile: orchestrator-opus}`.

## Budget

- After each tool call, the PostToolUse hook reads the transcript's new lines, writes `meter.json` (the used share of the context and turns ceilings), re-picks the window (the engine's choice first), and records `window_source` and `limits_source`.
- Zones are set by the larger share: clear from 0%, notice at 80%, wind-down at 90%, reserve at 92%, exhausted at 100%.
- `CHECKPOINT: ...` appears at the profile's `checkpoint_at` (80%), then every tenth tool call: bring the charter current, commit, and run `agentik session checkpoint`. Under `agentik session run`, a burst's `ALL IN` past `burst.line` (50% of context) triggers it too.
- `EXIT: ...` appears at 100%: land the act in flight, then exit.
- A RESPAWN close is the sitting's last act, done by Bash: `agentik-session checkpoint --respawn --charter <file>` reads only the `## Next act` section, whose first line must open on `RESPAWN` (otherwise it exits 2 and writes nothing). It then checkpoints, writes `sessions/<session_id>/respawn.json`, and ends the turn. `--state <s>` hands the successor a checked state file. PostToolUse confirms the mark only for the main thread's own Bash calls.
- `respawn` (`cap: 40`, `floor: 600`, `settle: 60`) holds a chain's guards, and it layers the same way any session key does.
- `agentik session run` is the respawn chain: it uses the same `claude` arguments at each start, with a fresh `--session-id`. Once a RESPAWN is confirmed and the turn has stood for `settle` seconds with no helper call open, it ends the sitting, waits 10 s, and starts the next one. It never compacts, resumes, or restarts after a crash. A restart is held by the cap (restarts in any 24 h), the floor (a sitting's minimum age), or a STOP file (`respawn/STOP`, `respawn/<chain>/STOP`); `status` names which one. With no first prompt or `--model` given, it adds `run.prompt` or `run.model` (`null` meaning the profile's own). `--profile NAME` names its profile. Under `starter` a bare `run` prints the lines that turn the loop on (`agentik session setup`), exit 2. An unsent prompt (`draft.json`) holds the end; a successor restores it.
- The spawn gate (the PreToolUse hook) behaves by posture: `off` stays silent; `signal` (the default) speaks but never blocks; `ask` asks first starting from wind-down; `deny` also refuses a spawn once in reserve.
- `agentik session status` prints the one-line meter. `agentik session report` reads the SessionEnd hook's ledger, `<state>/ledger.jsonl`, with one row per ended session (if resumed, its last row). `report --chains` prints a chain's restart and stop lines. `report --hooks` prints only this plugin's hooks: per-event count, p50, p95, and nonzero exits from `hooks.jsonl`, then `claude_md_bytes`.

## Priority and pacing

- There are two session keys. `session.priority` ranks S1 harm, S2 blocks on the goal, S3 the build order, S4 the rest. `session.pacing` covers how the session wakes: the wakeup rides the act's last tool call, a pending helper is the wake, and a wait is stated as `WAITING <n>: <what>; <how to tell>; by <who>; est <zoned time|none>`, which is STALLED at `waiting`, with fill off.
- SessionStart's line carries both keys in one block of at most 320 bytes. `agentik session rules` prints both in full, as resolved.
- Any layer can override them, field by field; `set` cannot. A level's text is quoted, because it holds ": ". No hook enforces either.

## Sharing the resolved configuration

The configuration is layered, lowest first: the shipped profiles, then `~/.claude/agentik/profiles.yaml`, then the repo's `.claude/agentik/config.yaml`, then `config.local.yaml` beside it (gitignored), then the launch profile, then the session's overlay, then the invocation.

At SessionStart, the plugin writes the result to `${XDG_STATE_HOME:-~/.local/state}/agentik-session/sessions/<session_id>/resolved.json`, shaped as `{"provider": {plugin, version, profile, resolved_at, inputs: [{path, sha256}]}, "<plugin>": {...}}`.

A dependent plugin takes `session_id` from hook stdin or `$CLAUDE_CODE_SESSION_ID`. It accepts the file only when `provider.version` falls in its supported range, reads only its own section, and never writes to it. With no file present, it runs alone. `agentik session config show --resolved` prints this session's file.

The sibling plugins, `decisions`, `respeak`, and `relay`, are optional. This plugin works with none of them and accepts any version of each. `agentik session doctor` notes any that is missing and what it would add.

## The charter

There is one file per sitting, `history/sittings/<date>-<n>.md` (the profile's `charter.dir`).

- `agentik session charter open "<goal>"` writes the charter file.
- `agentik session charter check <file>` exits 2 and names the failing part, or exits 1 when something is red.
- `agentik session charter close --exit "<text>"` appends the exit line that comes from the meter.
- With `session.priority` on, `open` writes `- open by level: none yet` under Handover, listing open items by level, highest first.
- `check` and `close` warn when a line is missing, or when a `WAITING` line is misshapen or stuck at `waiting`.

It has six parts, under 4,096 bytes total: a title; a table (goal, budget, pin, window, agents); `## Done-ness`; `## Handover`; `## While waiting`, which holds `- none` or ready/owed lines (a wait next to an S1-to-S3 item or an owed line is red); and `## Next act`.

## Reading records

- `scripts/record FILE --sections` lists a markdown record's sections. `scripts/record FILE --section SPEC` prints the named ones: an index like `3`, a list like `3,5`, a range like `3-5`, or a heading prefix like `'§5'`.
- It exits 3 past `--max-bytes` (8192) without `--force`; the refusal names which subsections to ask for instead.

## The gate queue

Gates queue one per repo, under a load ceiling (RUNBOOK §5), and are cut at `gate.wall`.

- `gate run <repo> [--lock PATH]... -- <command>` prints `queued <id>`, then prints `est <m> min` on stderr (the median of the key's last 3 to 5 green runs; never under 3). An existing lock path, or a running gate's lock, holds the new one back.
- Wake on a background `gate wait <id>` call or the hook's line; successors re-arm `## Gates`. It exits 0 normally, 2 when there is no such id, or 1 on timeout. `gate wait <id> --strict` reflects the job's own exit: 124 for the wall, 125 for a dead runner, 126 for a lock that outlived it. Results keep `head`.
- `gate land` reports red for a nested worktree, a branch behind main, or a bad merge file.

## The unattended loop

`agentik session unattended run <repo> [--rows a,b] [--until HH:MM] [--max-rows N] [--land PATH]` runs the rows of `relay/queue.yaml` in order, each as a `claude -p` builder in its own worktree, never alongside a relay run.

- A `merge-on-green` row lands as one gate job, through `--land` or `<repo>/scripts/land`. Any verdict other than the log's `ok` or `red <step>` reads as red `gate-unrun`.
- It exits 0 at the queue's end, at `--until`, or at `--max-rows`. It exits 3 on a limit, an auth error, or the run's `stop` file. `status` and `report` read its ledger.

## Design of record

- `design/overhaul-r1.md`: the design of this version.
- `design/conventions.md`: the conventions shared by the sibling plugins.
- `design/packets/`: one packet per build row, each carrying its own acceptance lines.
- Each sitting's decisions live in the `## Handover` section of its charter, under `history/sittings/`.

## Tests

- `make test` runs the whole suite, with a fake `claude` on PATH, and spends no quota.
- For targeted runs: `.venv/bin/python -m pytest -q tests/<file>.py`; `tests/test_readme.py` checks this README.
- `make check` is the gate: it runs test, lint, doclint, hygiene, and validate (`claude plugin validate`), then checks README freshness against `design/readme/rendered.sha256` (`readme: stale` exits 2). It is bounded: one run per tree (`.check.lock`), a 1800 s wall, and it holds off above a load of 4 x cores.
- `make readme` renders this README from `design/readme/source.md`, through respeak's technical mode, and writes both sidecar lines. Edit the source file, never the README directly.

## Conventions shared with the sibling plugins

`session`, `decisions`, `respeak`, and `relay` each work alone, under shared conventions.

- `scripts/hygiene` (the public-hygiene scan) and `scripts/doclint` (the doc gate) stay byte-identical across the four repos.
- The README sidecar, `design/readme/rendered.sha256`, holds two `shasum -a 256` lines.
- The packet shape: six sections, a `verify` row, the gate line, and targeted acceptance lines.
- Siblings are named by plugin id only.

## Status

Status: version `v2.0.0-alpha.275`, rendered `2026-12-03`, `9353` tests in the suite.

## Credit

Two ideas started this: reading the reset time from Claude Code's statusline `rate_limits` payload, and lifting `session_id` from a headless run's JSON to produce a working `claude --resume` line. Both come from [claude-nextsession](https://github.com/pcx-wave/claude-nextsession) by pcx-wave (MIT). The implementation here is new.

## License

MIT
