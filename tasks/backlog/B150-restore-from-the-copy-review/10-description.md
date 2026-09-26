# Let the copy review restore a trashed original it tells the person to restore

# Abstract

When a copy's original is in the trash, the copy review draws the copy
alone. It says "The note this copy was made from is in the trash.
Restore it first to compare the two, or keep the copy as a note of its
own.", and since `B145` offers one button, *Got it*. The sentence names
an action the screen does not offer. To compare, the person has to
leave, open the trash, restore the note, and come back to the banner.

# Context

Found in `B145`'s preparation, 2026-09-26.

```yaml
the_case: a copy whose original is in the trash; a Horizon case only
  (B088 makes no copy for a note in this device's trash), rare
sentence: mobile/lib/sync/copy_words.dart copyOfTrashedNoteExplanation
button: Got it (B145, V1): AcknowledgeNotice, pop, nothing said
why_restore_needs_more_than_a_button: >-
  copy_review_screen.dart _onEvent re-reads only on a Remote
  NoteChanged; a Local one is taken as the screen's own write (the
  copy's Trash, KeepCopyContent's two), each of which leaves the
  screen. A Restore that stays on the screen writes a Local change it
  must then read itself, to redraw the two-note comparison
old_client: its "dangling" screen offered Got it alone; no restore
keep: no such surface
```

## Options

- **(a) A Restore button** beside *Got it* over a trashed original. It
  sends `Restore{note_id}`, then re-reads the two notes, and the screen
  redraws as the two-note review (*Keep both*, *Keep the copy*, *Keep
  the note*). It has to handle a refused Restore (the note purged
  meanwhile) with a redraw to the copy-alone-gone case.
- **(b) Say where, not what.** Reword the sentence so it does not
  promise an action here: "It is in the trash; restore it there to
  compare the two." No button.
- **(c) Leave it.** The case needs a device back past the horizon, and
  the sentence is true.

# Goal

The copy review over a trashed original either offers the restore it
names, or no longer names an action it does not offer.

# Acceptance Criteria

- The maintainer's choice is recorded here.
- Under (a):
  - A widget test: pressing Restore sends `Restore` and redraws the
    two-note review with its three outcomes.
  - A second test: a refused Restore redraws to the copy-alone case.
  - `mobile/doc/architecture/sync.md`'s outcome table gains the
    button.
- Under (b): the sentence changes, and the copy-alone tests point at
  it.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `B145`'s `30-plan.md` (the trashed-original screen, V1; the old
  client's dangling screen) and `50-result.md`
- `mobile/lib/sync/copy_words.dart` `copyOfTrashedNoteExplanation`
- `mobile/lib/sync/copy_review_screen.dart` `_onEvent` (Remote only)
- `B124` (the review re-read after a refused Keep the note) and `B125`
  (the review's lead): neighbours on the same screen
- ADR-0027 (fork detection and resolution, which makes the copy)
