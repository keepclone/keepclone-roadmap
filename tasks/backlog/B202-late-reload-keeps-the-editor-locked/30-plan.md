# B202 plan

Prepared 2026-10-18 at main `f435e901`. Mobile only: no core, message
or binding change. Every open question is closed by a default below;
none carries a signal. No ADR changes: the lock trap in
`mobile/doc/architecture/editor.md` already says only `_show` clears
the lock and nothing asks for a read after the first draw; this task
makes the reconcile honour it.

## Open to veto

| # | Default | Why | The other choice |
|---|---|---|---|
| 1 | One check in `_reconcileNow`, after its awaits and before the generation check: `_closed`, `_gone` or `unreadable` returns without drawing. The branch in `_burstSentAgain` that did this for a kept burst only (`if (unreadable \|\| _gone) return true;`) is removed, and its doc sentence moves to the new check. | `_burstSentAgain` has one caller, right after the check, so the branch can no longer be reached. One guard for every cause is what the lock trap describes. Before the generation check, so a locked editor is not left owing a read (`_lock` clears `_reconcile`). | Leave `_burstSentAgain` as it is: no lines shared with `B200`/`B201`, but a branch nothing reaches. |
| 2 | The check covers a note found gone too. | The removed branch covered it for a burst. Without it, a burst whose read lands after the note was found gone would be sent again into a gone note. The screen closes on gone, so nothing else a person sees changes. | Check `unreadable` only and keep the gone branch in `_burstSentAgain`. |
| 3 | B202 covers only a read sent before the lock. `refresh` (repaints runs, never clears the lock) and the acts that ask a read after a lock stay `T113`'s (backlog, no milestone). | `T113` invites B202 to take it in, but it changes what reads acts send, which is more than this fix in v2.1, and nothing a person sees depends on it. | Take `T113` in: guards in `_wants` and `refresh` too. A larger change in a milestone that admits only the fix. |
| 4 | `open()` is not guarded. | It is Try again before the first draw: its draw is what clears a lock from the first read. Nothing else can lock while it is out, since nothing takes edits before the first draw. | Guard it too: Try again would never open the note. |
| 5 | Proof: one editor test per cause that unlocks today (trouble, refused read) and one for gone, in the existing groups, plus one screen test for trouble. | The lead prefers widget tests; the screen claim is the one a person sees (sentence, read-only field). The editor tests pin each cause cheaply. | Editor tests only, as the first draft's criteria said. |
| 6 | No `depends_on` on `B200` (in progress) or `B201` (ready). Whoever lands later rebases; the shared lines are a doc comment and three lines of `_burstSentAgain`, and a paragraph of `editor.md`. | Both their plans keep `_burstSentAgain`'s lock and gone guards unchanged, so the conflict is in the text only, not in the decisions. | `depends_on: [B201]`, which orders all three and delays this one behind both. |

## Analysis

### What the code does today (f435e901)

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  1037-1047 _reconcileWhenReady: never starts a reconcile while
            unreadable, gone or closed - so a reconcile that draws on a
            locked editor was always started before the lock
  1049-1104 _reconcileNow:
    1064-1066 awaits Note, then _answeredNow (a ResolveCaret on a
              checklist whose last answer decided the caret) and
              _resolvedCaret (a ResolveCaret whenever an anchor is held)
    1067-1073 the comment and `if (_closed || _writeRefusal != null)`
    1074-1082 the generation check: re-wants the reason and returns
    1086-1089 _burstSentAgain, then _show
  1106-1162 _burstSentAgain; doc 1123-1126 "A read landing on a locked
            editor draws nothing"; body 1136-1138 the lock/gone branch,
            reached only when a burst is kept (1133-1135 return first)
  1239-1268 _show: clears _readRefusal, _writeRefusal, _trouble,
            _refusedAnAct, the burst
  1301      _showBody holds the caret on every draw: _anchorId is
            usually set, so _resolvedCaret usually sends a ResolveCaret
  1512-1582 _readRefused, _cannotRead, _cannotWrite, _inTrouble, _lock:
            _lock clears _reconcile and puts the fields back (which
            moves the generation only when a value crossed the lock)
  2181-2205 refresh: sets _note and repaints runs; never clears the lock
  2373-2387 _changed: does not count in _inFlight, so a reconcile runs
            while a pin or a label is out
```

So the reconcile's `ResolveCaret` is sent after anything the person did
while its `Note` was out, and is answered after it. If that answer
locks the editor and moves nothing the generation counts, the
reconcile goes on to `_show`, which clears the lock. The sequence
diagram is in `10-description.md`.

Which locks reach the draw today:

```yaml
write refusal: guarded at 1071 (B156); test 2881 is green
kept burst:    guarded at 1136 (B152); test 1026 is green
trouble:       unguarded. With the real client, CoreUnavailable fails
               the later ResolveCaret too, which locks and draws
               nothing; CoreAnsweredOtherwise on one command does not.
               The test fakes can stage either on one command only
refused read:  unguarded. Reached when the act's own refresh is
               refused while the reconcile still has a ResolveCaret to
               send after it (two on a checklist)
gone:          unguarded with no burst; invisible, the screen closes
```

### Where B202 stops

```yaml
B203 (backlog): a hold refused for the view just handed over asks no
  more reads - _holdRefused, _holdFailed, _holdCaret. B202 touches
  none of them, and does not touch _show, which B203 may.
T113 (backlog, no milestone): a read asked after a lock (refresh in
  _styled and _picture, _wants after _checklist and restore). B202
  guards only the reconcile's read already out.
B200 (in progress) and B201 (ready, after B200): _burstSentAgain's
  doc and its handing-over lines 1139-1151; editor.md 360-373 and
  409-412. B202 shares _burstSentAgain's doc 1123-1126 and body
  1136-1138, and editor.md 402-407 (the paragraph between theirs).
```

## Implementation Strategy

1. `_reconcileNow`: widen the check at 1071 to `_closed`, `_gone` or
   `unreadable`, kept before the generation check. Its comment says
   why for every cause: the read was sent before the lock, and drawing
   it would clear the lock and write the fields the lock keeps.
2. `_burstSentAgain`: remove the branch at 1136-1138 and the doc
   paragraph at 1123-1126; the claim now lives at step 1.
3. Doc comments that say a read clears the lock (`readRefusal` 338-347,
   `unreadable` 360-366, `trouble` 396-406, `_readRefusal` 233-236):
   each stays true — a read that answers clears it only through `open`,
   before the first draw. Fix only what is no longer true.
4. `mobile/doc/architecture/editor.md`: in the lock section, the
   paragraph "The lock is a state beside `trashed` and `gone`"
   (1101-1112) says that a reconcile read already out when any cause
   of the lock lands — or when the note is found gone — draws nothing
   and leaves the lock, and why (its `ResolveCaret` is answered after
   what the person did meanwhile). The third cause's sentence
   (1178-1180) keeps its own reason (the session's unstored text) and
   points to it. The resend trap's paragraph (402-407) stays true;
   shorten it to point to the lock section if it now repeats it.

Rejected on the way: a lock counter compared after the awaits, as the
generation is (more state for what one predicate already says); moving
the check into `_show` (it would stop `open()`'s Try again, and
`_show` is shared with `B203`).

## Files to Modify

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  _reconcileNow's check and comment; _burstSentAgain's branch and doc;
  the lock getters' docs where step 3 finds one untrue
mobile/test/notes/editor/open_note_editor_test.dart:
  groups 'a core that stops answering after the draw locks the editor'
  (2261), 'a read no second read cures ends the asking' (2097),
  'a note gone from the account ends the asking' (1925)
mobile/test/notes/editor/note_editor_screen_test.dart:
  the lock's group (the tests around 283)
mobile/doc/architecture/editor.md:
  the paragraphs in step 4
```

## Task Checklist

1. Check the assumptions below against the tree; record a broken one
   in `40-log.md`.
2. Write the claims below as tests; run them at the base and record
   which are red.
3. Steps 1-2 of the strategy.
4. Steps 3-4.
5. The gate; record each red claim's mutation in `40-log.md`.

Claims each test must prove. The executor picks the staging and the
mutation. Use the file's `_Core` (over `WithholdingCore`, which answers
in send order as the bridge does) and the screen's `_Note`; refuse only
what the core refuses (T083). A trouble that lets a later command
answer is `CoreAnsweredOtherwise` on one command, or the fake's
`stopsAnswering` for one command kind, as test 1026 already does; say
in a comment which real case it stands for.

```yaml
editor (open_note_editor_test.dart):
  trouble lands while the reconcile's read is out; the read answers:
    still unreadable, trouble kept, body/title/shownBody unchanged,
    refusedAnAct unchanged. Red at the base
  a refused read locks while the reconcile's read is out (same
    shape): still unreadable, readRefusal kept, fields and refusedAnAct
    unchanged. Red at the base if the order can be staged; if it
    cannot, say why in 40-log.md
  the note is found gone while the reconcile's read is out, with a
    kept burst and without: nothing is sent again, the fields are not
    written
  after any of these, no read is sent and none is owed
    (pendingReconcile is null)
  still green: 2881 (write refusal), 1026 (burst on a lock), 992 (a
    burst of a gone note), every test in the groups at 345 and 771
screen (note_editor_screen_test.dart):
  a lock by trouble lands while a reconcile's read is out; after the
    read answers, the lock's sentence is the one on screen, the field
    still shows the person's text, and a typed character is not taken.
    Red at the base
  still green: Try again before the first draw opens the note
```

## Boundaries

- **`open()` is not guarded.** It is Try again, and its `_show` is what
  clears a lock from the first read.
- **`_show` is not changed.** `B203` may touch it; a guard there would
  also stop `open()`.
- **`refresh`, `_wants`, `_checklist`, `restore`, `_styled`,
  `_picture` are not changed.** Reads asked after a lock are `T113`'s.
- **The hold path is `B203`'s**: `_holdCaret`, `_holdFailed`,
  `_holdRefused`, `_holdInTrouble` stay as they are.
- **`_burstSentAgain`'s decisions stay**, apart from removing the one
  branch step 2 names: which bursts are sent again, which are handed
  over, the bound (`_resentAgainst`), the trash. `_typedIn` and
  `_unplaced` are `B200`'s and `B201`'s.
- **The generation check stays as it is**, after the new check.
- **No sentence and no screen code changes.** `note_editor_screen.dart`
  and `widgets/` are read, not edited.
- **No core, message or binding change**: nothing under `core/`,
  `mobile/packages/`, `mobile/lib/core/`.
- **`test/support/` is not changed.** Staging that needs more than the
  file's own fake goes into that fake, not the shared one.
- **Nothing new a person can do** (v2.1).

## Definition of done

Product checks (`doc/toolbox.md`, `mobile/CLAUDE.md`):

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
```

Assumptions about the tree at `f435e901`. The executor checks them
before the first edit (`B200` may have moved the line numbers):

- `_reconcileNow` is the only caller of `_burstSentAgain`, and calls it
  with no await between the check at 1071 and the call.
- `_reconcileWhenReady` refuses to start while `unreadable`, `_gone` or
  `_closed`, so every reconcile that meets a lock was started before
  it.
- `_show` is called from `open()` and `_reconcileNow` only.
- `_changed` does not count in `_inFlight`, so a reconcile can run
  while a pin or a label is out.
- `_Core` in the editor test wraps `WithholdingCore`, and `stopsAnswering`
  takes a predicate, so one command kind can meet trouble while later
  commands answer.
- The screen test has `_pumpPushed(..., core:)`, `_lockElsewhere`, and
  the sentences `_cannotBeRead` and `_coreStopped` as constants.

## Risks

- **The refused-read order may not stage** with the fakes as they are
  (it needs a second `ResolveCaret` after the refresh's read). What
  shows it: the claim stays green at the base. Then the trouble claim
  carries the proof and the log says why.
- **A merge with `B200`/`B201`** in `_burstSentAgain`'s doc and in
  `editor.md` near 402. Text only; their plans keep the lock and gone
  guards' decisions.
- **A test that relied on the late draw.** If an existing test expects
  a locked editor to come back after a reconcile, it was asserting the
  defect. What shows it: a red test outside the new claims; its intent
  goes in `40-log.md` before it is changed.
