# agentik-session

<img src="assets/icon.svg" alt="" width="56" align="left">

`session` is a Claude Code plugin. It gives each session a visible budget: a meter that tracks context and turns, a checkpoint at 80%, and a note of what is done and what comes next.

Use it when a session runs long enough to lose track of what it is doing.

Install it in a terminal, then type the second line in a new Claude Code session:

```
claude plugin marketplace add agentik-dev/agentik-commons; claude plugin install session@agentik
/session:status
```

It requires Claude Code and the system's Python 3.9+. It refuses Claude Code's Workflow tool. It needs no clone and no package: it works on its own.
It belongs to [agentik](https://github.com/agentik-dev), which covers the other tools and how to leave.

## Why it exists

Each session gets a named profile, a budget with a stop point, and a written charter that states what it may spend and what happens when it runs out.

## Install

- The plugin bundles its own code (`plugin/lib/claude_session/`) and runs it under `/usr/bin/python3`. Hooks never use PATH, so a session keeps its version until it respawns.
- `/session:install-cli` gives the terminal the CLI that a fresh Mac's relay band needs. It freezes the plugin's `lib/` under `~/.local/share/agentik-session/<hash>/` and writes `~/.local/bin/agentik-session`, which runs with `-I` under `/usr/bin/python3`. From a clone, run `make install`; a dirty tree exits 2.
- Then `agentik session doctor` checks the tool, the plugin, and the hooks. It notes any absent optional sibling and lists the instruction files that a repo's last session loaded. Exit 2 names the failing check and the remedy.
- To upgrade, run `claude plugin update session@agentik`. New sessions pick it up at once; running sessions pick it up at their next respawn. A new session moves a launcher forward.
- At run time, the tool depends only on Python's standard library.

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

- `session` covers profiles, session-only settings, the budget (the meter, the zones, CHECKPOINT and EXIT), the charter, and the priority and pacing rules.
- `read` (`/session:read <file> [SPEC]`) reads a markdown record by sections, never the whole file: `/session:read design/overhaul-r1.md '§5'`.
- `unattended` (`/session:unattended [report]`) shows the newest run's status or report; it never starts a run.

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

Hooks (`plugin/hooks/hooks.json`) include SessionStart, PreToolUse on every tool, PostToolUse, PostToolUseFailure, PostToolBatch, UserPromptSubmit, Stop, SessionEnd, and PreCompact. PreToolUse gates `Agent|Task`, denies `Workflow`, and refuses writes to files that the checkout's, a folder's, or the user's gate list names, with `*` matching one path segment; `agentik session guard` reports which guards hold, what arms each one, and what each refused in this session. PreCompact blocks an automatic compaction (a sitting restarts instead; `starter` allows it) but never blocks a typed `/compact`.

## Profiles

Profiles ship in `plugin/lib/claude_session/profiles.yaml`. `defaults` carries every field; a profile carries only the fields it changes. Each profile holds `tiers`: design fable, build opus, words, mend sonnet, lookup haiku. `start` exports build as `CLAUDE_CODE_SUBAGENT_MODEL`.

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

- `agentik session start <profile>` launches Claude Code with that profile using flags, never `settings.json`. `--max-turns N` sets `CLAUDE_SESSION_MAX_TURNS`, which caps the turn ceiling. At a terminal on the seat lane, outside any session, `start` runs under the launcher the same way `run` does, so a RESPAWN close restarts the sitting with `run.prompt`, never the first prompt. With `--no-launcher`, or where no launcher can hold it, it sets `CLAUDE_SESSION_DEPTH` to the parent's depth plus one. A `start` nested inside such a start exits 2 unless it passes `--nested`.
- `agentik session set <knob> <value>` changes only this session; a launch-time knob also prints its in-session form, if one exists. `set tier.<role> <model>` and `set cap <model>` (each takes `--until`) hold the tiers. `--save` writes a tier to a layer file. `posture` applies immediately. `set fill <reset|opus> [--until <zoned time>]` is the owner's word alone: it gives an orchestrator's 1M main thread this session, never past the week's reset; `run` hands it on to the next session. `set fill off` ends it from any seat.
- A session's profile is its role. SessionStart reads the profile from `CLAUDE_SESSION_PROFILE` (or `CLAUDE_SESSION_CONFIG`, set by `start`); if neither is set, it reads `session.profile` from `config.local.yaml`, then from `config.yaml`, then from the user's `defaults.profile`, and otherwise defaults to `starter`. Naming `frontier` takes on the sitting discipline. A helper (`CLAUDE_SESSION_HELPER=1`) inherits the profile but resolves as `builder`.
- The measured window (`context.window`) decides this: a model change updates the window, the ceilings, and the context percentage at its next measurement. Before that first measurement, `profiles.yaml`'s `models:` table decides instead: fable and mythos get 1M; a bare `opus` gets 200k, or 1M when written as `opus[1m]`; sonnet and haiku get 200k.
- The role decides the ceilings: `ceilings` applies on the 200k window, `ceilings_1m` on the 1M window. Every role gets 400 turns and 180000 context tokens on the 200k window, and 400000 context tokens on the 1M window; `builder` keeps 180000 on both.
- Precedence order: a user or project layer's `ceilings` (for both windows) or `ceilings_1m` (for the 1M window) wins first, field by field; then the role's own ceilings; then the shipped defaults; the turn cap (`CLAUDE_SESSION_MAX_TURNS`) applies last.

An orchestrator session (quote `opus[1m]`, since zsh expands brackets as globs):

```sh
CLAUDE_SESSION_PROFILE=orchestrator claude --model fable
CLAUDE_SESSION_PROFILE=orchestrator-opus claude --model 'opus[1m]'
```

A repo that always orchestrates sets this in `.claude/agentik/config.local.yaml`: `session: {profile: orchestrator-opus}`.

By default, the plugin denies `Workflow` and denies a helper that runs above its session's model family. `house_rules: off` under the user file's `defaults:` turns both off, except under a profile that states `house_rules: keep`, as the suite's six profiles do. `agentik session rules` reports which setting holds.

## Budget

- After each tool call, PostToolUse reads the transcript's new lines, writes `meter.json` (each ceiling's used share), re-picks the window (the engine's choice first), and records `window_source` and `limits_source`.
- Zones follow the larger of the two shares: clear from 0%, notice at 80%, wind-down at 90%, reserve at 92%, exhausted at 100%.
- `CHECKPOINT: ...` fires at the profile's `checkpoint_at` (80%), then every tenth tool call: bring the charter current, commit, and run `agentik session checkpoint`. Under `agentik session run`, a burst's `ALL IN` past `burst.line` (50% of context) also triggers it.
- `EXIT: ...` fires at 100%: land the act in flight, then exit.
- A RESPAWN close is the sitting's last act, run by Bash: `agentik-session checkpoint --respawn --charter <file>` reads only its `## Next act` section, which must open on `RESPAWN` (otherwise it exits 2 and writes nothing). It checkpoints, writes `sessions/<session_id>/respawn.json`, and then ends the turn. `--state <s>` hands the successor a checked state file. PostToolUse confirms the mark only for the main thread's own Bash.
- `respawn` (`cap: 40`, `floor: 600`, `settle: 60`) follows a chain's guards and layers like any other session key.
- `agentik session run` is the respawn chain: each start uses the same `claude` arguments and a fresh `--session-id`. After a confirmed RESPAWN and `settle` idle seconds with no helper open, it ends the sitting, waits 10 s, and starts the next session; it never compacts, resumes, or does a crash restart. The cap (restarts per 24 h), the floor (a sitting's least age), or a STOP file (`respawn/[<chain>/]STOP`) can hold back a restart; `status` names which one applies. Every stop except a hangup prints a restart line. With no first prompt or `--model` given, it adds `run.prompt` (none without an agentik setup: `history/sittings/` in a git repo, or records) or `run.model` (`null` uses the profile's model). `--profile NAME` names its profile. Under `starter`, a bare `run` points to `agentik session setup` and exits 2. An unsent prompt (`draft.json`) holds the end; a successor restores it.
- The spawn gate (a PreToolUse hook) acts by posture: `off` stays silent; `signal` (the default) speaks but never blocks; `ask` asks first starting at wind-down; `deny` also refuses a spawn in the reserve zone.
- `agentik session status` prints the one-line meter. `report` reads the SessionEnd ledger, `<state>/ledger.jsonl`, with one row per ended session (its last row, if resumed); `--chains` prints a chain's restart and stop lines. `report --hooks` prints only this plugin's hooks, per event: count, p50, p95, and nonzero exits (`hooks.jsonl`), then `claude_md_bytes`.

## Priority and pacing

- There are two session keys. `session.priority` ranks S1 harm, S2 blocks the goal, S3 the build order, and S4 the rest. `session.pacing` governs timing: the wakeup rides the act's last tool call; a pending helper counts as the wake; a wait is stated as `WAITING <n>: <what>; <how to tell>; by <who>; est <zoned time|none>`, and becomes `STALLED` at `waiting`; fill is off.
- SessionStart's line carries both in one block of at most 320 bytes. `agentik session rules` prints both in full, as resolved.
- Any layer can override them, field by field; `set` does not. A level's text appears in quotes because it contains ": ". No hook enforces either rule.

## Sharing the resolved configuration

The layers apply lowest first: the shipped profiles, `~/.claude/agentik/profiles.yaml`, the repo's `.claude/agentik/config.yaml`, then `config.local.yaml` beside it (gitignored), the launch profile, the session's overlay, and the invocation.

SessionStart writes the result to `${XDG_STATE_HOME:-~/.local/state}/agentik-session/sessions/<session_id>/resolved.json`, shaped `{"provider": {plugin, version, profile, resolved_at, inputs: [{path, sha256}]}, "<plugin>": {...}}`.

A dependent plugin takes `session_id` from hook stdin or `$CLAUDE_CODE_SESSION_ID`. It accepts the file only when `provider.version` falls in its supported range, reads only its own section, never writes it, and runs on its own when no file exists. `agentik session config show --resolved` prints this session's file.

The sibling plugins `decisions`, `respeak`, and `relay` are optional. This plugin needs none of them and accepts any version of each. `agentik session doctor` notes when one is absent and what it would add.

## The charter

Each sitting gets one file, `history/sittings/<date>-<n>.md` (the profile's `charter.dir`).

- `agentik session charter open "<goal>"` writes it.
- `agentik session charter check <file>` exits 2 and names the failing part, or exits 1 on a red result.
- `agentik session charter close --exit "<text>"` appends the meter's exit line.
- With `session.priority` on, `open` writes `- open by level: none yet` under Handover, listing open items by level, highest first.
- `check` and `close` warn about a missing line, or about a `WAITING` entry that is malformed or stuck at `waiting`.

The charter has six parts, all under 4,096 bytes: a title; a table (goal, budget, pin, window, agents); `## Done-ness`; `## Handover`; `## While waiting`, which holds `- none` or ready/owed lines (a wait next to an S1 to S3 item, or an owed line, is red); and `## Next act`.

## Reading records

- `scripts/record FILE --sections` lists a record's sections. `--section SPEC` prints the named ones: an index like `3`, a list like `3,5`, a range like `3-5`, or a heading prefix like `'§5'`.
- It exits 3 past `--max-bytes` (8192) without `--force`, and names the subsections to ask for instead.

## The gate queue

Gates queue one job per repo under a load ceiling (RUNBOOK §5), with a cutoff at `gate.wall`.

- `gate run <repo> [--lock PATH]... -- <command>` prints `queued <id>`, then prints `est <m> min` on stderr (the median of the key's last 3 to 5 green runs; none under 3 runs). An existing lock path, or a running gate's own lock, holds the job back.
- Wake on a background `gate wait <id>` call or on the hook's line; successors re-arm `## Gates`. It exits 0 on success, 2 when no such id exists, or 1 on timeout. `gate wait <id> --strict` reports the job's own exit: 124 for the wall, 125 for a dead runner, 126 for a lock past it. Results keep `head`.
- `gate land` marks red a nested worktree, a branch behind main, or a bad merge file.

## The unattended loop

`agentik session unattended run <repo> [--rows a,b] [--until HH:MM] [--max-rows N] [--land PATH]` runs `relay/queue.yaml`'s rows in order, each as a `claude -p` builder in its own worktree, never alongside a relay run.

- After each turn, the packet's acceptance lines run in a fresh tree. A failing line resumes the session in a continuation that names it, up to two times at most; after that, the row turns red `acceptance`. The builder's `--effort` comes from the row's `effort`, else from the `builder` profile's, else defaults to `high`.
- A `merge-on-green` row lands as a single gate job through `--land` or `<repo>/scripts/land`. A verdict other than the log's `ok` or `red <step>` reads as red `gate-unrun`.
- It exits 0 at the queue's end, at `--until`, or at `--max-rows`; it exits 3 on a limit, an auth error, or the run's `stop` file. `status` and `report` read its ledger.

## Design of record

- `design/overhaul-r1.md`: this version's design.
- `design/conventions.md`: the sibling plugins' shared conventions.
- `design/packets/`: a packet per build row.
- A sitting's decisions: its charter's `## Handover`.

## Tests

- `make test` runs the whole suite, using a fake `claude` on PATH, and spends no quota.
- To test one file, run `.venv/bin/python -m pytest -q tests/<file>.py`; `tests/test_readme.py` checks this README.
- `make check` is the gate: it runs test, lint, doclint, hygiene, and validate (`claude plugin validate`), then checks README freshness against `design/readme/rendered.sha256` (`readme: stale` exits 2).
- `make readme` renders this README from `design/readme/source.md` (using respeak, technical mode) and writes both sidecar lines. Edit the source file, never the README directly.

## Conventions shared with the sibling plugins

`session`, `decisions`, `respeak`, and `relay` each work alone, under shared conventions.

- `scripts/hygiene` (public hygiene) and `scripts/doclint` (docs) are byte-identical in the four repos.
- The README sidecar is `design/readme/rendered.sha256`, holding two `shasum -a 256` lines.
- Siblings are named by plugin id only.

## Status

Status: version `v2.0.0-alpha.308`, rendered `2026-12-04`, `10019` tests in the suite.

## Credit

Two ideas come from [claude-nextsession](https://github.com/pcx-wave/claude-nextsession) by pcx-wave (MIT): the reset time from Claude Code's statusline `rate_limits` payload, and a working `claude --resume` line built from a headless run's JSON `session_id`. The implementation itself is new.

## License

MIT
