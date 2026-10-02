# Keep typing smooth in an account with 10,000 notes

# Abstract

In an account with 10,000 notes, each keystroke in a note costs 114-151
ms of work on a development computer: seven to nine screen frames, so
typing lags. Only one note changed, yet every open note list, even one
hidden behind the editor, is rebuilt from all 10,000 notes, and the
count of pictures still to download reads all 10,000 again. At 1,000
notes a keystroke fits in one frame (9-10.5 ms), so this hits only very
large accounts, unless the phone measurement (`T094`) shows 1,000 is
already too slow there.

# Context

## The measurement, T027 at 54c2b35 (release, host, ms median of 5)

```yaml
N = 1,000:   steady Edit 9.0 (nothing owed) | 10.5 (one picture owed)
             second OpenView 3.3-4.0; Status 0.86 | 3.4
N = 10,000:  steady Edit 114.2 | 151.1          decodes: 0
             second OpenView 44-48 (a view, two views open)
             Status 15.3 | 55.3; SetPinned 114.6 | 156.6
test:        what_a_view_costs_at_scale (T027's toolbox row)
```

Where the time goes at 10,000 (T027's log, "Against the targets"): the
two open views re-parse 10,000 JSON entries and project them, about
45 ms each, and the owed walk (`B107`'s count of pictures not on this
device) parses them again, 40 ms, which is also what one owed picture
adds to a keystroke (151 - 114 = 37 ms).

## Why the two travel together

Both are the same per-note parse, run on every keystroke because one
note changed; the goal is one number (a keystroke at 10,000 in a frame)
and neither half reaches it alone. `T027`'s result says the owed list
"belongs with the first finding".

```yaml
incremental_projection:
  a view keeps its projected cards and, on a change, re-projects only
  the notes the change names (the index already knows which rows the
  write touched), moving each in its order; a full walk stays for a
  view's first draw and for a change it cannot place
owed_list:
  B107's V2: answer not_on_device from note_index_addresses (a query
  over the addresses table T027 added) instead of parsing every entry
```

## Placement: v2.1

At 1,000 notes the keystroke already fits a frame on the host (9-10.5
ms); a person reaching 10,000 notes in version 1's first weeks is not
the case v2.0 is for. `T094` (v2.0) measures 1,000 on a phone; if the
phone misses the frame there, this task moves up.

## Neighbours

- `T027` (review): the index this builds on; a dependency.
- `T093`: the cold fill, the other 10,000 finding; independent.
- `T094`: the phone measurement that decides whether this moves.
- `T030`: a projection that fails is swallowed; an incremental one must
  not widen that.
- `B107` (done): the owed count; its V2 fold is this task's second half.

## Widened, 2026-09-27: a view nobody can see still costs it

Seen again from the shell's side in `T071`'s preparation (its
`10-description.md`, "What the pause saves is the shell's", and
`30-plan.md`, V7). `T071` pauses the list's view while a route covers
it, so the shell stops reading and redrawing it; the core still
re-projects every open view on every keystroke, paused or not, under
any editor. The figures are this task's (9-10 ms at 1,000 notes,
114-151 ms at 10,000 with two views open). `T071` names `T095` as the
core's side, but `T095` is the first sync's per-page re-projection;
the keystroke's is this task.

`T071`'s V7 rejected a `PauseView` message (a view the shell has
paused is not re-projected until it resumes) as a message change whose
gain is the core's question. It is a cheaper, partial answer beside
the incremental projection: it removes the covered list's walk while
an editor is open, but not the walk of a view on screen. It belongs
among this task's options, not a task of its own.

## Open questions

- What a view keeps between keystrokes, and how a changed note moves
  in a sorted, windowed view without a full walk.
- Whether 10,000 is the target, or the phone's 1,000 (`T094`) is.
- Whether a paused view (`T071`) is skipped by the core as well, as a
  first step or instead of the incremental projection for covered
  views.

# Goal

A steady keystroke at 10,000 notes, with two views open and a picture
owed, costs one frame (16.7 ms) on the host in release, with no
per-note parse on the keystroke's path.

# Acceptance Criteria

- `what_a_view_costs_at_scale` at 10,000 prints a steady `Edit` under
  16.7 ms, nothing owed and one picture owed.
- The owed-picture answer is a query over `note_index_addresses`; a
  test pins that it matches the per-note walk's answer on a mixed
  account.
- A view's cards after a sequence of edits, pins and deletes equal a
  full projection's (a test compares the two).
- The core gate in `core/CLAUDE.md` is clean; `application-api.md`'s
  figures are the new ones.

# Evidence

- `T027`'s `40-log.md`, the release measurement and "B107's V2: not
  folded", and its `50-result.md` Follow-up (at 54c2b35)
- `B107`'s result (the owed count)
- `T071`'s `10-description.md` and `30-plan.md` (V7), 2026-09-27
