# Keep an empty line from appearing at the end of a checklist after two phones both wrote to a note whose last line lost its newline

# Abstract

When two phones each write to a note whose last line has lost its
newline before they sync, each phone adds a newline of its own, and
after the sync the note ends in an empty line (an empty item, with
checkboxes shown) that nobody typed: the phone shows checkboxes on "y"
while the laptop types "z" into it, and both then read "yz" and an
empty item below. The person sees a line appear from nowhere and has
to delete it, on a note they edited on two devices, which is the case
sync exists for; Google Keep does not show it.

# Context

Found in `B193`'s preparation, 2026-10-18, by reading the code at
`488d77c4`; not reproduced by a test.

**How the note gets there.** A merge leaves a body with characters
after its final `\n`: one device deletes the last line with its `\n`
(the X on an item, a selection) while the other types into it. The
typed characters stay and end the body with no `\n` (B193's Context).

**Where each device adds its newline.** Both run the same function,
`core/crates/keepclone-document/src/loro/document.rs`,
`LoroDocument::writable_body`: when characters stand after the last
`\n`, it inserts a `\n` at the end of the body before the write. Every
body write goes through it: `insert_text`, `delete_text`, `set_mark`,
`set_line_attribute` and `write_line_attributes`. Each device's `\n`
has its own identity, so the merge keeps both, and the body ends in
two `\n`, the second one an empty line.

```text
both:    "y"            (no \n)
phone:   show checkboxes -> writable_body writes \n(phone), marks it
laptop:  types "z"      -> writable_body writes \n(laptop), inserts z
synced:  "yz" \n \n     -> "yz", then an empty line / empty item
```

**B193 neither causes nor fixes it.** B193 makes the show, outdent and
indent succeed on such a line, by minting the key through the batch
that calls `writable_body`; the newline itself is written as it is
today by any body write.

The same mechanism is on the accepted list for an empty body ("a first
line typed into an empty body on both devices",
`core/doc/architecture/document.md`, "Accepted anomalies"), marked
"not asked". This case is not on that list.

## Open questions

- Which outcome is wanted: the two `\n` collapse into one on read, a
  device repairs the extra line after an import (as the session mends
  a ticked item holding an unticked row), or the case is accepted and
  listed with the empty body's, by the maintainer.
- Whether the empty-body case should follow the same answer.

**Proposed placement:** v2.1, after B193, since it is a defect in sync
behaviour already built and B193 reads the same code; it stays in no
milestone until the maintainer says whether it is a fix or an accepted
anomaly.

# Goal

After two devices both write to a note whose last line had no `\n`
and then sync, the note holds no line that neither person typed.

# Acceptance Criteria

- Two devices that each write to such a note before syncing converge
  on a body with no empty line that neither typed: shown for a show
  against typing, and for typing against typing.
- A single device writing to such a note still gets its `\n`, as
  today.
- `core/doc/architecture/document.md` says what happens, and
  "Accepted anomalies" agrees with it.

# Evidence

- At `488d77c4`: `loro/document.rs` `writable_body` and its callers
- `core/doc/architecture/document.md`, "Accepted anomalies", the
  empty-body row
- `B193`'s `30-plan.md`, "Open to veto" 8
