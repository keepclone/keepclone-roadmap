# Land a dragged item where it was dropped when another device just ticked or moved an item

# Abstract

When another device ticks or moves an item in a checklist just before
this phone's drop reaches the core, the dragged item can land in a
different place than where the person dropped it. Nothing says so, and
the wrong order is synced to every device. A list's order changing on
its own is close to lost data, and Google Keep places a dropped item
where it was dropped.

Example: Anna's list shows "milk", "eggs", "butter", "bread". She drags
"bread" into the gap between "milk" and "eggs" (gap 1). A moment before,
Ben ticked "milk" on his laptop, and his tick reached Anna's phone before
her drop. Gap 1 is now between "eggs" and "butter", and "bread" lands
there.

Placement: proposed for v2.1, since a note's order silently changing on
one device is close to lost data. The maintainer decides.

# Context

Found while preparing `T044`, 2026-10-09, and checked by reading the
code at 464892b1. Not reproduced.

```yaml
the gap:
  core/crates/keepclone-core/src/application/messages.rs:558-561
    Drag { line, gap }: gap counts the unchecked rows as the shell drew
    them (open_note_editor.dart:1653-1654)
  core/crates/keepclone-document/src/editor/checklist.rs:537-559
    drag reads the order as it stands now and takes rows[gap]; a gap
    past the end is NoSuchGap, any other gap is applied
the view does not move:
  keepclone-document/src/editor.rs:373-381
    a placement is a line attribute; so is a tick
  keepclone-document/src/loro/document.rs:596-614
    a line attribute is a mark on the line's \n
  keepclone-document/src/loro/document.rs:820-837, 866-874
    a mark is a retain-only delta; TextChange::moves_an_offset
    (keepclone-document/src/document.rs:106-113) drops it, so the log
    records nothing
  keepclone-core/src/application/view_log.rs:108-111, 115-126
    the view counts recorded changes only; is_current stays true
  core/doc/architecture/application-api.md:1125-1126
    "A mark, a colour or a checked flag moves no offset and does not
    advance it"
  keepclone-core/src/application/editor.rs:521-541
    a current view runs the operation untouched: no refusal
what the shell already covers:
  mobile/lib/notes/editor/note_checklist_body.dart:160-177
    a note read while the finger is down that draws other rows ends the
    drag, and nothing is sent. So only a change that lands in the core
    after the shell's last read and before the drop is applied meets
    this: one event round trip, not the whole drag
  the same comment says "the drop would be refused anyway, its view
  having moved": not true for a tick or a drag on another device
```

The line itself is safe: `line` is a text index, and a tick or a drag
writes no text. Only `gap` is counted against the order, so only `Drag`
has the problem as filed. `Indent` nests a line under "the flat line
above it in the order" (`checklist.rs:365-395`), read as it stands now,
so it can meet the same race.

`ADR-0043` r3 says the core refuses an edit when "a change may have
moved that line", and its "Why a refusal and not a guess" says a guess
"would tick the wrong item". A drop's gap is such a guess today.

Open questions:

- Refuse the drop when the order or the ticks changed since the view it
  names (a second counter, or an order change counted in the view), or
  name the drop by the ids of the rows around the gap (with `B222`'s
  move to ids)?
- Does `Indent` belong in this task?
- The shell's comment in `note_checklist_body.dart` is to be made true
  in the same pass.

# Goal

A drop lands in the gap the person dropped it in, between the two rows
they saw there, or is refused and redrawn. It never lands somewhere
else without a word.

# Acceptance Criteria

- A drop computed against a view, applied after another device's tick
  of a row above the gap has landed, lands between the rows the person
  saw around the gap, or writes nothing and answers a refusal.
- The same holds after another device's drag has reordered the rows.
- A test drives each case through the core's application API and fails
  at 464892b1.
- `application-api.md` and `note_checklist_body.dart`'s comment say what
  happens to such a drop.

# Evidence

```yaml
code: read at 464892b1 (the files above); not run, not reproduced
reference: Google Keep places a dropped item where it was dropped
reported_by: T044 preparation, 2026-10-09; verified by reading for the
  lead the same day
