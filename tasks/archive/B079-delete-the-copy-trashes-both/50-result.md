# Result — B079

## Commit

`f7d96e7 (bc5a78a rebased onto fcec621, no seam)` on `review/B079`, one
commit on `cfd1ad4` (the executor's `4bb363d`, rebased, with the
review's fixes folded in).

```text
fix(notes): never trash the copy of a note already in the trash

The copy review took the original as gone only when the core answered
NoSuchNote. A note trashed on another device still opens and reads, so
the review kept offering Delete the copy, and choosing it left both
notes in the trash, the original to expire first. It also read both
notes once and never again, so a trash on another device while it was
open went unseen.

Only a note read and out of the trash is there to compare now; a
trashed original leaves the copy alone with Keep both and a sentence
saying where the note is, and a trashed copy leaves the notice alone.
The review reads both again on a remote change to either, and a read
still under way when it closes closes what it opened. Keep both no
longer promises two notes where the copy stands alone, nor a mark this
app never draws.

Closes B079
```

## Summary

`copy_review_screen.dart` decides, in one place (`_Review._compared`),
whether the note is there to compare: read, and `trashedAt == null`.
Only then are the note's card and *Delete the copy* drawn. A trashed
original takes the copy-alone branch with `copyOfTrashedNoteExplanation`;
a trashed copy goes where a `NoSuchNote` copy goes (`_NoticeAlone`). A
subscription on `CoreClient.events` re-reads both on `NoteChanged` with
`Origin_Remote` for either id, cancelled in `dispose`; a read overtaken
by a newer one draws nothing. `_readNote` still narrows "gone" to
`NoSuchNote`.

## Changes

```yaml
mobile/lib/sync/copy_review_screen.dart: the predicate in a new _Review
  widget; the trashed copy to _NoticeAlone; the remote-change re-read
mobile/lib/sync/copy_words.dart: copyOfTrashedNoteExplanation;
  keepTheCopyExplanation for Keep both where the copy stands alone
mobile/test/sync/copy_notice_test.dart: seven tests; _World's notes
  mutable, changeElsewhere and opens
mobile/test/sync/status_fixture.dart: aNote takes trashedAt
mobile/doc/architecture/sync.md: the table's trashed rows, when Delete
  the copy is offered, the re-read
```

## Tests

```text
fvm dart format .     0 changed
fvm flutter analyze   No issues found!
fvm flutter test      All tests passed (baseline 1131 + 7)
after review          +1178 on cfd1ad4 (1175 + 3 review tests)
```

Five new tests seen red before the screen changed; every mutation in
the plan's table repeated and caught (`40-log.md`). Not run on a device.

## Documentation

`mobile/doc/architecture/sync.md` ("The copy a horizon kept") updated.
The class comment and `copy_words.dart`'s "no third outcome" reasoning
left for F127, which changes them.

## Follow-up

- The race guard has a test since the review (`_HeldReply` in the test
  file); see `40-log.md`, Review.
- F127 (*Keep mine*) goes in `_Review`'s `compared != null` block and
  should gain `depends_on: B079`, as the plan says; its "reads as
  trashed" criterion is covered here.
