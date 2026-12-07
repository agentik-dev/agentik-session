# agentik-session

<img src="assets/icon.svg" alt="" width="56" align="left">

`session` is a Claude Code plugin. It gives each session a budget the session can see: a meter over context and turns, a checkpoint at 80%, and a note of what is done and what is next.

Use it when a session runs long enough to lose its thread.

Install it in a terminal, then type the second line in a new Claude Code session:

```
claude plugin marketplace add agentik-dev/agentik-commons; claude plugin install session@agentik
/session:status
```

It needs Claude Code and the system's Python 3.9+, and it refuses Claude Code's Workflow tool. No clone, no package: it works alone.
Part of [agentik](https://github.com/agentik-dev): the other tools, and how to leave.

## Why it exists

The plugin gives each session one named profile, a budget with a stop, and a written charter. Together, they answer "how much may this session spend, and what happens when it runs out".

## Install

```bash
claude plugin marketplace add agentik-dev/agentik-commons
claude plugin install session@agentik
```

- The plugin carries its code (`plugin/lib/claude_session/`) and runs it under `/usr/bin/python3`. Hooks never use PATH, so a session keeps its version until it respawns.
- `/session:install-cli` gives the terminal a CLI. A fresh Mac's relay band needs this CLI: it freezes the plugin's `lib/` under `~/.local/share/agentik-session/<hash>/` and writes `~/.local/bin/agentik-session`, run with `-I` under `/usr/bin/python3`. From a clone, run `make install`; a dirty tree exits 2.
- Then run `agentik session doctor`. It checks the tool, plugin and hooks. It notes an absent optional sibling and lists the instruction files a repo's last session loaded. Exit 2 names the failing check and its remedy.
- To upgrade, run `claude plugin update session@agentik`. New sessions pick up the update right away; sessions already running pick it up at their next respawn. A new session moves a launcher forward.
- At run time, the tool uses only Python's standard library.

## Commands and skills

Each command wraps one CLI verb.

| command | example | what it does |
|---|---|---|
| `/session:status` | `/session:status --json` | this session's meter: context, turns, zone |
| `/session:profile` | `/session:profile builder` | list the profiles, or show one resolved for this repo |
| `/session:set` | `/session:set posture ask` | change one setting for this session |
| `/session:checkpoint` | `/session:checkpoint -m "act 2 landed" --commit a.md` | mark a handoff-ready point; `--commit` accepts only the named paths |
| `/session:doctor` | `/session:doctor` | check the setup |
| `/session:report` | `/session:report --since 2026-09-01` | the ledger, one row per ended session |
| `/session:gate` | `/session:gate --json` | the gate queue: running, queued, the last five done |
| `/session:install-cli` | `/session:install-cli` | write the terminal's launcher |

Skills:

- `session`: profiles, session-only settings, the budget (the meter, the zones, CHECKPOINT and EXIT), the charter, and the priority and pacing rules.
- `read`, invoked as `/session:read <file> [SPEC]`: reads a markdown record by sections, never all at once. Example: `/session:read design/overhaul-r1.md '§5'`.
- `unattended`, invoked as `/session:unattended [report]`: the newest run's status or report; it never starts a run.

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
| `akt` | `akt --dry-run`; `akt` is `run --`, alone with `run.prompt` (needs an agentik setup) |

Hooks (`plugin/hooks/hooks.json`) run at these points: SessionStart; PreToolUse on every tool; PostToolUse; PostToolUseFailure; PostToolBatch; UserPromptSubmit; Stop; SessionEnd; and PreCompact. PreToolUse gates `Agent|Task`, denies `Workflow`, and refuses writes to files that the checkout's, a folder's or the user's gate list names, with `*` matching one path segment. PreCompact blocks an automatic compaction; a sitting restarts instead, except under `starter`, which allows it. A typed `/compact` is never blocked.

## Profiles

Profiles ship in `plugin/lib/claude_session/profiles.yaml`. The `defaults` entry carries every field; a profile names only what it changes. Each profile holds `tiers`: design fable, build opus, words, mend sonnet, lookup haiku. `start` exports the build tier as `CLAUDE_CODE_SUBAGENT_MODEL`.

| profile | for |
|---|---|
| `starter` | the default profile when none is named: the meter is on, with no charter, priority, pacing or respawn |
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

- `agentik session start <profile>` launches Claude Code with that profile, using flags, never `settings.json`. `--max-turns N` sets `CLAUDE_SESSION_MAX_TURNS`, which caps the turn ceiling. `start` sets `CLAUDE_SESSION_DEPTH` to the parent session's depth plus one. A nested `start` exits 2 unless you pass `--nested`.
- `agentik session set <knob> <value>` changes this session only. A launch-time knob prints its in-session form, when it has one. `set tier.<role> <model>` and `set cap <model>` (each with `--until`) hold the session's tiers. `--save` writes a tier to a layer file, and `posture` applies at once. `set fill <reset|opus> [--until <zoned time>]` is the owner's word alone: an orchestrator's 1M main thread, for this session, never past the week's reset. `run` hands it on. `set fill off` ends it from any seat.
- A session's profile is its role. SessionStart reads the name from `CLAUDE_SESSION_PROFILE` (or `CLAUDE_SESSION_CONFIG`, set by `start`); if that is absent, it reads `session.profile` from `config.local.yaml`, then from `config.yaml`, then from the user's `defaults.profile`, and falls back to `starter`. Naming `frontier` takes on the sitting discipline. A helper (`CLAUDE_SESSION_HELPER=1`) inherits the profile but resolves as `builder`.
- Claude Code's measured window (`context.window`) decides the ceilings. A model change updates the window, the ceilings and the context-percent figure at its next measurement. Before that first measurement, the `models:` table in `profiles.yaml` sets the window: 1M for fable and mythos; 200k for a bare `opus`, or 1M as `opus[1m]`; 200k for sonnet and haiku.
- The role decides the ceilings: `ceilings` for a 200k window, `ceilings_1m` for 1M. Every role gets 400 turns and 180000 context tokens on a 200k window, or 400000 on a 1M window. `builder` keeps 180000 on both.
- Precedence, field by field: a user or project layer's `ceilings` (both windows) or `ceilings_1m` (1M) wins first; then the role's own ceilings; then the shipped defaults; the turn cap (`CLAUDE_SESSION_MAX_TURNS`) applies last.

Start an orchestrator session by quoting `opus[1m]`, since zsh reads brackets as a glob:

```sh
CLAUDE_SESSION_PROFILE=orchestrator claude --model fable
CLAUDE_SESSION_PROFILE=orchestrator-opus claude --model 'opus[1m]'
```

A repo that always orchestrates names it in `.claude/agentik/config.local.yaml`: `session: {profile: orchestrator-opus}`.

House rules: by default, the plugin denies `Workflow` and denies a helper above its session's model family. Setting `house_rules: off` under `defaults:` in the user file turns both off, except under a profile that states `house_rules: keep`, as the suite's own six do. `agentik session rules` reports which rule applies.

## Budget

- After each tool call, PostToolUse reads the transcript's new lines and writes `meter.json` (the used share of each ceiling). It re-picks the window, the engine's choice first, and records `window_source` and `limits_source`.
- Zones are set by whichever ceiling has the larger used share: clear from 0%, notice from 80%, wind-down from 90%, reserve from 92%, exhausted at 100%.
- `CHECKPOINT: ...` fires at the profile's `checkpoint_at` (80%), then every tenth tool after that: bring the charter current, commit, and run `agentik session checkpoint`. Under `agentik session run`, a burst's `ALL IN` past `burst.line` (50% of context) also triggers it.
- `EXIT: ...` fires at 100%: land the act in flight, then exit.
- A RESPAWN close is the sitting's last act, run by Bash: `agentik-session checkpoint --respawn --charter <file>` reads only the charter's `## Next act` section. Its first line must open on `RESPAWN`, or the command exits 2 and writes nothing. Otherwise, it checkpoints, writes `sessions/<session_id>/respawn.json`, and then the turn ends. `--state <s>` hands the successor a checked state file. PostToolUse confirms the mark only for the main thread's own Bash.
- `respawn` (`cap: 40`, `floor: 600`, `settle: 60`) holds a chain's guards and layers the same way any session key does.
- `agentik session run` is the respawn chain: it reuses the same `claude` arguments at each start, with a fresh `--session-id`. After a confirmed RESPAWN, once `settle` idle seconds pass with no helper open, it ends the sitting, waits 10 s, and starts the next. It never compacts, resumes, or restarts after a crash. A restart waits for the cap (restarts per 24 h), the floor (a sitting's least age), or a STOP file (`respawn/[<chain>/]STOP`); `status` names which one holds it. Each stop prints a restart line, except on a hangup. With no first prompt or `--model` given, it adds `run.prompt` (none, if there is no agentik setup here: `history/sittings/` in a git repo, or records) or `run.model` (`null`: the profile's own). `--profile NAME` names its profile. Under `starter`, a bare `run` points to `agentik session setup` and exits 2. An unsent prompt (`draft.json`) holds the end; a successor restores it.
- The spawn gate (a PreToolUse hook) behaves by posture: `off` is silent; `signal` (the default) speaks but never blocks; `ask` asks first starting from wind-down; `deny` also refuses a spawn in the reserve zone.
- `agentik session status` prints the one-line meter. `report` reads the SessionEnd ledger (`<state>/ledger.jsonl`), one row per ended session (its last row, if resumed). `report --chains` prints a chain's restart and stop lines. `report --hooks` prints only this plugin's hooks, per event: count, p50, p95 and nonzero exits (from `hooks.jsonl`), then `claude_md_bytes`.

## Priority and pacing

- Two session keys: `session.priority` (S1 harm, S2 blocks the goal, S3 the build order, S4 the rest) and `session.pacing` (the wakeup follows the act's last tool call; a pending helper is also a wake; a wait is stated as `WAITING <n>: <what>; <how to tell>; by <who>; est <zoned time|none>`, and is STALLED at `waiting`; fill off).
- SessionStart's line carries them in one block of at most 320 bytes. `agentik session rules` prints both in full, as resolved.
- Any layer can override them, field by field, but `set` cannot. A level's text is quoted, because it holds ": ".

## Sharing the resolved configuration

The configuration is layered, from lowest to highest: the shipped profiles; `~/.claude/agentik/profiles.yaml`; the repo's `.claude/agentik/config.yaml`, then `config.local.yaml` beside it (gitignored); the launch profile; the session's overlay; and the invocation.

At SessionStart, the plugin writes the result to `${XDG_STATE_HOME:-~/.local/state}/agentik-session/sessions/<session_id>/resolved.json`, shaped `{"provider": {plugin, version, profile, resolved_at, inputs: [{path, sha256}]}, "<plugin>": {...}}`.

A dependent plugin takes `session_id` from hook stdin or `$CLAUDE_CODE_SESSION_ID`. It accepts the file only if `provider.version` is in range, reads its own section, and never writes to it; with no file present, it runs alone. `agentik session config show --resolved` prints this session's file.

The sibling plugins, `decisions`, `respeak` and `relay`, are optional. This plugin needs none of them and works with any version of each. `agentik session doctor` notes an absent sibling and what it would add.

## The charter

One file per sitting, `history/sittings/<date>-<n>.md` (the profile's `charter.dir`).

- `agentik session charter open "<goal>"` writes it.
- `agentik session charter check <file>` exits 2 and names the failing part, or exits 1 when the charter is red.
- `agentik session charter close --exit "<text>"` appends the exit line from the meter.
- With `session.priority` on, `open` writes `- open by level: none yet` under Handover, which lists open items by level, with the highest level first.
- `check` and `close` warn on a missing line, or on a `WAITING` entry that is misshapen or still at `waiting`.

The charter has six parts, all under 4,096 bytes: a title; a table (goal, budget, pin, window, agents); `## Done-ness`; `## Handover`; `## While waiting`, which holds `- none` or ready/owed lines (a wait next to an S1 to S3 item, or an owed line, is red); and `## Next act`.

## Reading records

- `scripts/record FILE --sections` lists a record's sections. `scripts/record FILE --section SPEC` prints the named ones: an index `3`, a list `3,5`, a range `3-5`, or a heading prefix `'§5'`.
- Past `--max-bytes` (8192) without `--force`, the command exits 3; the refusal names the subsections you can ask for instead.

## The gate queue

Gates queue one per repo, under a load ceiling (RUNBOOK §5), and are cut at `gate.wall`.

- `gate run <repo> [--lock PATH]... -- <command>` prints `queued <id>`, then `est <m> min` on stderr: the median of the key's last 3 to 5 green runs (none under 3 runs). An existing lock path, or a running gate's lock, delays it.
- Wake happens via a background `gate wait <id>`, or via the hook's line; successors re-arm `## Gates`. It exits 0 on success, 2 if there is no such id, or 1 on timeout. `gate wait <id> --strict` reports the job's own exit: 124 for the wall, 125 for a dead runner, 126 for a lock past it. Results keep `head`.
- `gate land` marks red a nested worktree, a branch behind main, or a bad merge file.

## The unattended loop

`agentik session unattended run <repo> [--rows a,b] [--until HH:MM] [--max-rows N] [--land PATH]` runs the rows in `relay/queue.yaml` in order. Each row runs a `claude -p` builder in its own worktree, never alongside a relay run.

- A `merge-on-green` row lands as one gate job, through `--land` or `<repo>/scripts/land`. A verdict other than the log's `ok` or `red <step>` counts as red `gate-unrun`.
- It exits 0 at the queue's end, at `--until`, or at `--max-rows`. It exits 3 on a limit, an auth error, or the run's `stop` file. `status` and `report` read its ledger.

## Design of record

- `design/overhaul-r1.md`: the design of this version.
- `design/conventions.md`: the conventions shared by the sibling plugins.
- `design/packets/`: one packet per build row, each with its acceptance lines.
- Each sitting's decisions: the `## Handover` of its charter under `history/sittings/`.

## Tests

- `make test`: the whole suite, with a fake `claude` on PATH and no quota spent.
- Targeted lines: `.venv/bin/python -m pytest -q tests/<file>.py`; `tests/test_readme.py` checks this README.
- `make check` is the gate: it runs test, lint, doclint, hygiene, and validate (`claude plugin validate`), then checks README freshness against `design/readme/rendered.sha256`; `readme: stale` means exit 2.
- `make readme` renders this README from `design/readme/source.md` through respeak's technical mode and writes both sidecar lines. Edit the source, never the README.

## Conventions shared with the sibling plugins

`session`, `decisions`, `respeak` and `relay` each work alone, under shared conventions.

- `scripts/hygiene` (the public-hygiene scan) and `scripts/doclint` (the doc gate) are byte-identical across the four repos.
- The README sidecar: `design/readme/rendered.sha256`, two `shasum -a 256` lines.
- Siblings are named by plugin id only.

## Status

Status: version `v2.0.0-alpha.292`, rendered `2026-12-04`, `9439` tests in the suite.

## Credit

Two ideas got this started: reading the reset time out of Claude Code's statusline `rate_limits` payload, and lifting `session_id` from a headless run's JSON to emit a working `claude --resume` line. Both come from [claude-nextsession](https://github.com/pcx-wave/claude-nextsession) by pcx-wave (MIT). The implementation here is new.

## License

MIT
