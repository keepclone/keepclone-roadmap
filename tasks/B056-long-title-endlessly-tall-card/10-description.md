# Stop a title at 999 characters, as Keep does, and say so

# Abstract

A title has no length limit, so a pasted 2,000-character title makes
one card as tall as it likes and it can take a whole column of the
list. Keep stops the title at 999 characters: a longer paste is cut to
the first 999 and a toast says the title is too long, and a character
typed past 999 is not added and shows the same toast. The card then
draws the whole title, which is a few lines at most. The app does the
same.

# Context

What Keep shows, checked by the maintainer on a phone (RFC018,
2026-10-17):

```yaml
keep, title field:
  limit:    about 999 characters
  paste:    cut to the first 999; toast "Titel ist zu lang." (German UI)
  typing:   the 1000th character is not added; the same toast
keep, note card:
  title:    the 999 characters are drawn whole, wrapping freely
```

So the card is right as it is: `ADR-0031` `r1` ("a title that wraps
freely"), `F054`'s accepted criterion and the comment on
`NoteCardGeometry.previewBounds` all describe Keep correctly. What the
app lacks is the bound at the other end, in the editor. This task used
to bound the card's title at three lines; RFC018 option d replaced that
with the editor rule, and the card is not touched.

Where the pieces are today:

```yaml
core/crates/keepclone-core/src/application/editor.rs
  TitleInsert, TitleDelete: the title's two operations; an insert folds
    line breaks into one space and no answer flag says it did
core/doc/architecture/application-api.md
  "title: laid out unbounded — a long title makes a tall card": the
    card row; the reason stays true, the length bound is new
mobile/lib/notes/editor/input/title_operations.dart
  titleOperations: one title delta becomes TitleDelete, TitleInsert
  titleInsertIsRewritten: the shell's way of knowing the core will
    answer with other text than it was sent (a folded line break)
mobile/lib/notes/editor/open_note_editor.dart:740, :1148
  where that knowledge asks a re-read after the answer
mobile/doc/architecture/editor.md
  "No keystroke waits for the core": the field draws first, the core
    answers later; a refusal is repaired by a re-read
```

The rule belongs in the core: every editing rule does (`ADR-0038`),
and a second shell must get the same cut without re-implementing it.
The toast is the shell's. How the field learns that the core cut or
refused the text is the same question RFC015 just answered for the
list's return: the field draws the keystroke before the core answers,
so a character typed past the limit is drawn and then taken back on
the re-read, unless the shell asks first. RFC015 option a allows a
synchronous pure question to the core; whether this task uses one, or
takes the one-frame flash of a character past 999, is for its plan.

Decided in preparation, each a default open to veto (`30-plan.md`,
"Open to veto"):

- Decided: the limit counts Unicode scalars, the core's unit. A title
  already longer than 999 (two devices' edits merged, a kept copy) is
  left whole: nothing cuts it on read, merge or copy; it takes no
  insert until it is below the limit.
- Decided: a paste that crosses the limit is cut to fit, as Keep does.
- Decided: undo of a cut paste takes back what went in, as for any
  paste; the cut tail is kept nowhere.
- Decided: the toast says "Title is too long", as a snackbar through
  the editor screen's existing one.
- Decided: the field asks the core before drawing (RFC015 a), so no
  frame shows text past the limit. The synchronous call comes from
  `B045`, which this task waits for.

# Goal

A title cannot grow past 999 characters on this app, by typing or by
paste, and the person is told why, the way Keep tells them. The card
keeps drawing the whole title.

# Acceptance Criteria

- A paste that would take the title past 999 characters leaves the
  title at exactly 999 and shows a toast saying the title is too long.
- A character typed when the title holds 999 is not added, and the same
  toast shows.
- Editing inside a title of 999 characters (delete, replace a range)
  works as before; a delete followed by typing takes the typed text.
- The rule is enforced in the core, so no shell can store a longer
  title; the shell shows the toast.
- A screen reader hears the toast.
- The card and its docs are not changed; `ADR-0031` `r1` stands.
  `core/doc/architecture/application-api.md` names the length bound
  beside the `title:` row, and `mobile/doc/architecture/editor.md` says
  how the field learns the core cut the text.
- `frontend/` is not edited (`F117` freezes it).
- Core and mobile tests prove the claims; `cargo clippy --all-targets
  -- -D warnings`, `cargo test`, `fvm flutter analyze` and
  `fvm flutter test` are clean.

# Evidence

- RFC018, the maintainer's phone check of Keep, 2026-10-17
- `F112`'s review — a 2,000-character title makes an unbounded card
- `mobile/lib/notes/editor/input/title_operations.dart` — the title's
  operations and the one rewrite the shell already knows about
- `B017` — made the title wrap in the editor and said no cap was needed
  there; this task adds the cap Keep has, not a cap on lines
- RFC015 — a synchronous pure question to the core is allowed
