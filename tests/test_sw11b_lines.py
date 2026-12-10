"""Row sw11b-session-lines: the wish-list rows n644 (`answers.py`), n646 (`lines.prune`) and
n649 (`lines.close`), each red at main's head 3d842dfe."""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

import pytest

from claude_session import answers, lines, stranded
from test_in3_line import call, checkout, ctx, send, state, two  # noqa: F401
from test_lr2_answers import map_file, three, write_map  # noqa: F401


# n644: a mapped checkout moved, with a link left at its old path, keeps its waiting answers;
# a row that answers for `/` is a fault.

def test_n644_a_moved_checkout_with_a_link_left_keeps_its_waiting_answer(three):
    alpha, beta, gamma = three
    lid = send(gamma, beta)
    back, why = lines.close(state(), str(beta.resolve()), lid, "done")
    assert why is None and lines.ID.match(back)
    moved = gamma.parent / "gamma-moved"
    gamma.rename(moved)
    gamma.symlink_to(moved)                     # the map still names gamma, now a link
    assert answers.answerer(str(gamma))[0] == str(alpha.resolve())
    assert back in ctx(call("UserPromptSubmit", alpha))
    assert lines.box(state(), str(alpha.resolve())).joinpath("aside", f"{back}.json").exists() is False


def test_n644_the_link_spelling_counts_only_where_the_map_names_it(three):
    alpha, beta, gamma = three
    link = gamma.parent / "link"
    link.symlink_to(gamma)
    assert answers.answerer(str(gamma.resolve()))[0] == str(alpha.resolve())
    assert answers.answerer(str(link)) == (None, None)     # the map names gamma, not the link
    write_map({"answer": (alpha, [link])})
    assert answers.answerer(str(link))[0] == str(alpha.resolve())
    assert answers.answerer(str(gamma.resolve()))[0] == str(alpha.resolve())


@pytest.mark.parametrize("spelt", ["/", "//", "root-link"])
def test_n644_a_row_that_answers_for_the_root_is_a_fault(three, spelt):
    alpha, beta, gamma = three
    if spelt == "root-link":
        spelt = str(gamma.parent / "root")
        Path(spelt).symlink_to("/")
    write_map({"answer": (alpha, [gamma, spelt])})
    whom, fault = answers.read()
    assert whom == {} and fault is not None and "the root" in fault, fault
    assert answers.answerer(str(gamma.resolve()))[0] is None


# n646: `prune` and a closed pointer whose `closed.at` is past a float's range.

def closed(b: Path, name: str, at, age: float | None = None) -> Path:
    (b / lines.CLOSED).mkdir(parents=True, exist_ok=True)
    p = b / lines.CLOSED / f"{name}.json"
    p.write_text(json.dumps({"id": name, "closed": {"as": "done", "note": None, "at": at}}))
    if age is not None:
        t = time.time() - age
        os.utime(p, (t, t))
    return p


def test_n646_prune_takes_a_closed_at_past_a_float_as_its_files_time(two):
    alpha, beta = two
    b = lines.box(state(), str(alpha.resolve()))
    now = time.time()
    big_new = closed(b, "a" * 12, 10 ** 400)
    big_old = closed(b, "b" * 12, 10 ** 400, age=lines.KEEP + 60)
    old = closed(b, "c" * 12, now - lines.KEEP - 60)
    new = closed(b, "d" * 12, now - 60)
    lines.prune(state(), now)
    assert (big_new.exists(), big_old.exists(), old.exists(), new.exists()) \
        == (True, False, False, True)


# n649: a close cut between its two renames is finished by the next close of its id.

def age(p: Path, past: float) -> None:
    t = time.time() - past
    os.utime(p, (t, t))


def cut_close(alpha: Path, lid: str, monkeypatch, stale: bool = True) -> Path:
    """A close cut between its two renames; `stale`: its claim older than the sweep's bound
    (review 1's B4: only such a one is finished)."""
    real = os.rename

    def cut(a, b, **kw):
        if Path(b).parent.name == lines.CLOSED:
            raise OSError(5, "cut")
        return real(a, b, **kw)
    monkeypatch.setattr(os, "rename", cut)
    with pytest.raises(OSError):
        lines.close(state(), str(alpha.resolve()), lid, "done")
    monkeypatch.setattr(os, "rename", real)
    b = lines.box(state(), str(alpha.resolve()))
    assert (b / lines.CLOSING / f"{lid}.json").exists()
    assert not (b / lines.CLOSED / f"{lid}.json").exists()
    if stale:
        age(b / lines.CLOSING / f"{lid}.json", stranded.OLDER + 60)
    return b


def backs(beta: Path) -> list:
    b = lines.box(state(), str(beta.resolve()))
    return sorted(json.loads(p.read_text())["closes"] for p in b.glob("*.json")) if b.is_dir() else []


def test_n649_a_close_of_a_pointer_in_closing_finishes_it(two, monkeypatch):
    alpha, beta = two
    lid = send(beta, alpha)
    b = cut_close(alpha, lid, monkeypatch)
    back, why = lines.close(state(), str(alpha.resolve()), lid, "done", note="finished")
    assert why is None and lines.ID.match(back)
    assert not (b / lines.CLOSING / f"{lid}.json").exists()
    doc = json.loads((b / lines.CLOSED / f"{lid}.json").read_text())
    assert doc["closed"]["as"] == "done" and doc["closed"]["note"] == "finished"
    assert [p.name for p in (b / lines.CLOSED).iterdir()] == [f"{lid}.json"]
    assert backs(beta) == [lid]
    with pytest.raises(lines.Refused, match="already closed"):
        lines.close(state(), str(alpha.resolve()), lid, "done")


def test_n649_a_pointer_in_closing_whose_closed_copy_stands_is_already_closed(two, monkeypatch):
    alpha, beta = two
    lid = send(beta, alpha)
    b = cut_close(alpha, lid, monkeypatch)
    stuck = (b / lines.CLOSING / f"{lid}.json").read_bytes()
    (b / lines.CLOSED / f"{lid}.json").write_bytes(stuck)
    with pytest.raises(lines.Refused, match="already closed"):
        lines.close(state(), str(alpha.resolve()), lid, "done")
    assert (b / lines.CLOSING / f"{lid}.json").read_bytes() == stuck
    assert backs(beta) == []


def test_n649_two_finishers_publish_once(two, monkeypatch):
    alpha, beta = two
    lid = send(beta, alpha)
    b = cut_close(alpha, lid, monkeypatch)
    real = os.link

    def first(a, dest, **kw):                   # another close publishes it in between
        Path(dest).write_text("{}")
        return real(a, dest, **kw)
    monkeypatch.setattr(os, "link", first)
    with pytest.raises(lines.Refused, match="already closed"):
        lines.close(state(), str(alpha.resolve()), lid, "done")
    assert (b / lines.CLOSED / f"{lid}.json").read_text() == "{}"
    assert [p.name for p in (b / lines.CLOSED).iterdir()] == [f"{lid}.json"]
    assert backs(beta) == []


# Review 1's B4 (n649): a pointer in `closing/` younger than the sweep's bound is a close still
# running; a second close is refused as main refuses it, and the first one completes.

def test_b4_a_fresh_pointer_in_closing_is_already_closed(two, monkeypatch):
    alpha, beta = two
    lid = send(beta, alpha)
    b = cut_close(alpha, lid, monkeypatch, stale=False)
    with pytest.raises(lines.Refused, match="already closed"):
        lines.close(state(), str(alpha.resolve()), lid, "done")
    assert (b / lines.CLOSING / f"{lid}.json").exists()
    assert not (b / lines.CLOSED / f"{lid}.json").exists()
    assert backs(beta) == []


def race(alpha: Path, lid: str, monkeypatch) -> tuple:
    """Close B runs while close A is between its two renames: (A's outcome, B's)."""
    real = lines._mkdir
    seen: dict = {}

    def hook(p, *a, **kw):
        r = real(p, *a, **kw)
        if Path(p).name == lines.CLOSED and "inner" not in seen:
            seen["inner"] = "running"
            try:
                seen["inner"] = ("ok", lines.close(state(), str(alpha.resolve()), lid, "declined",
                                                   note="second"))
            except lines.Refused as e:
                seen["inner"] = ("refused", str(e))
        return r
    monkeypatch.setattr(lines, "_mkdir", hook)
    try:
        outer = ("ok", lines.close(state(), str(alpha.resolve()), lid, "done", note="first"))
    except Exception as e:                  # noqa: BLE001
        outer = ("raised", type(e).__name__, str(e))
    monkeypatch.setattr(lines, "_mkdir", real)
    return outer, seen.get("inner")


@pytest.mark.parametrize("sent_long_ago", [False, True])
def test_b4_a_close_racing_a_live_close_is_refused_and_the_first_completes(two, monkeypatch,
                                                                           sent_long_ago):
    alpha, beta = two
    lid = send(beta, alpha)
    b = lines.box(state(), str(alpha.resolve()))
    if sent_long_ago:                       # the claim, not the pointer's age, is what counts
        age(b / f"{lid}.json", stranded.OLDER + 60)
    outer, inner = race(alpha, lid, monkeypatch)
    assert inner[0] == "refused" and "already closed" in inner[1]
    assert outer[0] == "ok" and outer[1][1] is None and lines.ID.match(outer[1][0])
    doc = json.loads((b / lines.CLOSED / f"{lid}.json").read_text())
    assert (doc["closed"]["as"], doc["closed"]["note"]) == ("done", "first")
    assert not (b / lines.CLOSING / f"{lid}.json").exists()
    assert backs(beta) == [lid]
