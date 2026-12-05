# agentik-session

<img src="assets/icon.svg" alt="" width="56" align="left">

`session` is a Claude Code plugin. It gives each session a budget it can see: a meter over context and turns, a checkpoint at 80%, and a note of what is done and what is next.

Use it when a session runs long enough to lose its thread.

Install it in a terminal, then type the second line in a new Claude Code session:

```
claude plugin marketplace add agentik-dev/agentik-commons; claude plugin install session@agentik
/session:status
```

It needs Claude Code and the system's Python 3.9+. It refuses Claude Code's Workflow tool. It needs no clone and no package: it works alone.
This plugin is part of [agentik](https://github.com/agentik-dev), which covers the other tools and how to leave them.

## Why it exists

The plugin gives each session one named profile, a budget with a stop, and a written charter. Together, they answer "how much may this session spend, and what happens when it runs out".

## Install

```bash
claude plugin marketplace add agentik-dev/agentik-commons
claude plugin install session@agentik
```

- The plugin includes its own code (`plugin/lib/claude_session/`) and runs it under `/usr/bin/python3`. Hooks never use PATH, so a session keeps the same version until it respawns.
- `/session:install-cli` gives the terminal a CLI, which a fresh Mac's relay band needs. It freezes the plugin's `lib/` under `~/.local/share/agentik-session/<hash>/` and writes `~/.local/bin/agentik-session`, run with `-I` under `/usr/bin/python3`. From a clone, run `make install`; a dirty tree exits 2.
- Then run `agentik session doctor`. It checks the tool, plugin, and hooks, notes an absent optional sibling, and lists the instruction files a repo's last session loaded. Exit 2 names the failing check and its remedy.
- To upgrade, run `claude plugin update session@agentik`. New sessions pick it up right away; sessions already running pick it up at their respawn. A new session moves a launcher forward.
- At run time, the tool uses only Python's standard library.

## Commands and skills

Each command wraps one CLI verb.

| command | example | what it does |
|---|---|---|
| `/session:status` | `/session:status --json` | Shows this session's meter: context, turns, zone. |
| `/session:profile` | `/session:profile builder` | Lists the profiles, or shows one profile resolved for this repo. |
| `/session:set` | `/session:set posture ask` | Changes one setting for this session. |
| `/session:checkpoint` | `/session:checkpoint -m "act 2 landed" --commit a.md` | Marks a handoff-ready point; `--commit` takes only the named paths. |
| `/session:doctor` | `/session:doctor` | Checks the setup. |
| `/session:report` | `/session:report --since 2026-09-01` | Shows the ledger: one row per ended session. |
| `/session:gate` | `/session:gate --json` | Shows the gate queue: running, queued, the last five done. |
| `/session:install-cli` | `/session:install-cli` | Writes the terminal's launcher. |

Skills:

- `session` covers profiles, session-only settings, the budget (the meter, the zones, CHECKPOINT and EXIT), the charter, and the priority and pacing rules.
- `read`, invoked as `/session:read <file> [SPEC]`, reads a markdown record by sections. It never reads a whole record. Example: `/session:read design/overhaul-r1.md '§5'`.
- `unattended`, invoked as `/session:unattended [report]`, shows the newest run's status or report. It never starts a run.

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

Hooks (`plugin/hooks/hooks.json`) cover SessionStart, PreToolUse on every tool, PostToolUse, PostToolUseFailure, PostToolBatch, UserPromptSubmit, Stop, SessionEnd, and PreCompact. PreToolUse gates `Agent|Task`, denies `Workflow`, and refuses writes to files that the checkout's, a folder's, or the user's gate list names, including a `*` in one path segment. PreCompact blocks an automatic compaction; a sitting restarts instead, except that `starter` allows it. PreCompact never blocks a typed `/compact`.

## Profiles

Profiles ship in `plugin/lib/claude_session/profiles.yaml`. The `defaults` entry includes every field; a profile names only what it changes. Each profile holds `tiers`: design fable, build opus, words, mend sonnet, lookup haiku. `start` exports build as `CLAUDE_CODE_SUBAGENT_MODEL`.

| profile | for |
|---|---|
| `starter` | the default profile when none is named: the meter is on; charter, priority, pacing, and respawn are off |
| `frontier` | full effort, everything on the seat |
| `balanced` | Opus for the main thread, Sonnet for subagents |
| `local` | the seat model for the main thread, local subagents via `agentik-agents local` |
| `local-only` | the local model for both the main thread and subagents; posture `off` |
| `scratch` | a test project; posture `off`, no charter required |
| `review` | read-only: Read, Glob, Grep; permission mode `plan` |
| `packets` | writes packets and designs only, never builds |
| `builder` | the profile the relay spawns; posture `deny` |
| `orchestrator` | large, complex work, using Fable 5.1 on its 1M window |
| `orchestrator-opus` | small and medium orchestrated projects, using Opus 5.5 on its 1M window |

- `agentik session start <profile>` launches Claude Code with that profile, using flags, never `settings.json`. `--max-turns N` sets `CLAUDE_SESSION_MAX_TURNS`, which caps the turn ceiling. `start` sets `CLAUDE_SESSION_DEPTH` to the parent's depth plus one. A nested `start` exits 2 without `--nested`.
- `agentik session set <knob> <value>` changes this session only; a launch-time knob prints its in-session form where it has one. `set tier.<role> <model>` and `set cap <model>` (each with `--until`) hold the session's tiers. `--save` writes a tier to a layer file; `posture` applies at once. `set fill <reset|opus> [--until <zoned time>]` is the owner's word alone: it fills an orchestrator's 1M main thread for this session, never past the week's reset. `run` hands it on; `set fill off` ends it from any seat.
- A session's profile is its role. SessionStart takes the name from `CLAUDE_SESSION_PROFILE` (or `CLAUDE_SESSION_CONFIG`, set by `start`). Failing that, it reads `session.profile`, first in `config.local.yaml`, then in `config.yaml`, then the user's `defaults.profile`, else `starter`. Naming `frontier` takes on the sitting discipline. A helper (`CLAUDE_SESSION_HELPER=1`) inherits the profile but resolves as `builder`.
- Claude Code's measured window (`context.window`) decides the limits: a model change moves window, ceilings, and ctx % at its next measure. Before the first measure, `profiles.yaml`'s `models:` table decides: fable and mythos get 1M; a bare `opus` gets 200k, or 1M as `opus[1m]`; sonnet and haiku get 200k.
- The role decides the ceilings: `ceilings` on a 200k window, `ceilings_1m` on 1M. Every role gets 400 turns, and 180000 context tokens on 200k, 400000 on 1M; `builder` keeps 180000 on both.
- Precedence runs field by field: a user or project layer's `ceilings` (both windows) or `ceilings_1m` (1M) wins first, then the role's, then the shipped defaults, then the turn cap (`CLAUDE_SESSION_MAX_TURNS`) last.

Start an orchestrator session like this (quote `opus[1m]`, since zsh reads brackets as a glob):

```sh
CLAUDE_SESSION_PROFILE=orchestrator claude --model fable
CLAUDE_SESSION_PROFILE=orchestrator-opus claude --model 'opus[1m]'
```

A repo that always orchestrates names it in `.claude/agentik/config.local.yaml`: `session: {profile: orchestrator-opus}`.

House rules: by default, the plugin denies `Workflow` and denies a helper above its session's model family. `house_rules: off` under `defaults:` in the user file turns both off, except under a profile that states `house_rules: keep`, as the suite's own six do. `agentik session rules` says which holds.

## Budget

- After each tool call, PostToolUse reads the transcript's new lines, writes `meter.json` (the used share of each ceiling), re-picks the window, checking the engine first, and records `window_source` and `limits_source`.
- Zones run by the larger share: clear from 0%, notice 80%, wind-down 90%, reserve 92%, exhausted 100%.
- `CHECKPOINT: ...` fires at the profile's `checkpoint_at` (80%), then every tenth tool: bring the charter current, commit, run `agentik session checkpoint`. Under `agentik session run`, a burst's `ALL IN` past `burst.line` (50% of context) triggers it too.
- `EXIT: ...` fires at 100%: land the act in flight, exit.
- A RESPAWN close is the sitting's last act, by Bash: `agentik-session checkpoint --respawn --charter <file>` reads only its `## Next act`, whose first line must open on `RESPAWN` (otherwise it exits 2 and writes nothing). It checkpoints, writes `sessions/<session_id>/respawn.json`, then ends the turn. `--state <s>` hands the successor a checked state file. PostToolUse confirms the mark only for the main thread's own Bash.
- `respawn` (`cap: 40`, `floor: 600`, `settle: 60`) holds a chain's guards and layers like any session key.
- `agentik session run` is the respawn chain: the same `claude` arguments each start, a fresh `--session-id`. After a confirmed RESPAWN, once `settle` idle seconds pass with no helper open, it ends the sitting, waits 10 s, starts the next. It never compacts, resumes, or restarts a crash. The cap (restarts per 24 h), floor (a sitting's least age), or a STOP file (`respawn/[<chain>/]STOP`) holds a restart; `status` names it. Each stop prints a restart line, except on a hangup. With no first prompt or `--model` given, it adds `run.prompt` (none if no agentik setup here: `history/sittings/` in a git repo or records) or `run.model` (`null`: the profile's). `--profile NAME` names its profile. Under `starter`, a bare `run` points to `agentik session setup`, exit 2. An unsent prompt (`draft.json`) holds the end; a successor restores it.
- The spawn gate (PreToolUse hook) behaves by posture: `off` is silent; `signal` (default) speaks, never blocks; `ask` asks first from wind-down on; `deny` also refuses a spawn in the reserve.
- `agentik session status` prints the one-line meter. `report` reads the SessionEnd ledger, `<state>/ledger.jsonl`, a row per ended session (if resumed, its last). `report --chains` prints a chain's restart and stop lines. `report --hooks` covers this plugin's hooks alone, per event: count, p50, p95, nonzero exits (`hooks.jsonl`), then `claude_md_bytes`.

## Priority and pacing

- Two session keys: `session.priority` (S1 harm, S2 blocks the goal, S3 the build order, S4 the rest) and `session.pacing` (the wakeup happens at the act's last tool call; a pending helper is also the wake; a wait says `WAITING <n>: <what>; <how to tell>; by <who>; est <zoned time|none>`, STALLED at `waiting`; fill off).
- SessionStart's line includes both in one block of at most 320 bytes. `agentik session rules` prints both in full, as resolved.
- Any layer can override them, field by field; `set` cannot. A level's text is quoted, since it holds ": ". No hook enforces either.

## Sharing the resolved configuration

The configuration layers from lowest to highest: the shipped profiles; `~/.claude/agentik/profiles.yaml`; the repo's `.claude/agentik/config.yaml`, then `config.local.yaml` beside it (gitignored); the launch profile; the session's overlay; the invocation.

At SessionStart the plugin writes the result to `${XDG_STATE_HOME:-~/.local/state}/agentik-session/sessions/<session_id>/resolved.json`, shaped `{"provider": {plugin, version, profile, resolved_at, inputs: [{path, sha256}]}, "<plugin>": {...}}`.

A dependent plugin takes `session_id` from hook stdin or `$CLAUDE_CODE_SESSION_ID`, accepts the file only if `provider.version` is in range, reads its own section, and never writes it. With no file present, it runs alone. `agentik session config show --resolved` prints this session's file.

The sibling plugins, `decisions`, `respeak` and `relay`, are optional: this plugin needs none and accepts any version of each; `agentik session doctor` notes an absent one and what it adds.


## The charter

There is one file per sitting, `history/sittings/<date>-<n>.md` (the profile's `charter.dir`).

- `agentik session charter open "<goal>"` writes it.
- `agentik session charter check <file>` exits 2 naming the failing part, 1 on the red.
- `agentik session charter close --exit "<text>"` appends the exit line from the meter.
- With `session.priority` on, `open` writes `- open by level: none yet` under Handover: open items by level, highest first.
- `check` and `close` warn on a missing line, or a `WAITING` line that is misshapen or stuck at `waiting`.

The charter has six parts, under 4,096 bytes: title; table (goal, budget, pin, window, agents); `## Done-ness`; `## Handover`; `## While waiting`, holding `- none` or ready/owed lines (a wait beside an S1 to S3 item, or an owed line, is red); `## Next act`.

## Reading records

- `scripts/record FILE --sections` lists a record's sections. `scripts/record FILE --section SPEC` prints the named ones: an index `3`, a list `3,5`, a range `3-5`, or a heading prefix `'§5'`.
- It exits 3 past `--max-bytes` (8192) without `--force`; the refusal names the subsections to ask for instead.

## The gate queue

Gates queue one per repo, under a load ceiling (RUNBOOK §5), cut at `gate.wall`.

- `gate run <repo> [--lock PATH]... -- <command>` prints `queued <id>`, then prints `est <m> min` on stderr (the key's last 3 to 5 greens' median; none under 3). An existing lock path, or a running gate's, holds it.
- Wake on a background `gate wait <id>` or the hook's line; successors re-arm `## Gates`. It exits 0, 2 no such id, 1 timeout; `gate wait <id> --strict` exits with the job's own code: 124 the wall, 125 a dead runner, 126 a lock past it. Results keep `head`.
- `gate land` marks red a nested worktree, a branch behind main, a bad merge file.

## The unattended loop

`agentik session unattended run <repo> [--rows a,b] [--until HH:MM] [--max-rows N] [--land PATH]` runs `relay/queue.yaml`'s rows in order, a `claude -p` builder each in its worktree, never beside a relay run.

- A `merge-on-green` row lands as one gate job through `--land` or `<repo>/scripts/land`; a verdict other than the log's `ok` or `red <step>` reads red `gate-unrun`.
- It exits 0 at the queue's end, `--until` or `--max-rows`; 3 on a limit, an auth error, or the run's `stop` file; `status` and `report` read its ledger.

## Design of record

- `design/overhaul-r1.md`: the design of this version.
- `design/conventions.md`: the conventions shared by the sibling plugins.
- `design/packets/`: one packet per build row, each with its acceptance lines.
- Each sitting's decisions: the `## Handover` of its charter under `history/sittings/`.

## Tests

- `make test` runs the whole suite, with a fake `claude` on PATH, spending no quota.
- Targeted lines: `.venv/bin/python -m pytest -q tests/<file>.py`; `tests/test_readme.py` checks this README.
- `make check` is the gate: test, lint, doclint, hygiene, validate (`claude plugin validate`), then README freshness against `design/readme/rendered.sha256` (`readme: stale` is exit 2).
- `make readme` renders this README from `design/readme/source.md` through respeak's technical mode and writes both sidecar lines. Edit the source, never the README.

## Conventions shared with the sibling plugins

`session`, `decisions`, `respeak` and `relay` each work alone, under shared conventions.

- `scripts/hygiene` (the public-hygiene scan) and `scripts/doclint` (the doc gate) are byte-identical across the four repos.
- The README sidecar, `design/readme/rendered.sha256`, holds two `shasum -a 256` lines.
- Siblings are named by plugin id only.

## Status

Status: version `v2.0.0-alpha.284`, rendered `2026-12-04`, `9493` tests in the suite.

## Credit

This plugin started from two ideas: reading the reset time out of Claude Code's statusline `rate_limits` payload, and lifting `session_id` from a headless run's JSON to emit a working `claude --resume` line. Both ideas come from [claude-nextsession](https://github.com/pcx-wave/claude-nextsession) by pcx-wave (MIT). The implementation here is new.

## License

MIT
