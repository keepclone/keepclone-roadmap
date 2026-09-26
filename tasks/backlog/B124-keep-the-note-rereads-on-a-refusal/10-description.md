# Read the copy review again when Keep the note is refused over a note that moved

# Abstract

`F127` gave the copy review's *Keep the copy* a re-read: a refusal
naming either note means one of them moved since they were read, so
the screen reads both again and the redrawn screen is the answer.
*Keep the note* has no such arm. A copy deleted for good elsewhere
gets the refusal sentence over a comparison that no longer holds, and
the note trashed elsewhere is not refused at all - the copy goes to
the trash beside it. Two smaller things live in the same code: the
sentence map has nothing for `NoteInTrash`, and a refusal that lands
after the person pressed back is dropped without a word.

# Context

Found in `F127`'s execution (2026-09-24, and round 2 for the third
item). All in the copy review, mobile, at 0cddf6b.

```yaml
mobile/lib/sync/copy_review_screen.dart:
  229-232 _deleteTheCopy (Keep the note):
    _finish(trash(copyId) then presence.acknowledge(copyId),
            afterwards: _sayCopyTrashed)   # no rereadOn
  238-248 _keepTheCopy: rereadOn: _namesEitherNote -
    NoSuchNote / NoteInTrash naming the note or the copy -> _reread()
  279-306 _finish:
    289-296 on CoreRefused: `if (!mounted) return;` then reread or
            the refusal sentence, screen stays
    297-300 on Object: `if (!mounted) return;` then coreIsGone
  96-104 _onEvent: a Remote NoteChanged on either note re-reads, so
    the stale window is from the other device's change reaching this
    one to the re-read finishing - short, but a person can press in it
  199-201 a copy in the trash draws _NoticeAlone; 48-51 the class doc:
    "trashing the copy of one [a trashed note] would leave both in the
    trash"
mobile/lib/sync/sync_words.dart:209-217 refusalSentenceFor:
  SignedOut, AccountFull, NoHeldRow, NoSuchNotice, NoSuchNote each
  have a sentence; everything else, NoteInTrash included, is
  'That could not be done. Try again.'
core/crates/keepclone-core/src/application/notes.rs:
  49-64 trash: a note already in the trash answers Done, nothing
    written
  193-198 done/refused: a note the device does not hold refuses
    (NoSuchNote, by the mapping; not run here)
core/crates/keepclone-core/src/application.rs:676-697
  writes_into_the_note: Trash is not one - Trash never refuses
  NoteInTrash, and it checks nothing about the other note
```

What each case does today, read from the code (not run):

```yaml
the copy deleted for good elsewhere, review not re-read yet:
  Trash(copy) -> NoSuchNote -> 'That note is no longer here.' over a
  comparison still showing the copy; buttons live again. The re-read
  would have drawn _NoticeAlone, as for Keep the copy.
the copy trashed elsewhere:
  Trash(copy) -> Done (already there), acknowledge, pop,
  'Copy moved to trash' with Undo - roughly right; the Undo restores
  a copy someone else trashed.
the note trashed elsewhere:
  Trash(copy) -> Done, acknowledge, pop: both notes in the trash, the
  very outcome the screen's class doc says it avoids. No refusal
  exists to re-read on, so a rereadOn arm cannot catch it.
a refusal after back:
  both refusal branches return on !mounted; the page beneath hears
  nothing. Harmless - a refusal writes nothing, and the notice is
  still on the banner - but unsaid.
NoteInTrash reaching refusalSentenceFor:
  no path found at 0cddf6b (Keep the copy re-reads on it; Trash and
  Restore do not raise it); latent, and wrong the day one does.
```

## Open questions

- The note-trashed case: a shell check before `Trash` (race-prone, the
  same window), or a core command for *Keep the note* that refuses
  `NoteInTrash` naming the note, as `KeepCopyContent` does and so
  re-reads through the same arm. The second makes the core the one
  that decides; it is a wire command, so it is a core change.
- Whether a refusal after back is said on the page beneath (the
  messenger was read before the await, as the success path uses it)
  or stays silent on purpose; if silent, a comment says why.
- The `NoteInTrash` sentence's words, and whether it belongs in
  `sync_words.dart` or the notes slice's own map.

`B123` changes the same `_finish` for `NoSuchNotice` (close and drop
the banner); whichever lands second works on the other's arm, and the
two may be executed together. Neither needs the other.

# Goal

*Keep the note* never acts on a comparison that no longer holds: a
note that moved is shown again, as *Keep the copy* already does, and
no outcome leaves both notes in the trash.

# Acceptance Criteria

- With the copy gone before *Keep the note* lands, the review redraws
  from a fresh read (the notice alone) and says no refusal sentence.
- With the note in the trash before *Keep the note* lands, the copy is
  not trashed; the review redraws (the copy and its one button, *Got it*).
- `NoteInTrash` has its own sentence wherever `refusalSentenceFor`
  answers it, or the task records why no path reaches it.
- A refusal landing after back is either said on the page beneath or
  silent with the reason in a comment; a test pins which.
- A widget test per case in `mobile/test/sync/copy_notice_test.dart`,
  each seen red first.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean;
  `core` gates too if the command lands there.

# Evidence

- Source: `F127`'s execution, 2026-09-24 (the re-read gap and the
  missing `NoteInTrash` sentence) and its round 2 (the silent refusal
  after back); the Trash answers for a copy already in the trash and
  for a trashed note were read while filing, 2026-09-25.
- `mobile/lib/sync/copy_review_screen.dart:229-232, 238-248, 279-306`
  (at 0cddf6b)
- `mobile/lib/sync/sync_words.dart:209-217`
- `core/crates/keepclone-core/src/application/notes.rs:49-64`
- `core/crates/keepclone-core/src/application.rs:676-697`
- `mobile/test/sync/copy_notice_test.dart:756, 792` - Keep the copy's
  re-read tests, the shape these would follow
