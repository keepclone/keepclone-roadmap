# Plan — B133

Planned against `main` at `26eabe0`. Line numbers are at that commit.

## Analysis

Ranked by what the person sees.

```yaml
1_the_read_loop (mobile, the cause):
  open_note_editor.dart:641-689 _reconcileNow: OpenNote (651, notOpen
    only) and Note (655) inside one try; a CoreRefused (674-675) goes to
    _afterRefusal; the finally (679-688) calls _reconcileWhenReady
  open_note_editor.dart:909-931 _afterRefusal: NoSuchNote naming this
    note -> _goneForGood (B119); NoteNotOpen -> notOpen; ViewOutOfDate
    and `_ =>` (927) -> refused; then _reconcileWhenReady (930)
  open_note_editor.dart:630-639 _reconcileWhenReady: gates on _closed,
    _gone, _reconciling, _reconcile == null, _inFlight — nothing on a
    read that was refused, so `_ =>` asks the same read again at once
  open_note_editor.dart:252-269 open(): a refused first read takes the
    same path (263-264); isOpen stays false, trouble stays null, so the
    screen's "could not be opened" (note_editor_screen.dart:450) never
    shows and the fields sit empty and locked while the loop runs
  open_note_editor.dart:1394-1416 refresh(): the same, from a repaint
  probe: 500 refusals of Note -> 501 reads, for Internal, NoAccount,
    AccountNotOpen and SignedOut alike, and for a first read

2_the_hold_loop (mobile, the same defect through a read that answers):
  open_note_editor.dart:594-607 _holdCaret: onError -> _afterFailure
    (900-907) -> _afterRefusal -> wants `refused` -> one read
  open_note_editor.dart:714-738 _show -> _showBody (771) / _showRows
    (799) hold the caret again after every draw; a hold refused for a
    reason the read does not change (Internal; OffsetOutOfRange from an
    off UTF-16 mapping) is refused again: read, draw, hold, refused ...
  probe: HoldCaret refused 500 times, Note answering -> 501 reads, for
    Internal and OffsetOutOfRange

3_nothing_said:
  note_editor_screen.dart:450 _couldNotOpen reads only `trouble`;
    454-455 _onDisabledTap and 582-591 the note's tap answer only the
    trash; nothing listens for a refused read (the two listeners at
    124-125 follow `trashed` and `gone`)

4_what_is_right_already:
  acts (Edit via _sendEdit 531-548, _operation 1420-1442, _picture
    1489-1521, _rewind 1532-1549, _changed 1553-1562) refuse into
    _afterRefusal and want ONE read; each is started by the person, so
    they are bounded by what the person does. The read they ask for is
    where the loop starts, and that is what changes
  _resolvedCaret (693-706) catches its own refusal; readAgain
    (1379-1388) and _holdsNoPicture (323-337) read once and swallow
```

### Which refusals the core gives the editor

The core's commands the editor sends are `OpenNote`, `Note`, `Edit`,
`Undo`, `Redo`, `HoldCaret`, `ResolveCaret`, the meta writes and
`CloseNote`. None touches the server, so the network refusals are
never answered to them; every command first passes the session's phase
gate (`session.rs:118-120`, `153-186`), and every account error falls
through `editor_failure` (`editor.rs:809-853`) to `refusal`
(`application.rs:796-812`), whose floor is `Internal`.

| Failure | Answered to | Cured by | Today | B133 |
|---|---|---|---|---|
| `ViewOutOfDate` | Edit, HoldCaret | a read (hands over the view) | one read | same |
| `OffsetOutOfRange`, `NoSuchLine`, `NoSuchGap` | Edit; HoldCaret (Offset…) | a read, for an act; nothing, for a hold | one read; **loop** on a hold | act: same; hold: asks nothing |
| `NoteNotOpen` | Note, Edit, HoldCaret, ResolveCaret, Undo/Redo | a reopen | reopen + read | same, once: a read refused `NoteNotOpen` right after a reopen that answered is not cured by another |
| `NoSuchNote` (this note) | OpenNote, meta writes | nothing: ends the editor (B119) | close | same |
| `NoteInTrash` | Edit, Undo/Redo, meta writes | a read, which draws the lock (F140) | one read -> lock | same |
| `NoSuchAnchor` | ResolveCaret | nothing needed | swallowed | same |
| `PictureTooLarge`, `…TooManyPixels`, `…Unreadable` | Edit (AttachPicture) | nothing needed: wrote nothing | answered | same |
| `BlobNotYetStored`, `BlobDeleted`, `BlobAddressMismatch` | Edit (pictures) | a read, for an act | one read | same |
| `Internal` | anything: a record that would not read or write; a session holding no database (`session.rs:504-508`) | nothing the editor does | **loop** on a read or a hold | read: stop, lock, say; hold: asks nothing |
| `NoAccount` | anything, once the phase left open: the person's sign-out, the server's drop (`session.rs:370-403`) | signing in, outside the editor | **loop** on a read | read: stop, lock, say |
| `AccountNotOpen` | anything, while enrolled and not open | opening the account, outside the editor | **loop** on a read | read: stop, lock, say |
| `SignedOut`, `Offline`, `ServerUnavailable`, `UpgradeRequired`, `AccountFull`, and every other variant | not answered to these commands today | — | **loop** if ever answered to a read | read: stop, lock, say |

So the rule is by **which ask** was refused, and bounded by
construction for a failure the core adds later:

```yaml
a refused act (Edit, Undo, Redo, a meta write, a picture):
  unchanged — NoSuchNote(this) ends; NoteNotOpen reopens; anything else
  asks one read, because the field shows what the note does not have
a refused read (the first read, the reconcile's OpenNote and Note, a
  repaint):
  NoSuchNote(this) ends (B119); NoteNotOpen reopens, unless this read
  followed a reopen that answered; anything else: the editor cannot
  read its note — stop asking, lock, say why
a refused hold:
  NoSuchNote(this) ends; NoteNotOpen reopens; ViewOutOfDate asks a
  read; anything else asks nothing — the field keeps the caret it
  draws, as a refused ResolveCaret already does (703-704)
```

**Message change: no.** Nothing new is read off the wire; no
`messages.rs`, bindings or `packages/keepclone_core` change, and no
core change of any kind.

**The old client** (read-only reference) neither looped nor locked:
its note watch has no `onError`
(`frontend/lib/notes/domain/editor_session.dart:58`), a failed write
is logged and dropped (`:396-407`), and a note that vanished leaves the
last state on screen (`:322-331`). A fault kept the editor editable and
silent. Nothing to carry over; a lock with a sentence is new here.

**Google Keep: unverified.** How Keep answers a note it cannot load
was not observed on a device for this task, and nothing claims it.

## Implementation Strategy

```text
SD — B133, the editor's read refused with a refusal no read cures (the default)

person          OpenNoteEditor + NoteEditorScreen               core
  | types 'x'     |                                               |
  |-------------->| Edit x (unawaited) ------------------------->| Refused(Internal | NoAccount)
  |               |<---------------------------------------------|
  |               | [act refused] refusedAnAct; wants ONE read    |
  |               | Note n -------------------------------------->| Refused(same)
  |               |<---------------------------------------------|
  |               | [cannot read] the refusal is kept;            |
  |               |   no reconcile runs, no send gate passes,     |
  |               |   the fields are put back with no region      |
  |               | screen: keyboard down, strip closed           |
  |<-- snackbar: "This note could not be read, so it cannot be edited.
  |               What you typed last could not be kept."
  |   (NoAccount/AccountNotOpen/SignedOut: "This device is no longer
  |    signed in, so this note cannot be edited. ...")
  | tap the note  |                                               |
  | or a pill --->| the same sentence again; nothing sent         |
  | back -------->| leave(): CloseNote once --------------------->| Done | Refused (swallowed)
  |<-- the screen underneath

variants:
  remote NoteChanged: Note n refused -> [cannot read], no second clause
  first read: OpenNote/Note refused -> "This note could not be opened."
    with Try again (the person's retry: one OpenNote + one Note a tap)
  reconcile after NoteNotOpen: OpenNote Done, Note NoteNotOpen ->
    [cannot read]; no second reopen
  repaint (refresh): its Note refused -> [cannot read] at once
  a hold refused Internal/OffsetOutOfRange: nothing asked, nothing
    said; the field keeps its caret and the editor edits on
```

**The editor keeps the refusal of its read as a state**, beside
`trashed` and `gone`: set by a refused read that no read cures, read
by `acceptsEdits` (false while it is held) and by the gate in
`_reconcileWhenReady` (no reconcile runs while it is held), cleared by
`_show` — a read that answers, which after the first draw nothing asks
for. It is not `_gone` (a gone note is closed; this one is not) and not
`_trouble` (which the screen draws only before the first read, and
whose after-draw case is a finding below). The failure itself is kept
so the screen can choose its sentence; it is logged once by its case,
never with its message.

**One classifier for every read.** `open()`, `_reconcileNow` and
`refresh()` send a refused read through it instead of through
`_afterRefusal`; whether the reconcile had just reopened is what tells
a curable `NoteNotOpen` from one that is not. `_afterRefusal` stays the
acts' path, `_ =>` arm and all. `_holdCaret` gets its own small path
(the hold row above) in place of `_afterFailure` for refusals; a
non-refusal still becomes trouble as today.

**The screen follows the lock as it follows the trash**: a listener
beside `_followTheTrash` and `_closeOnceGone` takes the focus off,
closes the formatting strip and says the sentence once when the lock
lands after the first draw; `_couldNotOpen` also reads the kept refusal
before the first draw; a tap on the locked note or a greyed control
says the sentence again. The sentences live in `say_why_disabled.dart`
beside the trash's and the purge's, with B119's second clause read off
`refusedAnAct`.

Shapes rejected on the way:

```yaml
bounded_retry (N reads, then lock): a count and a timer or a counter
  in the reconcile, N-1 reads that cannot answer, and the cause hidden
  until the Nth; the maintainer's "no retry timer" and U015 own
  escalation
backoff: still asks for what cannot come back, and holds the actor
  every interval for the screen's life
close_like_B119: a transient Internal would throw away the person's
  place in the note for a fault they can do nothing about; a purged
  note has nothing left to show, this one has
trouble_state_only (reuse _trouble): _trouble is drawn only before the
  first read; after it the fields would stay editable and silent
classify_by_failure_for_every_ask (a whitelist of curable variants):
  an Internal on one edit would lock a note whose read still answers;
  by-ask keeps the act's one read, and the read decides
a_fifth_ReconcileReason: the four reasons are the enumerable
  divergence the editor rests on (open_note_editor.dart:24-49); a
  refused read is not a divergence, it is the end of the asking
retry_on_the_next_NoteChanged: a second way in to reading for a state
  nothing in the account announces the end of (a sign-out raises no
  NoteChanged); veto row 6
```

## Files to Modify

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  the kept refusal and its getter; acceptsEdits; the gate in
  _reconcileWhenReady; the read classifier used by open(),
  _reconcileNow and refresh(); the hold's own refusal path in
  _holdCaret; _show clears the refusal; the fields put back when the
  lock lands; one log line by case
mobile/lib/notes/editor/note_editor_screen.dart:
  _couldNotOpen reads the kept refusal too; a listener saying the
  sentence once when the lock lands after the first draw; the note's
  tap and _onDisabledTap say it while locked
mobile/lib/notes/editor/widgets/say_why_disabled.dart:
  the sentence, by cause, with B119's second clause
mobile/test/notes/editor/open_note_editor_test.dart:
  the editor's tests below; its _Core gains a way to refuse reads and
  holds with a chosen failure, capped so a regression fails on a count
mobile/test/notes/editor/note_editor_screen_test.dart:
  the screen's tests below (or a file beside it; the executor's choice)
mobile/doc/architecture/editor.md:
  a section, with a trap block binding open_note_editor.dart and
  note_editor_screen.dart: a read no second read cures locks the
  editor, and a hold asks for a read only when a read cures it; the
  "Command.start closes every editor session" section's last paragraph
  made true (it says nothing else in the failure set is a defect)
mobile/doc/slices/editor/editor.md:
  the trash/purge sentence (46-51) gains the unreadable note
```

## Task Checklist

1. Baseline at `26eabe0`: `fvm dart format .`, `fvm flutter analyze`,
   `fvm flutter test` (count), `cairn arch check` (notices); record.
2. The editor's tests, red first. Each fake refusing "forever" is
   capped, as B119's `goneAnswersLeft` is, so a regression fails on the
   count and the test ends. Each names the mutation a reviewer repeats:
   - (a) after a remote change, a `Note` refused `Internal` forever:
     exactly one read after the event, the editor takes no edit, a
     keystroke sends no `Edit`, nothing is pending. *Mutation:* send the
     reconcile's refused read back through `_afterRefusal` — the read
     count reaches the cap.
   - (b) the same with `NoAccount`, started by a typed character the
     core refuses `NoAccount`: one read after the refused edit, and the
     act is marked refused. *Mutation:* as (a).
   - (c) a first read refused `Internal`: one `OpenNote`, one `Note`,
     the note not open, the refusal kept. *Mutation:* leave `open()`'s
     catch on `_afterRefusal` — the count reaches the cap.
   - (d) a repaint (`refresh`) refused `Internal`: its one read and no
     other. *Mutation:* leave `refresh()` on `_afterRefusal` — a second
     read follows.
   - (e) a reconcile whose reopen answers and whose read answers
     `NoteNotOpen` forever: one reopen, then locked. *Mutation:* drop
     the "just reopened" condition — the `OpenNote` count reaches the
     cap.
   - (f) a `HoldCaret` refused `Internal` forever while `Note` answers:
     one read after a remote change, and the editor still edits.
     *Mutation:* send the hold's refusal back through `_afterFailure` —
     the read count reaches the cap.
   - (g) a `HoldCaret` refused `ViewOutOfDate` once still asks the read
     that cures it. *Mutation:* ask nothing for a hold's
     `ViewOutOfDate` — no read follows.
   - (h) an edit in flight when the lock lands, answered refused after
     it, asks no read. *Mutation:* drop the gate in
     `_reconcileWhenReady` — one more read.
   - (i) a read that answers after the lock (Try again's `open()`)
     clears it and the editor edits. *Mutation:* stop `_show` clearing
     it — the editor stays locked.
   - unchanged and passing: "a session that is not open is reopened
     rather than wedging" (`open_note_editor_test.dart:81`), "a refused
     view is reconciled, and does not loop" (`:738`), the trash group
     (`:778`, NoteInTrash at `:877`), "a note gone from the account ends
     the asking" (`:1166`), `note_purged_elsewhere_test.dart` whole.
3. The screen's tests, red first:
   - (s1) a note drawn, then a remote change whose read is refused
     `Internal`: the fields are read-only, "This note could not be
     read, so it cannot be edited." shows once, and a tap on the Pin
     pill shows it again. *Mutation:* remove the listener — the
     sentence is absent.
   - (s2) a typed character refused `NoAccount`, then its read refused
     `NoAccount`: "This device is no longer signed in, so this note
     cannot be edited. What you typed last could not be kept."
     *Mutation:* always the generic sentence, or never the clause — one
     of the two assertions fails.
   - (s3) a first read refused `Internal`: "This note could not be
     opened." with Try again; with the fake answering, Try again draws
     the note and it edits. *Mutation:* `_couldNotOpen` reads only
     `trouble` — the sentence is absent.
   - (s4) back from the locked editor pops to the screen underneath and
     sends exactly one `CloseNote`. *Mutation:* skip `leave()` while
     locked — no `CloseNote`.
   - unchanged and passing: the trash and could-not-be-read groups in
     `note_editor_screen_test.dart` (`:140`, `:197`, `:217`).
4. Implement the editor, then the screen and the sentences, until 2-3
   are green.
5. Docs: the editor.md section with its trap; the Command.start
   paragraph; the slice page's line.
6. Gates below; `50-result.md` with the proposed commit and the
   findings.

## Boundaries

```yaml
no_core_no_message_change:
  core/**, mobile/packages/keepclone_core and every message stay as
  they are; the classification reads what is on the wire today
nothing_outside_the_editor:
  mobile/lib/sync, mobile/lib/auth and mobile/lib/main.dart are not
  touched. The editor left over the connect screen after the server's
  drop is B069's option (c), not this task
the_acts_keep_one_read:
  _afterRefusal's behaviour for an act is unchanged — NoteNotOpen
  reopens, ViewOutOfDate and `_ =>` want one read; only reads and holds
  stop going through it
B119_unchanged:
  gone, _goneForGood, _closeOnceGone, sayItWasDeletedForever and the
  NoSuchNote arm behave as they do; their tests pass unedited
F140_unchanged:
  trashed, _followTheTrash, sayItCannotBeEdited, sayItWasMovedToTrash
  and NoteInTrash's one read to the lock behave as they do; extending
  the note's tap to the new lock may touch that code, not its outcome
four_reasons:
  ReconcileReason keeps its four values; no fifth for a refused read
no_timer_no_count:
  no Timer, delay or retry counter in open_note_editor.dart — the bound
  is structural (U015 owns escalation)
one_exit:
  leave() and _closeSession stay the only way a session ends; a locked
  editor leaves through them with its one CloseNote
no_trouble_widget:
  _CouldNotOpen is reused as it is; one trouble widget is T063's
trouble_after_draw_unchanged:
  a non-refusal failure after the first draw still goes to _trouble and
  is drawn nowhere — a finding, not this task
frontend_is_read_only:
  git diff 26eabe0 -- frontend is empty
```

## Definition of done

```sh
cd mobile && fvm dart format .       # 0 changed
cd mobile && fvm flutter analyze     # No issues found!
cd mobile && fvm flutter test        # all green; baseline + the new tests
cairn arch check                     # no notice beyond the baseline's

git diff --stat 26eabe0 -- core mobile/packages frontend mobile/lib/sync mobile/lib/auth mobile/lib/main.dart   # empty
grep -n "Timer\|Duration" mobile/lib/notes/editor/open_note_editor.dart   # nothing (empty at 26eabe0)
grep -n "could not be read, so it cannot be edited" mobile/lib/notes/editor/widgets/say_why_disabled.dart   # the sentence
grep -n "no longer signed in, so this note cannot be edited" mobile/lib/notes/editor/widgets/say_why_disabled.dart   # the account's sentence
grep -n "^  [a-zA-Z]*,$" mobile/lib/notes/editor/open_note_editor.dart   # automatic, refused, remote, notOpen — four lines at 26eabe0, still four
```

No device step is expected: on a phone the read is refused this way
only by a core defect (`Internal`) or with an editor left open over a
server's drop (`NoAccount`), which the fakes drive and `B069` owns on
screen. If the maintainer wants one in the phone batch: revoke this
device from another while a note is open, type a character — expect
the account's sentence once, the app responsive, back to the connect
screen.

## Risks

```yaml
a_fourth_read_bypasses_the_classifier: a read added later that catches
  CoreRefused into _afterRefusal reopens the loop; the editor.md trap
  names the rule, and (a)/(c)/(d) show the three that exist
lock_lands_before_the_first_draw: the listener says the snackbar only
  after isOpen; before it, _couldNotOpen draws; shown by s1 and s3
field_shows_a_refused_character: _shown already holds the optimistic
  character when the lock lands, so the put-back keeps it on screen;
  the second clause says it was not kept (s2)
hold_refused_leaves_a_stale_anchor: a refused hold keeps the older
  anchor token; the next resolve spends it or is refused NoSuchAnchor
  and the field keeps its caret (703-704) — the executor clears the
  token if a test shows the older one resolving to a wrong place
sentence_under_a_sheet: a label sheet open over the editor when the
  lock lands hides the snackbar until it closes; accepted
```

## Open to veto

| # | Default taken | Alternative | Why the default |
|---|---|---|---|
| 1 | Stop at the first refused read, lock in place, say why; back is the way out | (a) N reads then lock; (b) close the screen as B119 does | No timer, no hidden cause; a transient fault keeps the person's place, and a purge is the only case with nothing left to show |
| 2 | Classify by which ask was refused: an act keeps its one read, a read ends, a hold asks only for what a read cures | A list of curable failures applied to every ask | An `Internal` on one edit would lock a note whose read still answers; a failure the core adds later is bounded without a new arm |
| 3 | The hold loop is folded in (same title, same spin, probed at 501 reads) | File it as its own task | The Goal "no refusal makes it ask without a bound" is false without it; it is one small path beside the read's |
| 4 | Two sentences: "This device is no longer signed in, so this note cannot be edited." for NoAccount, AccountNotOpen, SignedOut; "This note could not be read, so it cannot be edited." otherwise; B119's clause when an act was refused | One sentence for every cause | Signing in is something the person can do; a defect is not, and saying so is honest |
| 5 | Said once when it locks, again on a tap on the note or a greyed control, as the trash's lock | Said once only | A locked field that says nothing on a tap is the silent refusal the Goal rules out |
| 6 | The lock lasts until a read answers, and after the first draw nothing asks one: back and reopen is the retry | A `NoteChanged` for the note asks one read again | A sign-out raises no `NoteChanged`; a second way into reading for a rare defect is a path to test for little |
| 7 | Before the first read: the existing "This note could not be opened." with Try again | The lock's sentence over empty fields | One screen for "nothing was drawn", and Try again is a retry the person drives |
| 8 | An account gone locks the editor; closing it over the connect screen is B069's (c) | Close the editor on NoAccount here | The route over the connect screen is every pushed screen's problem, and B069 already holds it |
| 9 | Logged once, at warning, by the failure's case and never its message | Not logged | "Never fail silently"; an `Internal` message may carry what a log must not |
