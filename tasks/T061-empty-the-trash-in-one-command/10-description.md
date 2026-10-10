# Empty the trash in one command, not one per note

# Abstract

Emptying the trash, and every action on several selected notes, reaches
the core one note at a time, so each app shell, the Android one now and
the planned web one, decides on its own what happens when a note
part-way through is refused. That is a rule, and rules belong in the core
(ADR-0038); emptying the trash is the sharpest case, since it cannot be
undone and the person expects it to be one action.

# Context

```yaml
core/crates/keepclone-core/src/application/messages.rs
  Command: SetPinned, SetArchived, SetColour, AddLabel, RemoveLabel,
  Trash, Restore and DeleteForever each name one note
F118 30-plan.md row V1
  "A batch is n per-note commands. The core has no command over a set
  of ids and no reply that reports a partial outcome"
F120 30-plan.md row V3 and its Implementation Strategy
  "Empty trash is n DeleteForever, over the ids the view answered"
mobile/lib/notes/list/act_on_selection.dart   actOnEach: the loop
mobile/lib/notes/list/trash_actions.dart      emptyTrash: n DeleteForever,
                                              and which refusals are said
mobile/lib/notes/labels/label_sheet_actions.dart  RunOverNotes: the same
                                              loop, supplied by each host
```

Two shells are planned to write the same loop, and each has to decide
what happens when the fifth of twenty is refused: stop, carry on, what
to say. That is a rule, and `ADR-0038` puts rules in the core.

Emptying the trash is the sharpest case because it is irreversible and
because a person expects it to be one action. In Google Keep it is: the
trash's menu offers *Empty Trash*, one question ("All notes in Trash
will be permanently deleted"), and the trash is empty. Keep's selection
actions (pin, archive, colour, label, delete) likewise apply to every
selected note at once.

Decided in preparation (defaults the lead may veto, `30-plan.md`):

- **Empty trash is its own command, with no ids**: every note in the
  trash when the command runs, in one transaction. This is what the
  shell does today (it reads the ids after the question is answered),
  and what Keep's *Empty Trash* means.
- **A batch is one command over a set of ids** for the seven actions the
  batches send. Every note is attempted whatever the one before it
  answered (F118's V3, now the core's), each is its own write, and the
  reply names every note as applied or refused with the reason.
- The single-note commands stay; the editor and a card's own buttons
  keep using them.

# Goal

A batch over a set of notes is one command, emptying the trash is one
command, and what a partial outcome means is the core's answer.

# Acceptance Criteria

- The core takes one command that empties the trash, and one command
  that applies an action to a set of notes. Each answers, in one reply,
  which notes it applied to and which it refused, with the reason.
- What a refusal part-way through leaves behind is defined and pinned
  by tests: in a batch, the other notes still take the action; in an
  emptying, a note that cannot be deleted stays and is named, and a
  fault deletes nothing.
- The Android shell sends one command per batch and one per Empty
  trash; no Dart code loops over notes sending a command each. The
  mobile docs that recorded `F118`'s V1 and `F120`'s V3 describe the
  new shape.
- The core's, the binding's and the shell's product checks are clean.

# Evidence

- `F120`'s preparation — an `EmptyTrash` or set-of-ids message would
  make partial outcomes the core's
- `F118`'s `30-plan.md` row V1, `F120`'s `30-plan.md` row V3
- `core/crates/keepclone-core/src/application/messages.rs`, the
  per-note commands in `Command`
- `ADR-0038` — rule state is the core's
