# Log

## The two enums were one enum, and the notice keeps it

`30-plan.md`'s last risk asked this to be decided early and said which in the
result. Decided: **one enum, moved rather than duplicated.**
`NoteCopyCause` already existed on `NoteCopyNotice` with exactly the two
values the record wanted, so it moved to `notes/domain/note_copy_cause.dart`
and both the notice and the payload read it. The coupling the risk warned
about is real but the wrong way round: the notice's cause *is* the copy's
cause, so two of them drifting would be a bug rather than a feature. What the
move added is a `wireName` per value, so the payload's spelling is stated
once and renaming a Dart member is not a wire change.

An unknown cause reads as **absent** rather than throwing, and is therefore
dropped if this device later edits the note. That is a real cost and it is
written on the enum: the field is a marking, and quarantining a note over one
would cost the user their text to say nothing they could not already see.
ADR-0026 §3 leaves a later writer the `minWrite` lever if the trade ever
inverts.

## `Note.fromJson` was dead, and carrying the new fields made it a trap

`Note` declared `fromJson` and a generated `.g.dart` part; nothing in `lib/`
or `test/` ever called either. Carrying `copyCause` and `forkedFrom` on it
would have needed a second, unread JSON spelling of the cause vocabulary
(`json_serializable` writes enum members by Dart name) and a converter or an
exclusion for `ForkOrigin`. Both would have been machinery with no reader
that a future caller could believe. The serialization was removed instead —
two lines and a generated file. It is a deletion this change caused rather
than a cleanup done in passing, but it is the one thing here that went beyond
what the plan listed.

`ForkOrigin` gained value equality in the same pass, and that one is
load-bearing: it now rides on `Note`, which `watchNote` deduplicates on and
which the list's height memo is keyed on. Compared by identity it would have
made every re-emission of an unchanged note look like a change.

## What the plan expected to build and did not have to

`30-plan.md` said the local index for "what forked off this note" does not
need building because the columns are already there. True, and it went
further: the whole marking is one left self-join over `notes`, so *both*
halves of the rule — a copy's own mark and its counterpart's — come out of a
single watched query. Reading them as two queries would have let a card show
a marker for a counterpart another query had already seen trashed.

## Where the plan was wrong

**The marker rule in step 2 unmarks a copy whose counterpart is gone.**
Under it, an `edited_in_two_places` copy whose original was trashed or purged
keeps a cause nothing can ever clear and shows nothing — while step 4 asks
for exactly that case to degrade to the copy alone and explain itself. The
rule built is: *a copy is marked while its cause is set*, and *the note it
forked off is marked while that copy is live*. Every consequence the plan and
the design note wanted still holds — keep-one clears both marks by trashing
the copy, and the trash's undo brings them back — and the degraded case is
reachable rather than stranded.

## Two widget-test rules that cost time

`watchCopyMarks().first` deadlocks against the fake clock, like every drift
stream in a widget test (`frontend/CLAUDE.md`). The first draft of
`conflict_review_screen_test.dart` used it in its fixtures and failed 14 of
14; the fixtures read the `copy_cause` column directly instead.

And the review screen rendered a `CircularProgressIndicator` for its `gone`
state, which animates forever, so every `pumpAndSettle` after a resolution
timed out. It renders nothing there now — the screen is on its way out, and a
widget that animates forever is one no caller can wait for.

## The title's fifteen call sites

Three test files identified a copy by `notesTitled('Conflicted copy: …')` and
used that helper for nothing else, so the helper itself became
`copiesTitled`, selecting on the cause as well as the title. That is a better
assertion than the old one: it checks both that the copy is marked and that
its title is the user's own, unchanged.

`backend/tool/smoke_test.py` turned out not to mention conflict copies at all
— the risk list expected it might. `tool/golden_path_check.py` names the note
columns it reads and reads none of the new one, so it does not go stale.
