# agentik-session

<img src="assets/icon.svg" alt="" width="56" align="left">

`session` is a Claude Code plugin. It gives each session a budget it can see: a meter over context and turns, a checkpoint at 80%, and a note of what is done and what is next.

Use it when a session runs long enough to lose its thread.

Install it in a terminal, then type the second line in a new Claude Code session:

```
claude plugin marketplace add agentik-dev/agentik-commons; claude plugin install session@agentik
/session:status
```

It needs Claude Code and the system's Python 3.9+ interpreter, and it refuses Claude Code's Workflow tool. It needs no clone and no package: it works alone.
It is part of [agentik](https://github.com/agentik-dev), which lists the suite's other tools and how to leave them.

## Why it exists

The plugin gives each session one named profile, a budget with a stop, and a written charter. Together they answer "how much may this session spend, and what happens when it runs out".

## Install

```bash
claude plugin marketplace add agentik-dev/agentik-commons
claude plugin install session@agentik
```

- The plugin carries its own code (`plugin/lib/claude_session/`) and runs it under `/usr/bin/python3`. Hooks never use PATH, so a session keeps the same version until it respawns.
- `/session:install-cli` gives the terminal a CLI. A fresh Mac's relay band needs this: the command freezes the plugin's `lib/` under `~/.local/share/agentik-session/<hash>/` and writes `~/.local/bin/agentik-session`, which runs with `-I` under `/usr/bin/python3`. From a clone, run `make install`; a dirty tree exits 2.
- Then run `agentik session doctor`. It checks the tool, the plugin and the hooks; notes any absent optional sibling; and lists the instruction files the repo's last session loaded. Exit code 2 names the failing check and its fix.
- To upgrade, run `claude plugin update session@agentik`. New sessions pick up the update immediately; sessions already running pick it up at their next respawn. A new session moves a launcher forward.
- At run time, the tool uses only Python's standard library.

## Commands and skills

Each command wraps one CLI verb.

| command | example | what it does |
|---|---|---|
| `/session:status` | `/session:status --json` | the session's meter: context, turns and zone |
| `/session:profile` | `/session:profile builder` | lists the profiles, or shows one profile resolved for this repo |
| `/session:set` | `/session:set posture ask` | changes one setting for this session |
| `/session:checkpoint` | `/session:checkpoint -m "act 2 landed" --commit a.md` | marks a point ready for handoff; `--commit` takes only the named paths |
| `/session:doctor` | `/session:doctor` | checks the setup |
| `/session:report` | `/session:report --since 2026-09-01` | the ledger: one row per ended session |
| `/session:gate` | `/session:gate --json` | the gate queue: what is running, what is queued, and the last five finished jobs |
| `/session:install-cli` | `/session:install-cli` | writes the terminal's launcher |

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

Hooks (`plugin/hooks/hooks.json`) include SessionStart; PreToolUse, which runs on every tool, gates `Agent|Task`, denies `Workflow`, and refuses writes to any file named in the checkout's, a folder's, or the user's gate list (where `*` matches one path segment); PostToolUse; PostToolUseFailure; PostToolBatch; UserPromptSubmit; Stop; SessionEnd; and PreCompact, which blocks an automatic compaction (a sitting restarts instead; `starter` allows it) but never blocks a typed `/compact`.

## Profiles

Profiles live in `plugin/lib/claude_session/profiles.yaml`. The `defaults` entry carries every field, and a profile names only what it changes from there. Each profile holds `tiers`: design fable, build opus, words, mend sonnet, and lookup haiku. `start` exports the build model as `CLAUDE_CODE_SUBAGENT_MODEL`.

| profile | for |
|---|---|
| `starter` | the default profile when nothing names one: the meter runs, but charter, priority, pacing and respawn are off |
| `frontier` | turns everything on for this seat, at full effort |
| `balanced` | Opus on the main thread, Sonnet for subagents |
| `local` | the seat runs the main thread; subagents run locally via `agentik-agents local` |
| `local-only` | runs the main thread and subagents on the local model, with posture `off` |
| `scratch` | a test project, with posture `off` and no charter required |
| `review` | read-only, limited to Read, Glob and Grep, with permission mode `plan` |
| `packets` | writes packets and designs; it never builds |
| `builder` | what the relay spawns, with posture `deny` |
| `orchestrator` | large, complex work, running Fable 5.1 on its 1M window |
| `orchestrator-opus` | small and medium orchestrated projects, running Opus 5.5 on its 1M window |

- `agentik session start <profile>` launches Claude Code with that profile, using flags only, never `settings.json`. `--max-turns N` sets `CLAUDE_SESSION_MAX_TURNS`, which caps the turn ceiling. `start` sets `CLAUDE_SESSION_DEPTH` to the parent's depth plus one. A nested `start` exits 2 unless you pass `--nested`.
- `agentik session set <knob> <value>` changes only this session. `set tier.<role> <model>` and `set cap <model>` (each takes `--until`) hold the session's tiers; `--save` writes a tier to a layer file; `posture` applies immediately. `set fill <reset|opus> [--until <zoned time>]` is the owner's word alone, for an orchestrator's 1M main thread, this session only, never past the week's reset. `run` hands the fill setting on. `set fill off` ends it from any seat.
- A session's profile sets its role. The SessionStart hook reads the name from `CLAUDE_SESSION_PROFILE`; failing that, from `session.profile` in `config.local.yaml`; failing that, from `config.yaml`; failing that, from the user's `defaults.profile`; failing that, `starter`. Naming `frontier` there takes on the sitting discipline. A helper (`CLAUDE_SESSION_HELPER=1`) inherits that variable but resolves as `builder`.
- Claude Code's measured window (`context.window`) decides this: a model change moves the window, the ceilings, and the context percentage at its next measurement. Before the first measurement, the `models:` table in `profiles.yaml` decides: fable and mythos get 1M; a bare `opus` gets 200k, or 1M when written `opus[1m]`; sonnet and haiku get 200k. Opus falls back through the SessionStart payload's `model`, then the profile's, then `ANTHROPIC_MODEL`, then the settings'.
- The role decides the ceilings: `ceilings` governs a 200k window, `ceilings_1m` governs 1M. Every role gets 400 turns on both windows, with 180000 context tokens on the 200k window and 400000 on 1M, except `builder`, which keeps 180000 on both.
- Precedence runs in this order: a user or project layer that sets `ceilings` (both windows) or `ceilings_1m` (1M) wins, field by field; then the role's ceilings for the resolved window; then the shipped defaults; the turn cap (`CLAUDE_SESSION_MAX_TURNS`) applies last.

To start an orchestrator session, quote `opus[1m]`, since zsh reads brackets as a glob:

```sh
CLAUDE_SESSION_PROFILE=orchestrator claude --model fable
CLAUDE_SESSION_PROFILE=orchestrator-opus claude --model 'opus[1m]'
```

A repo that always orchestrates names it in `.claude/agentik/config.local.yaml`: `session: {profile: orchestrator-opus}`.

## Budget

- After each tool call, the PostToolUse hook reads the transcript's new lines, writes `meter.json` (the used share of the context and turns ceilings), re-picks the window after checking the engine first, and records `window_source` and `limits_source`.
- Zones are set by whichever share (context or turns) is larger: clear from 0%, notice at 80%, wind-down at 90%, reserve at 92%, exhausted at 100%.
- `CHECKPOINT: ...` appears at the profile's `checkpoint_at` (80%), then every tenth tool after that: bring the charter current, commit, and run `agentik session checkpoint`. Under `agentik session run`, a burst's `ALL IN` past `burst.line` (50% of context) triggers it too.
- `EXIT: ...` appears at 100%: land the act in flight, then exit.
- A RESPAWN close is the sitting's last act, run by Bash: `agentik-session checkpoint --respawn --charter <file>` reads only the charter's `## Next act` section, whose first line must open with `RESPAWN` (otherwise it exits 2 with no write). It checkpoints, writes `sessions/<session_id>/respawn.json`, and then ends the turn. `--state <s>` hands the successor a checked state file. PostToolUse confirms the mark only for the main thread's own Bash.
- `respawn` (`cap: 40`, `floor: 600`, `settle: 60`) holds a chain's guards, and it layers like any other session key.
- `agentik session run` is the respawn chain: it repeats the same `claude` arguments at each start, with a fresh `--session-id`. Once a RESPAWN is confirmed and the turn has stood for `settle` seconds with no helper call open, it ends the sitting, waits 10 s, and starts the next one; it never compacts, resumes, or restarts a crash. A restart is held back by the cap (restarts in any 24 h), the floor (a sitting's minimum age), or a STOP file (`respawn/STOP`, `respawn/<chain>/STOP`); `status` names which one. With no first prompt or `--model` given, it adds `run.prompt` or `run.model` (`null` means the profile's). `--profile NAME` names its profile. Under `starter`, a bare `run` prints the lines that turn the loop on (`agentik session setup`), then exits 2. An unsent prompt (`draft.json`) holds the end; a successor restores it.
- The spawn gate (the PreToolUse hook) behaves by posture: `off` stays silent; `signal` (the default) speaks but never blocks; `ask` asks first starting at wind-down; `deny` also refuses a spawn in the reserve zone.
- `agentik session status` prints the one-line meter. `agentik session report` reads the SessionEnd hook's ledger, `<state>/ledger.jsonl`, one row per ended session (if the session resumed, its last row). `report --chains` prints a chain's restart and stop lines. `report --hooks` prints only this plugin's hooks: per-event count, p50, p95, and nonzero exits from `hooks.jsonl`, then `claude_md_bytes`.

## Priority and pacing

- Two session keys: `session.priority` (S1 harm, S2 blocks the goal, S3 the build order, S4 the rest) and `session.pacing` (the wakeup follows the act's last tool call; a pending helper counts as the wake; a wait is reported as `WAITING <n>: <what>; <how to tell>; by <who>; est <zoned time|none>`, and shows STALLED at `waiting`; fill is off).
- SessionStart's line carries both in one block of at most 320 bytes. `agentik session rules` prints both in full, as resolved.
- Any layer overrides them, field by field, but `set` does not. A level's text appears in quotes, since it holds ": ". Neither is enforced by any hook.

## Sharing the resolved configuration

The configuration layers from lowest to highest: the shipped profiles; `~/.claude/agentik/profiles.yaml`; the repo's `.claude/agentik/config.yaml`, then `config.local.yaml` beside it (gitignored); the launch profile; the session's overlay; and the invocation.

At SessionStart, the plugin writes the result to `${XDG_STATE_HOME:-~/.local/state}/agentik-session/sessions/<session_id>/resolved.json`, shaped `{"provider": {plugin, version, profile, resolved_at, inputs: [{path, sha256}]}, "<plugin>": {...}}`.

A dependent plugin reads `session_id` from hook stdin or `$CLAUDE_CODE_SESSION_ID`, accepts the file only when `provider.version` falls in its supported range, reads its own section, and never writes it. With no file present, it runs alone. `agentik session config show --resolved` prints this session's file.

The sibling plugins, `decisions`, `respeak`, and `relay`, are optional. This plugin works with none of them and accepts any version of each. `agentik session doctor` notes when one is absent and names what it would add.

## The charter

Each sitting gets one file, `history/sittings/<date>-<n>.md` (the profile's `charter.dir`).

- `agentik session charter open "<goal>"` writes it.
- `agentik session charter check <file>` exits 2, naming the failing part; it exits 1 on a red.
- `agentik session charter close --exit "<text>"` appends the exit line from the meter.
- With `session.priority` on, `open` writes `- open by level: none yet` under Handover, which lists open items by level, highest first.
- `check` and `close` warn on a missing line, or on a `WAITING` line that is misshapen or stuck at `waiting`.

It has six parts, under 4,096 bytes: a title; a table (goal, budget, pin, window, agents); `## Done-ness`; `## Handover`; `## While waiting`, which holds `- none` or ready/owed lines (a wait beside an S1 to S3 item, or an owed line, is red); and `## Next act`.

## Reading records

- `scripts/record FILE --sections` lists a markdown record's sections. `scripts/record FILE --section SPEC` prints the named ones: an index like `3`, a list like `3,5`, a range like `3-5`, or a heading prefix like `'§5'`.
- It exits 3 past `--max-bytes` (8192) without `--force`; the refusal names the subsections to ask for instead.

## The gate queue

Gates queue one per repo, under a load ceiling (RUNBOOK §5), cut at `gate.wall`.

- `gate run <repo> [--lock PATH]... -- <command>` prints `queued <id>`, then prints `est <m> min` on stderr (the median of the key's last 3 to 5 greens; none under 3). An existing lock path, or a running gate's own lock, holds it back.
- Wake on a background `gate wait <id>` or on the hook's line; successors re-arm `## Gates`. It exits 0 on success, 2 when there is no such id, or 1 on timeout. `gate wait <id> --strict` reports the job's own exit: 124 for the wall, 125 for a dead runner, 126 for a lock past it. Results keep `head`.
- `gate land` turns red on a nested worktree, a branch behind main, or a bad merge file.

## The unattended loop

`agentik session unattended run <repo> [--rows a,b] [--until HH:MM] [--max-rows N] [--land PATH]` runs `relay/queue.yaml`'s rows in order, each as a `claude -p` builder in its own worktree, never alongside a relay run.

- A `merge-on-green` row lands as one gate job, through `--land` or `<repo>/scripts/land`. Any verdict other than the log's `ok` or `red <step>` reads red `gate-unrun`.
- It exits 0 at the queue's end, at `--until`, or at `--max-rows`; it exits 3 on a limit, an auth error, or the run's `stop` file. `status` and `report` read its ledger.

## Design of record

- `design/overhaul-r1.md`: the design of this version.
- `design/conventions.md`: the conventions shared by the sibling plugins.
- `design/packets/`: one packet per build row, each with its acceptance lines.
- Each sitting's decisions live in the `## Handover` section of its charter, under `history/sittings/`.

## Tests

- `make test` runs the whole suite, with a fake `claude` on PATH and spends no quota.
- For targeted runs, use `.venv/bin/python -m pytest -q tests/<file>.py`; `tests/test_readme.py` checks this README.
- `make check` is the gate: it runs test, lint, doclint, hygiene, and validate (`claude plugin validate`), then checks README freshness against `design/readme/rendered.sha256` (a stale README, `readme: stale`, exits 2). It is bounded: one run per tree (`.check.lock`), a 1800 s wall, and it holds off above a load of 4x cores.
- `make readme` renders this README from `design/readme/source.md` through respeak's technical mode, and writes both sidecar lines. Edit the source file, never the README directly.

## Conventions shared with the sibling plugins

`session`, `decisions`, `respeak`, and `relay` each work alone, under shared conventions.

- `scripts/hygiene` (the public-hygiene scan) and `scripts/doclint` (the doc gate) stay byte-identical across the four repos.
- The README sidecar is `design/readme/rendered.sha256`, holding two `shasum -a 256` lines.
- The packet shape has six sections: a `verify` row, the gate line, and targeted acceptance lines.
- Siblings are named only by their plugin id.

## Status

Status: version `v2.0.0-alpha.277`, rendered `2026-12-03`, `9385` tests in the suite.

## Credit

The two ideas this started from come from [claude-nextsession](https://github.com/pcx-wave/claude-nextsession) by pcx-wave (MIT): reading the reset time out of Claude Code's statusline `rate_limits` payload, and lifting `session_id` from a headless run's JSON to emit a working `claude --resume` line. The implementation here is new.

## License

MIT
