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
plain note, number:
  do:   the same with "1. " (one, dot, space). Press back.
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
                          binding regeneration, the Dart test files
                          that build a note (about six). Needs a build
                          slot.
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

Record the outcomes in the verdict's comment: four words are enough
(star: kept or discarded, and whether it became a dot; dash: kept or
discarded; number: kept or discarded; list: kept or discarded). The lead writes them into U019
and sets its goal.

# Reviews

### user (agent) 2026-10-10

1. What the person sees under each option.
   - a: after the check, they get whatever Keep does: either a card
     showing "•", or no card and the "Empty note discarded" notice.
     The notice already exists (`note_editor_screen.dart`); no new
     message.
   - b: a card showing "•" or "-" stays in the list, with no notice.
     It is what happens today.
   - c: no card; the "Empty note discarded" notice shows, as the old
     client did.
2. Can anything be lost or come back unasked?
   - a and c: a discard moves the note to the trash, not to deletion
     (`leave()` calls `trash`), so a wrong discard is recoverable from
     the trash. The core is read before the discard, so text that
     another device added to the new note keeps it; only a note the
     core itself calls blank goes. A note holding a marker and a word,
     or a picture, is kept under every option.
   - b: nothing is lost. The cost is the reverse: a card the person did
     not mean to make stays until they trash it.
   - No option touches order, pictures or sync.
3. Can the person see the state under a?
   - Yes. The outcome is visible at once: a card in the list, or the
     notice. Nothing fails in a way that needs a message; a discard the
     core refuses keeps the note, which the person sees as a card.
4. Does an option ask something Keep never asks?
   - b: if Keep discards such a note, the person has to trash a stray
     "•" card by hand, a step Keep never asks for.
   - c: if Keep keeps such a note, a note the person meant to keep goes
     to the trash, which Keep would not do; the notice at least says
     so.
   - a: neither, because it follows Keep.
5. What does Keep do?
   - Not recorded anywhere in this repository, and I cannot check it.
     That is the reason a is right: it is the only option that looks
     before deciding. A user who moved from Keep wants exactly Keep's
     outcome here; there is no reason for this app to differ on such a
     small, visible case.
   - Gap in the check: it covers "* " and "- " but not "1. ", which
     the core also reads as a marker. If Keep discards the first two,
     the narrow rule in a does not say what happens to "1. ". Adding a
     fourth line to the check ("1. ", back) closes it.
   - The plan's figure of "about sixteen Dart test files" for the core
     field looks high: six files under `mobile/test` construct a
     `Note` directly, two of them shared fixtures. It changes the cost
     of c, not what the person sees.
