# Stop telling the person to try again when the app's core has stopped

# Abstract

When the app's core (the part that stores the notes) stops answering,
the app says "The app could not reach its own core. Try again." The
person tries again — taps the panel's Try again button, or repeats
what they did — and the same sentence comes back, because nothing in
the app starts a stopped core again. The advice cannot work, so the
person is left repeating a step that never helps.

# Context

Found in `T063`'s preparation (2026-10-09), its Risks: `T063` makes
this sentence one constant and keeps its words; whether to change them
is the maintainer's.

Where the person meets it, at `3d04d23a` (`mobile/lib`):

```yaml
the notes list and the trash, the list cannot be read:
  a panel with the sentence and a Try again button
  (notes_list_screen.dart:957-964, 1005)
the trash's actions (restore, delete forever, empty):
  a message (trash_actions.dart:118, 152, 210)
the labels screen and the label sheet:
  a message (labels_screen.dart:134, 283;
  label_sheet_actions.dart:89, 113, 161, 167)
the editor, adding a label and restoring a note:
  a message (note_editor_screen.dart:497, 547, 1059)
the sync screen, Sync now:
  the refusal line (sync_screen.dart:335; sync_words.dart:327)
```

Every one of these says it when the call throws anything other than a
refusal (`on Object`).

`B153` already took "Try again" out of one place: the editor's Delete
when the core has stopped says "The app could not reach its own core,
so the note was not moved to the trash." — "no 'Try again': nothing in
the app starts a stopped core again"
(`mobile/doc/architecture/editor.md`, around lines 1234-1236; B153's
`30-plan.md`, the veto row "Delete whose window read gets no
answer"). The editor's other "…, so …" sentences
(`say_why_disabled.dart`) say none either. The places above still do.

After `T063` the words live in one constant, so the change is one line
there plus the tests that spell the sentence out. Before it, the same
sentence is written in seven files.

**Milestone.** Filed in no milestone. It belongs in v2.1 only if the
maintainer wants the words changed before release; otherwise in a
later milestone. v2.1's scope admits a found task only if it loses
data or blocks a task already there, and this does neither, so v2.1
needs the maintainer's word.

# Open questions

1. Change the words at all? Keeping them is a choice, since a person
   who tries again and fails learns as much as one who is told nothing
   works.
2. What to say instead: drop "Try again." as `B153` did, or name a step
   that does work. "Close the app and open it again" would only be
   right if a fresh start starts the core again on every phone; that
   is not checked.
3. The list's panel carries a Try again button beside the sentence.
   Is the button kept, hidden or replaced when the cause is a stopped
   core?
4. Does every throw that lands in `on Object` mean the core has
   stopped? If some are passing (a slow answer, say), "Try again" is
   right for those, and the sentence has to tell the two apart.

# Goal

Whatever the app says when its core has stopped tells the person
something that is true and, where there is one, a step that works.

# Acceptance Criteria

- No sentence shown for a stopped core tells the person to try again,
  unless trying again can then succeed (the words follow open
  question 2).
- The list's panel offers a button for a stopped core only if
  pressing it can help (open question 3).
- Each screen in the Context table shows the new words; a test that
  spells them out pins each.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `T063`'s `30-plan.md`, Risks, first item, and its veto row V5
- `mobile/doc/architecture/editor.md`, around lines 1234-1236: "no
  'Try again': nothing in the app starts a stopped core again"
- `B153`'s `30-plan.md`, veto row "Delete whose window read gets no
  answer": "'Try again' never works on a stopped core"; its
  `50-result.md`
- the call sites in the Context table, read at `3d04d23a`
