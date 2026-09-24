# Decide whether pinning a note takes it out of the archive

# Abstract

Keep unarchives a note that is pinned from the archive, and neither
shell does: pinned and archived are independent axes in the core, and
nobody has decided which behaviour this app wants.

# Context

```yaml
core/crates/keepclone-core/src/application.rs:318-322
  SetPinned writes MetaKey::Pinned alone
core/crates/keepclone-core/src/account/notes.rs:551-568
  apply_to_note - a single-field write, no branch touching Archived
core/crates/keepclone-core/src/application/views.rs:122-137
  admits() treats archived and pinned as independent
frontend/lib/notes/domain/note_service.dart:267-271,323-324
  togglePinned and setPinned write pinned alone
```

Keep's reasoning is that the pinned section is on the notes list and
nowhere else, so a pinned note that stays archived is pinned somewhere
nobody looks. Ours currently leaves it archived, which is defensible
and is what both shells do — consistently, by accident rather than by
decision.

`F118`'s plan records it as an open-to-veto default (row V13) and says
the alternative is a rule, so it would be the core's and a task of its
own. This is that question, and it has to be answered before `F118`
puts the pin action on the archive's list.

## Added 2026-09-25: a second surface, where the pin shows nothing

`B102` (done) put a label's archived notes in its view, under an
`Archive` section, and decided (its D4) that a pinned archived note
stands in `Archive`, not `Pinned`, leaving pin versus archive here.
Its review found the consequence: pinning an archived card in a label
view writes the pin and nothing visible changes - the card stays
under `Archive`. The selection bar offers `Pin` there as anywhere.

```yaml
at 0cddf6b:
  core/crates/keepclone-core/src/application/views.rs:
    261-268 leads(): pinned && not Trash && !in_the_archive_section
    270-275 in_the_archive_section(): archived, in a label's view
  mobile/lib/notes/list/notes_list_screen.dart:515-524 _pinSelection:
    SetPinned over the selection, whatever section the cards are in
```

This makes the question sharper, not different: under "pinning
unarchives" the card would move to `Pinned` (and out of `Archive`) in
the label view as it would leave the Archive view; under "independent
axes" a pin in a label view's `Archive` is a write the person cannot
see, and whether `Pin` is offered there at all is part of the answer.
Keep's own label view with an archived note pinned is unverified.

# Goal

It is decided, written down where the core will read it, and a task
exists if the answer changes behaviour.

# Acceptance Criteria

- The decision is taken against what Keep actually does and what this
  app's archive is for, and recorded — a revision to an existing record
  or one of its own.
- If pinning unarchives, it is stated as a core rule with what it does
  to a batch that pins several archived notes at once.
- `F118`'s V13 is resolved either way, and a task follows if there is
  work.
- The answer covers a pin in a label view's `Archive` section: what
  the card does, and whether `Pin` is offered there.

# Evidence

- `F118`'s `30-plan.md` row V13 — the default taken and the
  alternative
- `core/crates/keepclone-core/src/application.rs:318-322`
- `core/crates/keepclone-core/src/application/views.rs:122-137`
- `frontend/lib/notes/domain/note_service.dart:267-271`
- `B102`'s review, 2026-09-24 (its `50-result.md`, Findings to file:
  "Pinning an archived card in a label view writes the pin with no
  visible change"), and its `30-plan.md` D4
- `core/crates/keepclone-core/src/application/views.rs:261-275` (at
  0cddf6b)
