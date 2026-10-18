# Which decision records change when a note's fields become types the compiler checks

# Background

T112 (v2.1, "docs and tests that say what the code does") replaces
stringly and optional fields on the core's note model with types: a
pin and an archive flag, a colour, a place (rank), the dates, and the
copy origin (which note a copy was made from, and why). The core's
messages and the Flutter binding do not change. The plan (T112's
30-plan.md) lists every write path and shows what each stores before
and after.

Three decision records describe what the types replace:

- ADR-0039 shows the note's model and says a note is a CRDT document
  of registers; the plan revises its model block to the typed note and
  states one rule per field, and one rule for a broken pulled note (it
  is held, not copied).
- ADR-0015 says every note has a rank in built_note; with a rank type
  the sentence moves into the type.
- ADR-0033 rejected "A NoteColour value type parsed at the data
  boundary" because it would turn an unreadable value into a parse
  failure in three places and still keep the raw string beside the
  parsed one. T112's colour type keeps the raw string and reads an
  unreadable value as a kind of its own, so the cost named there is
  not paid; the record would say so in a dated revision.

The maintainer settled in T112's description that the copy's two
registers are renamed copy_of and copy_cause. The lead had asked the
preparer for "the same bytes stored before and after", a rule of the
lead's own that the milestone does not state; under it the preparer
kept the old names. Nothing has shipped, so the lead withdraws that
rule and the rename stands. T109 (the same edits store the same
bytes) is a sibling and is not taken.

# Discussion

The criterion that decides it: may a todo task revise three decision
records in the same pass (a), or must the records wait for a doc task
(b) or stay by narrowing the work (c). The lead recommends a: the
records would otherwise be wrong about the code, and 00-RULES already
asks that a record never change in isolation from the code it
describes. c leaves the one text field a shell sends unchecked, which
is the gap the task closes.

Not in question: the types themselves, which the task's description
settles; the messages and the shell, which do not change; U023 (a
move leaves the edited time alone), which waits for T112 either way.

# Reviews
