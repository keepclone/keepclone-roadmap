# B203 plan

Prepared 2026-10-18 at main `7d7281fb`. Mobile only: no core, message
or binding change. Every open question is closed by a default below;
none carries a signal. No ADR changes: ADR-0043 r4 (a view number is
never given out twice) is what makes a per-view bound safe, and r5 (the
caret is a marker the core holds) already has the fallback this task
uses — the field keeps the caret it draws when a hold is refused.

## Open to veto

| # | Default | Why | The other choice |
|---|---|---|---|
| 1 | The bound is per view: the editor remembers the view of the last refused hold that asked a read. A hold refused again at that same view asks no read. A refusal at any other view asks its one read, as today. | A correct core never refuses the view it has just handed over twice: views never repeat (ADR-0043 r4), so a read that cures the refusal hands over a new view. Only a faulty core meets the same view again. The same shape as typing's bound (`_resentAgainst`, B152). | One read per draw, tracked from the read to the next draw: more state, tied to the reconcile, which B202 is changing. Or a count or a timer: the project's bounds have neither ("No timer, no count", editor.md). |
| 2 | The bound covers `NoteNotOpen` as well as `ViewOutOfDate`. | A core that refuses every hold `NoteNotOpen` while keeping the session loops the same way: the reopen answers `Done`, the read hands over the same view. A real closed session is reopened at a view past every one drawn before, so the bound never stops a reopen that cures. | `ViewOutOfDate` only, as the first draft's goal said. Leaves the second loop open. |
| 3 | The hold's view is taken when the hold is sent and handed to the refusal, not read from `_view` when the refusal arrives. | The refusal must be judged against the view the hold named. `_view` can move between the two (a draw, a resend). | Read `_view` at the refusal: shorter, and nearly always the same number, but not exactly what was refused. |
| 4 | The first stop in an editor is logged once at warning, by the refusal's case (`CoreRefused`'s `toString`), with its own once-flag. Holds refused as a fault stay unlogged, as today. | A core defect should leave a line in the log the person can send; one line, never a loop of them. No note content (mobile/CLAUDE.md, Logging). | No log, as a hold refused as a fault has none: the stop would leave no trace at all. |
| 5 | Nothing on screen: no sentence, no lock. The field keeps the caret it drew and goes on taking typing. | A hold carries nothing written, so nothing the person typed is at risk. Locking would stop typing over a missing cursor marker. Google Keep never interrupts typing over the cursor. | Lock the editor with a sentence: a new sentence in a v2.1 fix, and typing lost to a cursor problem. |
| 6 | Proof: editor tests in `open_note_editor_test.dart` over its `_Core` (the shared fake, T117) for every claim, and one screen test in `note_editor_screen_test.dart` that the field still takes typing and no sentence is shown. | The editor test counts reads and opens cheaply and already has `refusesEveryHold`. The screen test covers what the person sees. | Editor tests only. |
| 7 | No `depends_on`. B202 (in progress), B200 (review) and B201 (ready) share no code lines with this task; see "Shared lines". | The hold path (`_holdCaret`, `_holdFailed`, `_holdRefused`) is left to this task by B202's plan, and B200/B201 do not touch it. A hold is sent only while `acceptsEdits`, so B202's guard is not needed for the bound. | `depends_on: [B202]`: orders the two for no code reason. |

## Analysis

### What the code does today (7d7281fb)

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  275-278   _resentAgainst: typing's bound, the model for this one
  290-292   _loggedHoldTrouble: the once-flag for a hold that met
            trouble (not a refusal)
  949-963   _holdCaret: returns if units < 0 or !acceptsEdits; sends
            HoldCaret(at, view: _view); onError: _holdFailed
  965-971   _holdFailed: CoreRefused -> _holdRefused, else _holdInTrouble
  978-988   _holdInTrouble: CoreUnavailable locks; anything else logged
            once
  990-1012  _holdRefused: _endsWhenGone first; NoteNotOpen -> notOpen,
            ViewOutOfDate -> refused, anything else -> return;
            _wants(reason), _notify, _reconcileWhenReady
  1049-1104 _reconcileNow: notOpen sends OpenNote first, drops the
            anchors; then Note, ResolveCarets, checks, _show
  1239-1268 _show -> _showBody (hold at 1301) or _showRows (hold at
            1329): every draw sends a hold at the new _view
  1518      _endsWhenGone
```

The loop with a faulty core:

```text
SD  a core that refuses the view it handed over (today)

 editor                                   core
 Note ──────────────────────────────────▶
 ◀───────────────────────────── view v
 _show: HoldCaret(v) ───────────────────▶
 ◀──────────────── refused ViewOutOfDate(v)
 _holdRefused: _wants(refused)
 Note ──────────────────────────────────▶
 ◀───────────────────────────── view v      (same view: the defect)
 _show: HoldCaret(v) ───────────────────▶
 ...                                         no end
```

With `NoteNotOpen` the read is a reopen: `OpenNote` answers `Done` on a
note already open, and the read hands over `v` again. A real closed
session hands over a new view on reopen
(`core/doc/architecture/application-api.md`, "A note closed and opened
again answers a view past every one drawn before the close").

After the change:

```text
SD  the same core, bounded

 HoldCaret(v) refused   -> v is new: remember v, one read
 read hands over v      -> _show: HoldCaret(v)
 HoldCaret(v) refused   -> v is remembered: no read, logged once
 the field keeps its caret and takes typing; a remote change later
 reads v' and gets one read for v' if its hold is refused too
```

### The tests' fakes (7d7281fb)

```yaml
mobile/test/notes/editor/open_note_editor_test.dart:
  2097      group 'a read no second read cures ends the asking'
  2203      a caret hold refused as a fault asks no read (green)
  2223      a caret hold refused on a view the core moved asks the read
            (times: 1; green)
  3217      _Core over FakeCoreClient + WithholdingCore (T117)
  3288      retiresTheViews, 3298 closesTheSession: the real refusals
            (T083), for the claims a correct core makes
  3374      refusesEveryHold(failure, times: 20): the defect; bounded,
            so a loop fails on a count instead of hanging
  3383      readsSince, opensSince
mobile/test/notes/editor/note_editor_screen_test.dart:
  2637      _Note over FakeCoreClient; answers every HoldCaret with
            caretHeld (2790); refusing holds needs a switch in _Note
```

### Shared lines

```yaml
B202 (in progress): _reconcileNow's check (1067-1073), _burstSentAgain's
  lock branch and doc (1123-1138), the lock getters' docs (233-236,
  338-366, 396-406), editor.md's lock paragraph (1101-1112). B203
  touches none of them. Its editor.md entry (1092-1099) sits just above
  B202's paragraph: a text-only merge at most.
B200 (review; its commits are on agent1 past 7d7281fb) and B201
  (ready): _typedIn, takeUnplacedTyping, _burstSentAgain's hand-over,
  editor.md 360-416. Not touched here. B200 moves the line numbers
  below 416 by one.
T113 (backlog): reads asked after a lock. Not touched: a hold is not
  sent while locked.
```

## Implementation Strategy

1. A new field beside `_resentAgainst`: the view the last refused hold
   asked a read for (for example `_holdReadAskedAt`), with a doc
   comment saying why a repeat means a faulty core (views never repeat,
   ADR-0043 r4).
2. `_holdCaret` takes the view it sends in a local and passes it to the
   refusal path (`onError: (went) => _holdFailed(went, view)`).
3. `_holdRefused`, after the reason is known and before `_wants`: if
   the refused view equals the remembered one, log once and return;
   otherwise remember it and ask the read as today. The fault case
   (reason null) is unchanged. Its doc comment states the bound.
4. A once-flag for the log, beside `_loggedHoldTrouble`.
5. `mobile/doc/architecture/editor.md`, the "a refused caret hold"
   entry (1092-1099): `NoteNotOpen` and `ViewOutOfDate` ask one read
   per view; a refusal at a view a read was already asked for asks
   nothing, logged once, since only a faulty core hands the same view
   back. Keep "Without the anchor the field keeps the caret it draws".

Rejected on the way: a bound in `_show` (B202 and others own that path,
and it would stop holds a correct core needs); a guard in
`_reconcileNow` (the read is not the fault); a counter or a timer
(table, row 1).

## Files to Modify

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  the new field and once-flag; _holdCaret (passes its view);
  _holdFailed (carries it); _holdRefused (the bound, its doc)
mobile/test/notes/editor/open_note_editor_test.dart:
  group 'a read no second read cures ends the asking'
mobile/test/notes/editor/note_editor_screen_test.dart:
  one test, and a switch in _Note to refuse holds (bounded, as _Core's)
mobile/doc/architecture/editor.md:
  the "a refused caret hold" entry
```

## Task Checklist

1. Check the assumptions below against the tree; record a broken one
   in `40-log.md`.
2. Write the claims below as tests; run them at the base and record
   which are red.
3. Strategy steps 1-4.
4. Strategy step 5.
5. The gate; record each red claim's mutation in `40-log.md`.

Claims each test must prove. The executor picks the staging and the
mutation. A faulty core is staged in the test file's own fake
(`refusesEveryHold` in `_Core`; a new switch in `_Note`), with a
comment saying it stands for a core defect, as B201's plan does. Every
other refusal is one the core gives (T083: `retiresTheViews`,
`closesTheSession`).

```yaml
editor (open_note_editor_test.dart):
  a core refusing every hold ViewOutOfDate at the view it hands over:
    after a draw, one read and no more; the editor accepts edits, and a
    typed character is sent. Red at the base (the count)
  the same with NoteNotOpen and the session kept: one reopen and one
    read, then no more; edits accepted. Red at the base
  the bound is per view: the core's views retired twice (two real
    moves), each hold refused once: one read each time, two in all
  the first stop is logged once at warning; a second stop logs nothing
    more; the line carries no note text
  still green: 2203 (a fault asks no read), 2223 (a moved view asks its
    read), the 'a note gone from the account ends the asking' group
screen (note_editor_screen_test.dart):
  a core refusing every hold for the view it hands over: the screen
    settles, the field shows the note, a typed character is taken and
    shown, and no sentence is shown. Red at the base (it does not
    settle within the fake's bound)
```

## Boundaries

- **`_show`, `_showBody`, `_showRows` are not changed.** Every draw
  still holds the caret; a correct core needs those holds.
- **`_reconcileNow`, `_reconcileWhenReady`, `_wants` and
  `_burstSentAgain` are not changed.** They are B202's, B200's and
  B201's.
- **A hold refused for any other failure still asks nothing**, and
  stays unlogged; `_endsWhenGone` still runs first.
- **`_holdInTrouble` and the lock are not changed**: `CoreUnavailable`
  on a hold still locks; anything else a hold meets is still logged
  once by its own flag.
- **Typing's bound (`_resentAgainst`) is not merged with this one.**
  They guard different commands; one field for both would let a resend
  silence a hold or the other way round.
- **No sentence and no screen code changes.** `note_editor_screen.dart`
  and `widgets/` are read, not edited.
- **No core, message or binding change**: nothing under `core/`,
  `mobile/packages/`, `mobile/lib/core/`.
- **`test/support/` is not changed.** The defect is staged in each test
  file's own fake.
- **Nothing new a person can do** (v2.1).

## Definition of done

Product checks (`doc/toolbox.md`, `mobile/CLAUDE.md`):

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
```

Assumptions about the tree at `7d7281fb` (B200's commits shift
`open_note_editor.dart` by one line from 416 on):

- `_holdRefused` has one caller, `_holdFailed`, and `_holdFailed` one,
  `_holdCaret`'s `onError`.
- `_holdCaret` is the only place a `HoldCaret` is sent, and it sends
  nothing while `acceptsEdits` is false.
- `_Core.refusesEveryHold` refuses at most 20 holds, and `_Core`
  answers `OpenNote` with `Done` on a note whose session is held,
  without a new view unless `closesTheSession` was called.
- `_Note` in the screen test answers every `HoldCaret` with
  `caretHeld`.
- `CoreRefused.toString` names the failure's case and none of its
  fields' payload.

## Risks

- **A test that relied on repeated reads.** If an existing test expects
  a second read for the same refused view, it was asserting the loop.
  What shows it: a red test outside the new claims; its intent goes in
  `40-log.md` before it is changed.
- **A faulty core that hands over a new view on every read** and still
  refuses it is not bounded by this task. Views move only on a change
  the shell did not make, a close, a `Start` or a fork reset, so each
  extra read needs one of those; the loop cannot spin on its own.
- **The screen test's base run** may hang rather than fail if `_Note`'s
  refusal is not bounded. What shows it: a timeout at the base; bound
  the refusal as `_Core` does.
