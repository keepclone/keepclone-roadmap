# Keep the open note's decoded copy through a write that changes nothing

# Abstract

The engine keeps the open note decoded between keystrokes, so a
keystroke does not rebuild it from the stored row. `merge_edit` takes
that copy out of its slot to merge a write, and puts it back after
writing the row. When the write's import applies nothing it returns
early and does not put it back. Any write into an open note that
changes nothing therefore empties the slot, and the next keystroke
decodes the row again. That decode grows with the history the open
note holds.

# Context

## The path, at 26eabe0

```yaml
core/crates/keepclone-sync/src/engine.rs:
  215-224  KeptDocuments::take: the slot is emptied whatever follows
  1150-1156 merge_edit: the copy is taken, or the row decoded
  1158-1165 if !document.import(&edit)?.applied { return Ok(false) }
            - the copy it took is dropped here, on purpose: a delta
            that did not apply may sit pending inside the document,
            which the row does not hold
  1166-1170 otherwise the row is written and the copy kept
core/crates/keepclone-core/src/account/notes.rs:
  837-854  apply_to_note: an open note's write goes to write_note
           whatever the write did (T031 lists "apply_to_note's
           open-session branch writes unconditionally")
  486-489  refresh_open_note writes the session back whether or not
           the import applied anything
```

## What reaches it

`B117` found the refresh after every sync pass reaching it: nothing had
arrived, the write applied nothing, the copy was dropped, and every step
of the tick after it decoded the open note. `B117` did not change
`merge_edit`. It made the refresh skip an open note the kept copy still
describes (`nothing_reached`, `account/notes.rs:495-523`), so the tick
no longer gets there. The other writes that change nothing still do.
`B117`'s result names two:

- a meta write that sets the value already there (pin a pinned note);
- a label strip that strips nothing.

The refresh also still gets there when `nothing_reached` answers no and
the import then applies nothing, which is the failed-refresh sequence
`B117` pinned in a test.

Each costs one decode of the open row on the next keystroke. At
B109's figures that is 0.24 ms at the start of a session and about
3 ms after 1,600 keystrokes, on the host.

## Relation to B050

`B050` is about the same line: `merge_edit` reads `applied` and never
`pending`. Keeping the copy when nothing applied is safe only when
nothing is left pending. That is the fact `B050` sets out to establish
for a local edit. The two may be one change. Whether they are is left
to whoever prepares the second of them.

B050's preparation (2026-09-26) answered it: B050 makes `merge_edit`
refuse a pending local import, so after B050 `!applied` there means
"nothing applied, nothing waits", which is the fact this task needs to
put the copy back. This task depends on B050.

## Open questions

- Put the copy back when the import applied nothing and left nothing
  pending, or stop the callers writing a document that changed nothing
  (`apply_to_note`, `refresh_open_note`)? The first covers every
  caller at one site. The second is how `B117` handled the tick.
- Is it a bug worth its own change, or a cost to accept? A no-op meta
  write is rare. The measurement is one decode per no-op write.

# Goal

A write into an open note that changes nothing leaves the kept copy in
its slot. The next keystroke does not decode the row.

# Acceptance Criteria

- A test drives a write that changes nothing into an open note, then a
  keystroke, and counts no decode of that note's row
  (`SyncEngine::note_rows_decoded`). It fails at 26eabe0.
- A delta that is left pending still does not leave a copy that
  describes a row it no longer matches. A test covers it, or the
  result says why a local write cannot come back pending (`B050`).
- `B117`'s tick tests keep their counts.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- Found in `B117`'s preparation (2026-09-25; `30-plan.md`, Analysis
  and "Rejected on the way") and its execution (`50-result.md`,
  Findings), which landed at 26eabe0.
- `core/crates/keepclone-sync/src/engine.rs:215-224, 1127-1171`
- `core/crates/keepclone-core/src/account/notes.rs:486-523, 837-854`
- `B109`'s `40-log.md`: the row decode grows with the keystrokes held
- `B050`: the same site's `pending` flag
