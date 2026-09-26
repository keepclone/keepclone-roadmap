# Plan

## Analysis

Read at 63f37ef.

```yaml
the screen: mobile/lib/sync/copy_review_screen.dart
  _body:            copy null or trashed -> _NoticeAlone (Dismiss this
                    notice -> _acknowledge); else _Review
  _Review._compared: the note, where it read and is out of the trash;
                    null for NoSuchNote and for a trashed note
  _Review._aloneBecause: copyAloneExplanation (NoSuchNote) or
                    copyOfTrashedNoteExplanation (in the trash)
  _Review.build:    ONE _Outcome(keepBothLabel) always; its explanation
                    switches to keepBothAloneExplanation where
                    compared == null; Keep the copy / Keep the note only
                    where compared != null
  _keepBoth:        presence.acknowledge(copyId); says bothNotesKept
                    only where _comparedOf(_account) != null (F127)
  _acknowledge:     presence.acknowledge(copyId), says nothing
words: mobile/lib/sync/copy_words.dart
  keepBothLabel, keepBothAloneExplanation ("The copy stays as a note of
  its own, and the banner stops coming back.")
the banner: mobile/lib/sync/widgets/copy_notice_banner.dart
  copyNoticeSentence(cause) + Review / Not now; names no outcome
```

What the core lets the review do over a lone copy
(`core/crates/keepclone-core/src/application/messages.rs`,
`application/rows.rs`):

```yaml
AcknowledgeNotice{copy_id}: deletes the notice row and nothing else;
  the copy already IS an ordinary note (ADR-0027 2026-09-24: the
  marking is the notice). Refuses NoSuchNotice for a copy no notice
  names. This is "end the notice, keep the copy as a note": no core
  command is missing.
KeepCopyContent{copy_id}: refuses NoSuchNote / NoteInTrash naming the
  note: nothing to land on. Not offered alone (F127, unchanged).
Trash{copy_id}: would delete the only survivor; not offered (V2).
Notice: note_id, copy_id, cause; nothing says present/trashed/gone —
  the screen's own reads of note_id answer that (NoSuchNote / trashedAt).
DeletedElsewhere: its note is purged, so it ALWAYS reads NoSuchNote;
  B088 makes no copy for a note in this device's trash, so a trashed
  original is a Horizon case only.
```

The old client (`frontend/lib/notes/presentation/conflict_review/`):
the copy alone ("dangling": the original trashed or purged, either
cause) was its own screen, title "About this note", the cause's
explanation, the copy's card headed "Your edit", and one button,
*Got it* (`acknowledgeDanglingLabel`), which only took the marking
off (`acknowledge() => keepBothOf(copyId)`). No Keep both, no delete,
no restore. Keep has no such surface.

## Screen states (SC)

```text
two notes (unchanged)       copy alone: note gone       copy alone: note trashed
                            (DeletedElsewhere always,   (Horizon only)
                             Horizon on NoSuchNote)
+----------------------+    +----------------------+    +----------------------+
| The kept copy        |    | The kept copy        |    | The kept copy        |
| lead(cause)          |    | lead(cause)          |    | lead(horizon)        |
| [copy] [note]        |    | copyAloneExplanation |    | copyOfTrashedNote... |
|                      |    | [copy]               |    | [copy]               |
| [#### Keep both ###] |    | [##### Got it #####] |    | [##### Got it #####] |
| [  Keep the copy   ] |    | stays a note of its  |    | stays a note of its  |
| [  Keep the note   ] |    | own; banner stops    |    | own; banner stops    |
+----------------------+    +----------------------+    +----------------------+
                            AcknowledgeNotice, pop, nothing said (both)
```

"Got it" is R1's recommendation (10-description.md); the plan is the
same for either label, which is one constant.

## Open to veto (defaults taken)

- **V1 — the trashed original takes the same one button as the gone
  note.** One note on screen, the same command, the same result; the old
  client's dangling screen covered both; the explanation above already
  says to restore the note to compare. Alternative: keep *Keep both*
  there (both notes exist; B079's V5).
- **V2 — no "Delete this copy" beside it.** The old client offered one
  action; the copy is an ordinary note the list and editor already
  trash, and over a DeletedElsewhere copy it is the only survivor of the
  person's edit. Alternative: add it as Trash{copy} then AcknowledgeNotice
  with "Copy moved to trash" and Undo, as *Keep the note* does.
- **V3 — nothing is said after it**, as today for the lone Keep both
  (F127's deviation): the screen told the person everything before the
  press. Alternative: a snackbar ("Kept as a note").
- **V4 — the banner, the title "The kept copy" and the lead stay.** The
  banner names no outcome; the lead is B125's. Alternative: the old
  client's title "About this note" where the copy is alone.
- **V5 — the explanation under the button is today's
  keepBothAloneExplanation, renamed with its label.** True in both
  alone cases. Alternative: a sentence per case.

## Implementation strategy

The lone case gets its own outcome in `_Review`: where `compared` is
null, one filled `_Outcome` with the new label and explanation, wired
to the screen's existing `_acknowledge`; where it is not, the three
outcomes exactly as today. `_keepBoth` is then drawn only beside two
notes; its snackbar guard stays (it is evaluated at press time and
costs nothing). No new command, no presence change, no core change.

Rejected: switching the label inside the one Keep both `_Outcome` (keeps
`onKeepBoth` named for an outcome that is not Keep both there); reusing
*Dismiss this notice* (that is the copy-gone screen, where there is no
note to keep; R1 option C if the maintainer wants it); "Keep the copy"
wording (already names KeepCopyContent on the same screen, the opposite
effect).

## Files to modify

```yaml
mobile/lib/sync/copy_words.dart:
  the lone copy's label (R1) and explanation (keepBothAloneExplanation
  renamed with it), with a comment: why the label differs where the copy
  is alone (one note on screen; "both" names a note the reader cannot
  see) and that it is the old client's
mobile/lib/sync/copy_review_screen.dart:
  _Review: an onAcknowledge callback; the lone outcome where compared is
  null, the three where it is not; _body passes _acknowledge; the class
  doc's outcome paragraph and _acknowledge's doc say the lone copy
mobile/test/sync/copy_notice_test.dart:
  the fake honest on AcknowledgeNotice; the alone tests re-pointed; new
  tests below
mobile/doc/architecture/sync.md:
  "The copy the core kept": the outcome table gains the lone copy's row;
  the read table's two copy-alone rows name the new button; the
  "Wherever the copy stands alone" sentence and the "Both notes kept"
  sentence say the lone copy has its own button
```

## Task checklist

1. Baseline: `fvm flutter test` count and `fvm flutter analyze` clean
   at the base.
2. Make the fake honest: `_World`'s AcknowledgeNotice (and the
   acknowledge inside KeepCopyContent) refuses `NoSuchNotice` for a copy
   `notices` does not hold, as `rows.rs` `acknowledge_notice` does. Any
   test that then fails pressed an acknowledgement without its notice:
   seed the notice, never loosen the fake.
3. Write the tests below, see the lone-copy ones red at the base.
4. Words, then the screen, then the doc.
5. The done gate; the greps.

## Tests (claims, in `copy_notice_test.dart`)

- A DeletedElsewhere review shows the new label and no *Keep both*
  (red at the base).
- A Horizon review whose note answers NoSuchNote: the same.
- A Horizon review whose note is in the trash: per V1 (the new label, no
  *Keep both*), beside `copyOfTrashedNoteExplanation`.
- Pressing the lone button sends AcknowledgeNotice for the copy and no
  Trash, KeepCopyContent or Restore, closes the review, says nothing,
  and the banner no longer shows the notice.
- The two-note review still reads *Keep both*, *Keep the copy*, *Keep
  the note* top to bottom, and the new label is not on it.
- A note trashed or purged elsewhere while the review is open redraws
  to the lone button (the existing redraw tests, re-pointed from
  `keepBothLabel` to the new label where they assert the alone case).

## Boundaries

- `_finish` and its refusal arms: untouched (B123 closes on
  `NoSuchNotice`, B124 adds Keep the note's re-read; either may land
  first).
- `copyReviewLead` and `copyReviewTitle`: untouched (B125, V4).
- `_keepBoth`, `_deleteTheCopy`, `_keepTheCopy`, `_namesEitherNote`,
  `_sayCopyTrashed`, `_restoreCopy`: unchanged; the two-note screen is
  pixel-for-pixel today's.
- `_NoticeAlone`, `dismissTheNoticeLabel`, `copyIsGoneExplanation`:
  unchanged (the copy-gone case is not this task's).
- `copy_notice_banner.dart`, `sync_presence.dart`, `lib/core/`, `core/`,
  `frontend/`, `test/support/fake_core_client.dart`: not touched.
- No ADR edit: ADR-0027 already says the review "shows the copy alone
  with an explanation rather than a comparison" and names no button.

## Definition of done

```sh
cd mobile && fvm dart format .       # 0 changed
cd mobile && fvm flutter analyze     # No issues found!
cd mobile && fvm flutter test        # all green, baseline + the new tests
grep -rn "keepBothAloneExplanation" mobile/lib mobile/test   # nothing
grep -n "the copy alone, and Keep both" mobile/doc/architecture/sync.md
  # nothing (the two read-table rows name the new button)
git diff --stat <base> -- core frontend mobile/lib/core mobile/packages  # empty
```

Phone (maintainer's batch; two signed-in clients on one account):

```yaml
1_deleted_elsewhere: phone offline; open note N, type a word, leave.
  Second client: trash N, delete it forever. Phone online, pass runs.
  Expect: banner "A note you had changed here was deleted on another
  device..."; Review -> the copy alone, the deleted-elsewhere lead and
  copyAloneExplanation, ONE button with the new label, no Keep both.
  Press it: the list, nothing said, the banner gone, the copy in the
  list as an ordinary note. Restart the app: no banner.
2_largest_font: the same screen at the largest font scale, readable.
not_on_a_phone: the trashed-original case needs a device back past the
  horizon; the widget test stands in.
```

## Relation to B123, B124, B125

```yaml
B123: leaves. Its NoSuchNotice close lives in _finish, which the lone
  button reaches through _acknowledge like every other outcome; it
  covers this button without a change here.
B124: leaves its code (_deleteTheCopy); touches one word of its AC
  (see Risks).
B125: leaves the lead; its "the alone case: no ending, or one naming
  the single way out" names this task's label if it lands second.
```

## Risks

- The honest fake turns a test that never seeded its notice red: shows
  as "This copy has already been dealt with." in a failure; the answer
  is seeding it (step 2).
- B124's acceptance criterion says a trashed note redraws to "the copy
  and *Keep both* only"; after this task that reads "the copy and its
  one button". B124's text needs that word changed by whoever lands
  second (the lead's, not this task's file).
- B125 decides the lead's ending for the alone case; if it names the
  single way out, it names this task's label.
