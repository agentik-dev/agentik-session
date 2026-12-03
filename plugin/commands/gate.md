---
description: "The gate queue: what runs, what waits, the last five done"
argument-hint: "[--json]"
allowed-tools: [Bash(agentik-session *)]
---

!`agentik-session gate status $ARGUMENTS`

The output lists the running gate and its start, each queued gate with its
position and any lock it waits on, the last five results with their exit codes
and minutes, then the runner's pid or `runner: none`. A running or queued line
ends `; est <m> min` when its repo has three greens or more of the same command
(`make check` beside `make check`, never a stamp's or an install's): the median of
its last five. Exit 124 is the wall's cut, 125 a runner that died, 126 a lock held
past the wall. A result keeps the repo's `head` and `key`.

To read one entry, run `agentik-session gate show <id>`, never the queue's file: it prints a
queued or running entry as JSON with its environment's names and no value, the names
`withheld` from it (a secret's name, or a value of a token's shape: the job runs without
them) and the folder's `head` now. A done job prints its result; an unknown id exits 2.

Queue a gate through Bash, not here: `agentik-session gate run <repo> -- <command>`, or a
check a landing of that tree takes, `gate run <worktree> --check` (`gate land --fresh` runs
its own); then wake on `agentik-session gate wait <id>` in a background Bash with a timeout
past the gate's length, or on the hook's line. `wait` exits 0 whatever the job's code; `gate
wait <id> --strict` exits the job's code, and a line on stdout marks the code as the job's.

Under a chain the result follows the chain: a job queued by the chain's sitting or its
helper, by any verb, lands in the chain's inbox, and the chain's live sitting takes it,
the successor where the queuing sitting has closed. Its line adds the head, the dirt
when not 0, and the label cut to 48 bytes. `agentik-session gate wait --chain` wakes on
the chain's next line (0), exits 2 with no open job and no line, 1 past `--timeout` (in a
closed sitting: the lines wait for the successor); `gate status --chain` lists the chain's
open jobs and its last day's results. A job outside a chain reaches its caller as before.
