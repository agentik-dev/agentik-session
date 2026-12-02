"""Packet lr4-stranded (design/42 §3 D, items 15 and 16): the sweep that finds a line nobody
closed, whatever box it is in, for `line list --stranded [--older AGE] [--all] [--json]`.

One row for each of: a request waiting longer than AGE; one taken or opened and not closed for
longer than AGE; a notice not printed for longer than AGE; a pointer set aside; a box whose
checkout is no longer a checkout's top (the last two at any age). From a checkout the sweep
covers its box and those of the checkouts the map (`answers.py`) says it answers for; a map's
fault covers the checkout alone, and the verb says so. `every` covers every box and reads no map.

It reads only: nothing here moves, rewrites, prunes or makes a file. A line is judged as `list`
judges it where it waits, and by its fields alone once printed, as `show` and the count do; a
notice is asked before `opened` is, since a shown notice reads `opened` (lr3's review 2, note 3).
Of a set-aside pointer no field is printed, only its why (design/42 item 8). Nothing on disk is
trusted: an age is `lines._sent_at`'s, a name is cleaned, and a box's checkout is the `to` of a
pointer in it only where that `to` names the box's folder, which is a hash.
"""
from __future__ import annotations

import os
import re
import time
from pathlib import Path

from . import lines

SCHEMA = "agentik.session.stranded/1"
OLDER = 86400                               # AGE where none is given: one day
GONE = "checkout gone"                      # a box's row: its checkout is no checkout's top
_AGE = re.compile(r"([0-9]{1,9})([smhd])\Z")
_UNIT = {"s": 1, "m": 60, "h": 3600, "d": 86400}


def seconds(text: str) -> int | None:
    """AGE in seconds: up to nine digits and one of s, m, h, d; None for anything else."""
    m = _AGE.match(text)
    return int(m.group(1)) * _UNIT[m.group(2)] if m else None


def _dir(d: Path, unread: list) -> bool:
    """Whether `d` is a folder that can be read; one that cannot is kept in `unread`, since no
    row from it would read as a clean box."""
    if not os.path.isdir(d):
        return False
    if os.access(d, os.R_OK | os.X_OK):
        return True
    unread.append(lines._clean(str(d)))
    return False


def _names(ptr, name: str) -> str | None:
    """The pointer's `to` where it names the box's folder `name`, else None: a spelt path (so a
    hash of it raises nothing), by the key its volume gives now or, where the checkout went with
    its volume, by either key."""
    to = ptr.get("to") if isinstance(ptr, dict) else None
    if not isinstance(to, str) or lines._bad(to) or not os.path.isabs(to) \
            or os.path.normpath(to) != to:
        return None
    return to if name in lines.addresses(to) else None


def _files(b: Path, unread: list) -> list:
    """(folder, path, pointer or None) for each pointer file of one box, closed ones too."""
    found = []
    for f in (*lines.OPEN, lines.CLOSED, lines.ASIDE):
        d = b / f if f else b
        if not _dir(d, unread):
            if not f:
                return []
            continue
        for p in lines._oldest(d):
            ptr = lines._load(p)
            if ptr is not None or os.path.lexists(p):       # one moved meanwhile is no line here
                found.append((f, p, ptr))
    return found


def _state(f: str, p: Path, ptr, name: str) -> str | None:
    """The state a row gives the line, or None for one that is never a row: closed, or a notice
    printed."""
    if f == lines.CLOSED:
        return None
    if f == lines.ASIDE or not isinstance(ptr, dict) or "closed" in ptr:
        return "set aside"
    why = lines._why_not(ptr, p.stem, None, from_checkout=False, printed=f in lines.PRINTED)
    if why == lines.NO_POINTER or (not f and why not in (None, lines.WAIT)) \
            or _names(ptr, name) is None:
        return "set aside"
    if lines.notice(ptr):                   # asked before `opened`, which a shown one reads
        return None if f else "waiting"
    return lines._state(f, ptr, os.path.lexists(lines._mark(p, f)))


def _box_rows(root, b: Path, given: str | None, now: float, older: float, unread: list) -> list:
    from . import mod
    kept = _files(b, unread)
    place = next((to for to in (_names(ptr, b.name) for _, _, ptr in kept) if to), None)
    where = place or given or lines._clean(b.name)
    found, ages = [], []
    for f, p, ptr in kept:
        at = lines._sent_at(p, ptr, now)
        if at is None:
            continue                        # moved meanwhile
        age = max(0.0, now - at)
        ages.append(age)
        st = _state(f, p, ptr, b.name)
        if st is None or (st != "set aside" and not age > older):
            continue
        row = {"id": lines._cut(lines._clean(p.stem), 64), "state": st, "age": mod._ago(age),
               "box": where, "sender": None, "head": None}
        if st == "set aside":
            row["why"] = lines._aside_why(root, f, p, ptr)
        else:
            row.update(sender=ptr.get("from") or lines.NO_SENDER, head=lines.head_of(ptr))
        found.append(row)
    if place is not None and (lines.top(place) is None or not lines.same(lines.top(place), place)):
        found.insert(0, {"id": None, "state": GONE, "age": mod._ago(max(ages, default=0.0)),
                         "box": where, "sender": None, "head": None})
    return found


def sweep(root, t: str | None, now: float | None = None, older: float = OLDER,
          every: bool = False) -> tuple[dict, str | None]:
    """(the object of `--json`: the rows by box, oldest file first in each folder; the map's
    fault, or None). `t` is the checkout swept from, not read with `every`."""
    from . import answers
    now = time.time() if now is None else now
    fault, only, unread, found = None, None, [], []
    if not every:
        mine, fault = answers.answered_by(t)
        only = {a: None for c in mine for a in lines.addresses(c)}
        only.update({a: t for a in lines.addresses(t)})
    d = Path(root) / lines.DIR
    for name in sorted(os.listdir(d)) if _dir(d, unread) else ():
        if only is None or name in only:
            found += _box_rows(root, d / name, only and only[name], now, older, unread)
    return {"schema": SCHEMA, "checkout": None if every else t, "all": every, "older": older,
            "rows": found, "unread": unread}, fault


def text(row: dict) -> str:
    """One row as the verb prints it: the object's own words."""
    said = f"{row['id'] or '-'}  {row['state']} {row['age']}  in {row['box']}"
    if row["id"] is None:
        return said
    if "why" in row:
        return f"{said}  ({row['why']})"
    return f"{said}  from {row['sender']}: {row['head']}".rstrip(": ")
