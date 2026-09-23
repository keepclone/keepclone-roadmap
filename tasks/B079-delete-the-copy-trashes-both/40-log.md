# Log — B079

## Plan against `09c7c8f` (roady: plan older than F139's result)

Every seam the plan names holds at `09c7c8f`; the drift is in line
numbers of the doc and one fixture detail, none in shape:

```yaml
copy_review_screen.dart: ":73-76, :96, :127-136, :146, :168, :185-193,
  :207-210 — all exact"
copy_words.dart:40-46: exact
status_fixture.dart:85 aNote: exact; F139 had already added
  `trashedAt: null` as a literal, not a parameter — made it one
Note.trashedAt: generated, PlatformInt64? (an int in the VM tests)
sync.md table: at :263-277, not :265-269
OpenNote on an open note: Done, no refcount — the re-read relies on it
events: CoreEvent_NoteChanged{noteId, origin}; Origin_Remote carries
  nothing, Origin_Local a commandId (the editor filters on sentIt)
```

F139 changed nothing the plan leans on beyond giving it the field.

## Baseline (before the first edit)

```text
fvm dart format .     Formatted 176 files (0 changed)
fvm flutter analyze   No issues found!
fvm flutter test      +1131: All tests passed!
grep trashedAt copy_review_screen.dart                 0
grep copyOfTrashedNoteExplanation copy_words.dart      0
grep CoreEvent_NoteChanged copy_review_screen.dart     0
grep "in the trash" mobile/doc/architecture/sync.md    0
git status core frontend mobile/lib/core mobile/packages  (empty)
```

## Seen red (words in place, screen untouched)

```text
where the copy stands alone, Keep both promises no second note [E]
a note in the trash leaves the copy and Keep both only, ... [E]
a copy in the trash leaves the notice and the way to stop it ... [E]
a note trashed on another device while the review is open ... [E]
a copy trashed on another device while the review is open ... [E]
+15 -5: Some tests failed.
```

`a live note beside a live copy …` is today's behaviour and passes on
the old screen by design; `a remote change after the review is closed
…` cannot fail before a subscription exists — both are red under their
mutations below.

## Mutations (each repeated after the change, file restored after)

```text
drop the note's trashedAt from the predicate  -> trash row, remote-trash row red
show copyAloneExplanation for a trashed note  -> trash row, remote-trash row red
predicate always false                        -> live row (+4 existing) red
drop the copy's trashedAt test                -> trashed-copy rows red
drop the subscription                         -> both remote rows red
match copyId only                             -> remote note-trash red
match noteId only                             -> remote copy-trash red
leave the subscription uncancelled            -> closed-review row red
```

## Folded in by the lead

- The copy-alone *Keep both* sentence ("Both stay as separate notes")
  was untrue with one note on screen. The old client offered *Got it*
  there with no sentence ("only stops the app saying it again"); the
  new `keepTheCopyExplanation` says that in this app's terms: "The copy
  stays as a note of its own, and the banner stops coming back." It is
  used in both copy-alone cases (NoSuchNote and trashed). The label
  stays *Keep both* (V5).
- F127's *Keep mine* is not built. The outcomes that act on both notes
  are drawn inside the one `compared != null` block of `_Review`, which
  is where a third button goes.

## Judgement calls

- Plan's "no spinner on a re-read, none while `_acting`": read as no
  spinner in either case. A re-read runs even while an outcome is in
  flight — `_acting` keeps the buttons disabled across it, and a
  refused outcome then stands over a fresh answer rather than a stale
  one.
- The race (Risks): a counter; a read that finishes after a newer one
  started draws nothing. Not tested — the fake answers synchronously, so
  two reads cannot interleave without a new seam in the fake.
