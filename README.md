# agentik-session

<img src="assets/icon.svg" alt="" width="56" align="left">

`session` is a Claude Code plugin that gives each session a budget it can see: a meter over context and turns, a checkpoint at 80%, and a note of what is done and what is next.

Use it when a session runs long enough to lose its thread.

Install it in a terminal, then type the second line in a new Claude Code session:

```
claude plugin marketplace add agentik-dev/agentik-commons; claude plugin install session@agentik
/session:status
```

It needs Claude Code and the system's Python 3.9+. It refuses Claude Code's Workflow tool. It needs no clone and no package: it works alone.
This plugin is part of [agentik](https://github.com/agentik-dev), which lists the other tools and how to leave.

## Why it exists

The plugin gives each session one named profile, a budget with a stop, and a written charter. Together, they answer one question: "how much may this session spend, and what happens when it runs out".

## Install

```bash
claude plugin marketplace add agentik-dev/agentik-commons
claude plugin install session@agentik
```

- The plugin carries its own code (`plugin/lib/claude_session/`) and runs it under `/usr/bin/python3`. Hooks never use PATH, so a session keeps the same version until it respawns.
- `/session:install-cli` gives the terminal a CLI. A fresh Mac's relay band needs this: the command freezes the plugin's `lib/` under `~/.local/share/agentik-session/<hash>/` and writes `~/.local/bin/agentik-session`, run with `-I` under `/usr/bin/python3`. From a clone, run `make install`; a dirty tree exits 2.
- Then run `agentik session doctor`. It checks the tool, plugin, and hooks; notes any absent optional sibling; and lists the instruction files that a repo's last session loaded. Exit 2 names the failing check and its remedy.
- To upgrade, run `claude plugin update session@agentik`. New sessions pick it up immediately; live sessions pick it up at their next respawn. A new session also moves a launcher forward.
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
- `read`, invoked as `/session:read <file> [SPEC]`, reads a markdown record section by section, never the whole file. Example: `/session:read design/overhaul-r1.md '§5'`.
- `unattended`, invoked as `/session:unattended [report]`, shows the newest run's status or report; it never starts a run.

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

Hooks (`plugin/hooks/hooks.json`) cover SessionStart, PreToolUse on every tool (it gates `Agent|Task`, denies `Workflow`, and refuses writes to files that the checkout's, a folder's, or the user's gate list names, with `*` standing for one path segment), PostToolUse, PostToolUseFailure, PostToolBatch, UserPromptSubmit, Stop, SessionEnd, and PreCompact. PreCompact blocks an automatic compaction, so a sitting restarts instead unless `starter` allows it, and it never blocks a typed `/compact`.

## Profiles

Profiles ship in `plugin/lib/claude_session/profiles.yaml`. The `defaults` entry holds every field, and each profile names only what it changes. Each profile also holds `tiers`: design fable, build opus, words, mend sonnet, lookup haiku. `start` exports the build tier as `CLAUDE_CODE_SUBAGENT_MODEL`.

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

- `agentik session start <profile>` launches Claude Code with that profile, using flags only, never `settings.json`. `--max-turns N` sets `CLAUDE_SESSION_MAX_TURNS`, which caps the turn ceiling. `start` also sets `CLAUDE_SESSION_DEPTH` to the parent's depth plus one, and a nested `start` exits 2 unless it passes `--nested`.
- `agentik session set <knob> <value>` changes this session only. Launch-time knobs print their in-session equivalent. `set tier.<role> <model>` and `set cap <model>` (each with `--until`) hold the session's tiers; `--save` writes a tier to a layer file; `posture` applies at once. `set fill <reset|opus> [--until <zoned time>]` is the owner's word alone: it extends an orchestrator's 1M main thread for this session, never past the week's reset. `run` hands that setting on, and `set fill off` ends it from any seat.
- A session's profile is its role. The SessionStart hook takes the profile name from `CLAUDE_SESSION_PROFILE` (or `CLAUDE_SESSION_CONFIG`, which `agentik session start` sets); failing that, from `session.profile` in `config.local.yaml`, then in `config.yaml`, then the user's `defaults.profile`, and finally `starter`. Naming `frontier` there takes on the sitting discipline. A helper (`CLAUDE_SESSION_HELPER=1`) inherits that variable but resolves as `builder`.
- Claude Code's measured window (`context.window`) decides window, ceilings, and ctx % at its next measure, and a model change shifts all three. Before that first measurement, the `models:` table in `profiles.yaml` sets the default: fable and mythos get 1M; a bare `opus` gets 200k, or 1M when written as `opus[1m]`; sonnet and haiku get 200k. Opus's own version comes from the SessionStart payload's `model` field, then the profile's, then `ANTHROPIC_MODEL`, then the settings'.
- The role decides the ceilings: `ceilings` governs a 200k window, `ceilings_1m` governs 1M. Every role gets 180000 context tokens and 400 turns on both windows, except the two orchestrators, which get 400000 context tokens and 400 turns on 1M.
- Precedence: a user or project layer that sets `ceilings` (both windows) or `ceilings_1m` (1M) wins, field by field. Next come the role's ceilings for the resolved window, then the shipped defaults. The turn cap (`CLAUDE_SESSION_MAX_TURNS`) applies last.

Start an orchestrator session like this (quote `opus[1m]`, since zsh reads brackets as a glob):

```sh
CLAUDE_SESSION_PROFILE=orchestrator claude --model fable
CLAUDE_SESSION_PROFILE=orchestrator-opus claude --model 'opus[1m]'
```

A repo that always orchestrates can name that in `.claude/agentik/config.local.yaml`: `session: {profile: orchestrator-opus}`.

## Budget

- The meter: after every tool, the PostToolUse hook reads the transcript's new lines and writes `meter.json`, the used share of the two ceilings, context and turns. It re-picks the window, checking the engine's first, and records `window_source` and `limits_source`.
- Zones run by the larger share: clear from 0%, notice from 80%, wind-down from 90%, reserve from 92%, and exhausted at 100%.
- `CHECKPOINT: ...` arrives at the profile's `checkpoint_at` (80%), then every tenth tool after that; it means bring the charter current, commit, and run `agentik session checkpoint`. Under `agentik session run` it also follows a burst's `ALL IN` once the context passes `burst.line` (25%).
- `EXIT: ...` arrives at 100% and means land the act in flight, then exit.
- A RESPAWN close is the sitting's last act, run through Bash. The command `agentik-session checkpoint --respawn --charter <file>` reads only the charter's `## Next act` section, and its first line must open on `RESPAWN` (otherwise it exits 2 and writes nothing). On success it checkpoints, writes `sessions/<session_id>/respawn.json`, and the sitting ends its turn. `--state <s>` hands the successor a checked state file. PostToolUse confirms the mark only for the main thread's own Bash call.
- The `respawn` key (`cap: 40`, `floor: 600`, `settle: 60`) holds that chain's guards and layers, like every session key does.
- `agentik session run` is the respawn chain: it reuses the same `claude` arguments at each start, under a fresh `--session-id`. Once a RESPAWN close is confirmed, and the turn has stood for `settle` seconds with no helper call open, `run` ends the sitting, waits 10 s, writes a restart line, and starts the next one. It never compacts, resumes, or restarts after a crash. A restart can be held back by the cap (restarts in any 24 h), the floor (a sitting's minimum age), or a STOP file (`respawn/STOP`, `respawn/<chain>/STOP`); `status` names which one. With no first prompt or `--model` given, `run` falls back to `run.prompt` or `run.model` (`null` means the profile's own).
- The spawn gate is the PreToolUse hook, and it works by posture: `off` stays silent; `signal` (the default) speaks but never blocks; `ask` asks before a spawn from wind-down onward; `deny` also refuses a spawn in the reserve.
- `agentik session status` prints the one-line meter. `agentik session report` reads the ledger (`<state>/ledger.jsonl`), one row per ended session (for a resumed one, its last row), written from the SessionEnd hook. `report --chains` prints a chain's restart and stop lines. `report --hooks` prints, per event, the count, p50, p95, and nonzero exits from `hooks.jsonl`, then `claude_md_bytes`. Only this plugin's hooks are measured.

## Priority and pacing

- Two session keys govern this: `session.priority` (S1 harm, S2 blocks the goal, S3 the build order, S4 the rest) and `session.pacing` (the wakeup rides the act's last tool call; a pending helper is the wake; a wait is stated as `WAITING <n>: <what>; <how to tell>; by <who>; est <zoned time|none>`, and stays STALLED at `waiting`; fill is off).
- SessionStart's line carries both in one block of at most 320 bytes. `agentik session rules` prints both in full, as resolved.
- Any layer can override them, field by field, but `set` cannot. A level's text is quoted because it holds ": ". No hook enforces either key.

## Sharing the resolved configuration

The configuration is layered, lowest first. It starts with the shipped profiles, then `~/.claude/agentik/profiles.yaml`, then the repo's `.claude/agentik/config.yaml` and the `config.local.yaml` beside it (gitignored), then the launch profile, then the session's overlay, and finally the invocation.

At SessionStart, the plugin writes the merged result to `${XDG_STATE_HOME:-~/.local/state}/agentik-session/sessions/<session_id>/resolved.json`, shaped `{"provider": {plugin, version, profile, resolved_at, inputs: [{path, sha256}]}, "<plugin>": {...}}`.

A dependent plugin takes `session_id` from hook stdin or `$CLAUDE_CODE_SESSION_ID`. It accepts the file only when `provider.version` is in its supported range, reads its own section, and never writes to it; with no file present, it runs alone. `agentik session config show --resolved` prints this session's file.

The sibling plugins, `decisions`, `respeak`, and `relay`, are optional. This plugin works with none of them and accepts any version of each. `agentik session doctor` notes any absent sibling and what it would add.

## The charter

Each sitting gets one file, `history/sittings/<date>-<n>.md` (the profile's `charter.dir`).

- `agentik session charter open "<goal>"` writes the charter file.
- `agentik session charter check <file>` exits 2, naming the failing part, or exits 1 when the charter is red.
- `agentik session charter close --exit "<text>"` appends the exit line taken from the meter.
- With `session.priority` on, `open` writes `- open by level: none yet` under Handover, listing open items by level, highest first.
- `check` and `close` warn on a missing line, or when a `WAITING` entry is misshapen or stuck at `waiting`.

The charter has six parts, and stays under 4,096 bytes: a title; a table (goal, budget, pin, window, agents); `## Done-ness`; `## Handover`; `## While waiting`, which holds `- none` or ready/owed lines (a wait next to an S1 to S3 item, or an owed line, reads red); and `## Next act`.

## Reading records

- `scripts/record FILE --sections` lists a markdown record's sections. `scripts/record FILE --section SPEC` prints the ones named: an index like `3`, a list like `3,5`, a range like `3-5`, or a heading prefix like `'§5'`.
- Past `--max-bytes` (8192) without `--force`, the command exits 3; its refusal names the subsections to ask for instead.

## The gate queue

Gates queue one per repo, under a load ceiling (RUNBOOK §5), and cut off at `gate.wall`.

- `gate run <repo> [--lock PATH]... -- <command>` prints `queued <id>`, then prints `est <m> min` on stderr, the median of the key's last 3 to 5 green runs, never under 3. An existing lock path, or a running gate's own lock, holds the job back.
- Wake comes from a background `gate wait <id>` call or the hook's line; successors then re-arm `## Gates`. The job exits 0 on success, 2 when there is no such id, or 1 on timeout. `gate wait <id> --strict` uses the job's own exit codes: 124 for the wall, 125 for a dead runner, 126 for a lock past it. Results keep a `head`.
- `gate land` reports red for a nested worktree, a branch behind main, or a bad merge file.

## The unattended loop

`agentik session unattended run <repo> [--rows a,b] [--until HH:MM] [--max-rows N] [--land PATH]` runs the rows of `relay/queue.yaml` in order, each row as a `claude -p` builder in its own worktree, and never beside a relay run.

- A `merge-on-green` row lands as one gate job, through `--land` or `<repo>/scripts/land`. A verdict other than the log's `ok` or `red <step>` reads as red, `gate-unrun`.
- The run exits 0 at the queue's end, at `--until`, or at `--max-rows`. It exits 3 on a limit, an auth error, or the run's `stop` file. `status` and `report` read its ledger.

## Design of record

- `design/overhaul-r1.md` holds the design of this version.
- `design/conventions.md` holds the conventions shared by the sibling plugins.
- `design/packets/` holds one packet per build row, each with its own acceptance lines.
- Each sitting's decisions live in the `## Handover` section of its charter, under `history/sittings/`.

## Tests

- `make test` runs the whole suite, with a fake `claude` on PATH, and spends no quota.
- For targeted runs, use `.venv/bin/python -m pytest -q tests/<file>.py`; `tests/test_readme.py` checks this README.
- `make check` is the gate. It runs test, lint, doclint, hygiene, and validate (`claude plugin validate`), then checks README freshness against `design/readme/rendered.sha256` (`readme: stale` exits 2). It is bounded: one run per tree (`.check.lock`), a 1800 s wall, and it holds off above a load of 4 x cores.
- `make readme` renders this README from `design/readme/source.md` through respeak's technical mode, and writes both sidecar lines. Edit the source file, never the README directly.

## Conventions shared with the sibling plugins

`session`, `decisions`, `respeak`, and `relay` each work alone, under shared conventions.

- `scripts/hygiene` (the public-hygiene scan) and `scripts/doclint` (the doc gate) stay byte-identical across the four repos.
- The README sidecar, `design/readme/rendered.sha256`, holds two `shasum -a 256` lines.
- The packet shape has six sections: a `verify` row, the gate line, and targeted acceptance lines.
- Siblings are named by plugin id only.

## Status

Status: version `v2.0.0-alpha.207`, rendered `2026-11-28`, `7036` tests in the suite.

## Credit

Two ideas started this project: reading the reset time out of Claude Code's statusline `rate_limits` payload, and lifting `session_id` from a headless run's JSON to emit a working `claude --resume` line. Both come from [claude-nextsession](https://github.com/pcx-wave/claude-nextsession) by pcx-wave (MIT). The implementation here is new.

## License

MIT
