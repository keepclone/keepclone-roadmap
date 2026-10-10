# Is a new note that holds only a list marker, such as a bullet, kept as a card or discarded as empty, as Keep does it?

# Background

What the person sees today: tap +, type a star and a space in the
body, and the star becomes a bullet "• ". Press back without typing
more. The notes list shows a card holding a lone bullet. Typing a dash
and a space stays "- " and also leaves a card. A new note with
checkboxes shown and one empty item is discarded with "Empty note
discarded".

Why: the core turns "* " into "• " (a rule in the document crate), and
a marker is ordinary text on the line; the line has no marker
attribute (ADR-0039). The shell discards a new note on the way out
only when its title and body are empty after a whitespace trim and it
has no picture. "• " is not empty text, so the note is kept.

What the old client did: its bullet was an empty list block whose
marker was drawn, not stored, so a note holding only a bullet or only
an empty checklist item was discarded with the notice.

What is not known: what Google Keep does. Keep continues a numbered
list on Enter (recorded in doc/differences-from-keep.md). Whether it
turns "* " into a bullet, and whether it keeps a note holding only a
marker, is recorded nowhere here. Keep's list notes are a separate
kind (checkbox items); this app's list is a note with checkboxes
shown.

# Discussion

The check (the maintainer, on a phone, about one minute):

```yaml
plain note, star:
  do:   tap + (new note). In the body type a star and a space: "* ".
        Press back.
  look: 1. after the space, is it still "*", or a dot "•"?
        2. after back, is there a card in the list, or does Keep say
           "Empty note discarded"?
plain note, dash:
  do:   the same with a dash and a space: "- ". Press back.
  look: the same two things.
list note, one empty item:
  do:   tap the new-list button (the checkbox icon). Leave the one
        empty item as it is. Press back.
  look: a card, or "Empty note discarded"?
```

What follows from each outcome, under option a:

```text
Keep, plain note          work
------------------------  --------------------------------------------
"* " and "- " both kept   a doc pass: editor.md says the rule and why
  as a card               it differs from the old client. No code.
"* " and "- " both        the core says when a note is blank, as a
  discarded               yes/no on the note the shell already reads
                          on the way out; the shell's discard asks it
                          instead of trimming. One message field, one
                          binding regeneration, about sixteen Dart
                          test files. Needs a build slot.
one kept, one discarded   as above, counting only the marker Keep
                          discards.

Keep, list note           work
------------------------  --------------------------------------------
empty item discarded      none: this app already discards it.
empty item kept           a small shell change: a new note with
                          checkboxes shown is kept.
```

The preparer's expectation, not a check: Keep keeps the plain note
(its markers are characters in plain text) and discards the empty
list. The defaults for each outcome are in U019's plan, "Defaults,
open to veto".

Record the outcomes in the verdict's comment: three words are enough
(star: kept or discarded, and whether it became a dot; dash: kept or
discarded; list: kept or discarded). The lead writes them into U019
and sets its goal.

# Reviews
