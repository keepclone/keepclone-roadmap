# B152 log

Branch `fix/B152-keep-typing-across-a-view-refusal`, cut at main
`8c044ab8` (the plan was prepared at `b10bbe62`; the editor lines it
cites are unchanged since). The HELD fork is settled by the lead as
the plan's option C; Phase 2 is written for it.

## Baseline at 8c044ab8

```text
fvm flutter analyze        No issues found!
fvm flutter test           +1678: All tests passed!
cairn arch check           10 findings (unused) - all core/ notices
grep ReconcileReason       38 automatic, 42 refused, 45 remote, 49 notOpen
grep "never a retry"       editor.md:268 (the sentence Phase 3 restates)
grep the new group         nothing (it does not exist yet)
```

## Where the plan was refined, and why

- **The fake core had to write.** `_Core` in `open_note_editor_test.dart`
  answered every edit without changing `body`, so the rewritten
  739-761 test could not tell a kept keystroke from a lost one: with a
  one-shot `ViewOutOfDate` it would have passed unchanged after the
  fix. It gained `writes` (text operations applied, in scalars; an edit
  or hold naming a view below `floor` refused `ViewOutOfDate`, one on a
  closed session `NoteNotOpen`, as `Application::edit`/`hold_caret`
  do), `retiresTheViews`, `closesTheSession` (the next `OpenNote`
  retires, as `open_note`'s `renew` does), `retiresAfterTheNextEdit`
  (a pass between two operations of one value) and `checklist`.
- **Per-field equality, all-or-nothing resend.** The plan's "per field"
  check is kept, but a resend happens only when every field the burst
  touched stands; if one moved, the whole burst is handed over. A
  burst in both title and body inside one read gap, with only one
  moved, is a corner of a corner, and a partial resend would need the
  moved field repainted outside `_show` before the kept one is sent.
- **A burst holding a value refused otherwise is not a burst.** Not in
  the plan: an `Internal`/`OffsetOutOfRange` refusal of a typed value
  leaves its text in the field and not in the note, so the counted-in
  text of a later `ViewOutOfDate` no longer equals the note's even when
  nothing moved. Without a flag (`_typedRefusedOtherwise`) that reads as
  moved and says the wrong sentence (mutation M5 below shows it: `'?'`
  handed over). With it, today's repaint, leaving B156 its ground.
- **The bound says the sentence too.** A read handing over the view the
  last resend named (a core refusing the view it handed over) repaints
  and hands the burst to the screen, rather than dropping it silently:
  the Goal is that the person is not left without it silently. The
  plan's veto 6 said only "one resend per view".
- **No resend past the lock.** Found in review of the diff: the resend
  path skips `_show`, the only place the lock clears, so a lock landing
  while the reconcile's read was out (a hold meeting a stopped core)
  would have sent the burst while `acceptsEdits` was false. Guarded
  with `!acceptsEdits`; test "a burst whose read lands on a locked
  editor is not sent past the lock", red under M11.
- **The follow-up read is wanted as `refused`**, not a fifth reason:
  the resend is the `refused`/`notOpen` reconcile's answer, finished by
  the read its answer asks for.

## Red evidence

Base = the tests on `8c044ab8` with a stub `takeUnplacedTyping() =>
null` so the file compiles (`B152-red-base.txt`): 13 red, each on the
lost text or the missing hand-over, for example

```text
a refused view is read, the keystroke kept, and does not loop [E]
  Expected: 'Oat milk!'   Actual: 'Oat milk'
a burst begun by NoteNotOpen and refused ViewOutOfDate after the reopen is kept [E]
  Expected: 'Oat milk!?'  Actual: 'Oat milk'
a burst in a checklist row lands in its row ... [E]
  Expected: 'milk\nbreads!'  Actual: 'milk\nbread'
a return drawn ahead in a row is sent again with the row's text [E]
  Expected: 'milk\nbread\n'  Actual: 'milk\nbread'
a burst refused part-way sends nothing the core took a second time [E]
  Expected: 'Oat milk!?'  Actual: 'Oat milk!'
a value split by the refusal reads as moved ... [E]  Expected: 'he'  Actual: <null>
a burst whose note moved under it is not sent into it ... [E]  Expected: ' an'  Actual: <null>
a moved burst that only deleted hands over nothing to copy [E]  Expected: ''  Actual: <null>
a resend refused again ... not sent a third time [E]  length 2 expected, 1
the composing region and the caret stay ... [E]  Expected: 'Oat oat milk'  Actual: 'Oat milk'
(plus: the next keystroke names the read's view, the title burst, the burst never drawn without)
```

Green at the base, as they claim today's behaviour; each red under a
named mutation of the change (all reverted, `grep` for the markers in
`mobile/lib` answers nothing):

```text
M1  resend dropped (return false before sending)      10 red: every keep claim
M2  comparison skipped (a moved note counts as stood)  3 red: split value,
      moved burst ('Call the an plumber' - B151's anomaly in the shell),
      delete-only moved burst
M3  counted-in taken after the value (next.text)        9 red, incl. part-way
M4  once-per-view bound removed                        bound test: 3 sends, not 2
M5  refused-otherwise flag ignored                     "a burst holding a keystroke
      refused otherwise": Expected null, Actual '?'
M6  trash check removed                                editor: '!' handed over;
      screen: "This note was moved to Trash." not found
M7  screen does not listen                             both screen sentence tests
M8  any refusal of typing starts a burst               Internal/OffsetOutOfRange
      test: 'Oat milk!' kept; refused-otherwise test: 'Oat milk!?'
M9  a refused JoinWithPrevious sent once more          row-start backspace test
M10 burst handed over at its refusal, not at a read    gone-note test (and 3 more)
M11 the !acceptsEdits guard removed                    lock race test: 2 sends, not 1
```

M9's first form re-sent on every refusal and looped the test process
(killed): the loop the bound exists for, met in a mutation. Re-run
bounded to one re-send.

## Done gate

```text
fvm dart format .           Formatted 221 files (0 changed)
fvm flutter analyze         No issues found!
fvm flutter test            +1699: All tests passed! (base 1678, +21)
cairn arch check            10 findings (unused), as the baseline
boundary git diff --stat    empty
grep the new group          open_note_editor_test.dart:781, one line
grep "never a retry"        nothing
grep ReconcileReason        42 automatic, 46 refused, 49 remote, 53 notOpen
roady task check            No findings
```

No device step; the optional emulator check was skipped (the emulator
was in use by another agent).

## Branch

`fix/B152-keep-typing-across-a-view-refusal`, base `8c044ab8`, tip
`54b5e70e`:

```text
bdf99f24 fix(editor): keep typing the core refused for an out-of-date view
86df4fcf fix(editor): say when typing could not be placed, and offer it to copy
54b5e70e doc(editor): say what a keystroke refused for its view leads to
```

## Review round 1 (on 54b5e70e)

Fresh reviewer, detached worktree at `54b5e70e`. Outputs under the
session scratchpad as `B152-review-*.txt`.

### Gate, re-run

```text
fvm dart format .      Formatted 221 files (0 changed)
fvm flutter analyze    No issues found!
fvm flutter test       +1699: All tests passed!
boundary diff --stat   empty (core/, mobile/packages/, mobile/lib/core/,
                       mobile/lib/sync/, frontend/)
ReconcileReason        automatic, refused, remote, notOpen - four
typed call sites       _bodyReported, _titleReported, _acceptRow,
                       _splitRow, the two resends; not _caretMoved,
                       _joinRow, _operation, _rewind, meta
Timer / delay          none; leave(), _closeSession, refresh() untouched
cairn context          hands the new section to the editor and the screen
```

### SD walked

```text
SD  the burst, unmoved (the tip)

 person        shell                                      core
  "!"  ─▶ _shown "Oat milk!"   Edit(v0, +8 "!")  ───────▶ floor 1: refused
  "?"  ─▶ _shown "Oat milk!?"  Edit(v0, +9 "?")  ───────▶ refused
          _typedRefused: _bodyBurst ??= "Oat milk" (the first value's)
          _afterRefusal: _wants(refused)
  gap     _reconcileNow (nothing in flight): Note ──────▶ "Oat milk", v1
          generation unchanged, so the read stands
          _burstSentAgain: burst? yes; refused otherwise? no;
            acceptsEdits? yes; trashed? no
            "Oat milk" == bodyTextOf(note): stands, v1 != _resentAgainst
            _resentAgainst := 1; _view := 1   (no _show, field untouched)
            Edit(v1, diffTexts("Oat milk", "Oat milk!?")) ─▶ Edited
            _wants(refused)  ── the read after the answer ─▶ "Oat milk!?", v1
          _burstSentAgain: no burst -> _show: nothing to write
```

```yaml
walked:
  title and body in one gap:  per-field equality, all-or-nothing. Right
    enough for a person given how rare a two-field burst in one window is;
    but no test holds the title's comparison (R2 below) and none holds a
    two-field burst or _typedOver's title-then-body join
  remote edit elsewhere:      a body burst with only the title moved is
    resent (body stands) and the title drawn by the follow-up read - right.
    A body moved anywhere hands the whole body burst over (option C)
  split value (veto 5):       'teh' -> 'the': delete taken, insert refused;
    note 't milk' != 'teh milk' -> moved, 'he' handed over. As vetoed
  fork reset (B151):          moved -> nothing sent; M2 shows the anomaly
    ('Call the an plumber') returning without the equality
  lock while the read is out: see defect 2
  trashed:                    moved or not, the trash's sentence; an
    unmoved burst of a now-trashed note is lost with the trash's lock, as
    before B152 (the plan's claim; not tested unmoved)
  gone (B119):                the read never stands; _endsWhenGone closes
    with "What you typed last could not be kept"
  two refusals in a row:      the resend carries the original countedIn, so
    a second genuine retirement (new view, views are never issued twice in
    a process: application-api.md) resends again; bound only on the same view
  resend refused again, same view: bound; said as moved. Only a defective
    core does that; the sentence's first half is then untrue (the result's
    finding stands)
  two places:                 defect 3 - worse than the marks the trap names
  undo after a resend:        one diff = one or two operations = one or two
    undo steps for the whole burst, not the keystrokes' own. Minor
  Internal then a view burst: _typedRefusedOtherwise -> repaint; the
    view-refused tail is lost silently, as the Internal value already is
    (B156's). B152 leaves that silent loss; B156 must cover the tail too
```

### Mutations

| # | Mutation | Caught by |
|---|---|---|
| M1 | resend dropped (`return false` before sending) | 10 red: every keep claim |
| M2 | equality skipped | 3 editor + 2 screen red; `'Call the an plumber'` |
| M3 | counted-in after the value: body / title+row / split | 10 / 2 / 1 red |
| M4 | once-per-view bound removed | the bound test (3 sends) |
| M4' | M4 with a core refusing every edit at the handed view (holds not refused) | loops: killed at 110 s; tip: 2 sends, green |
| M5 | refused-otherwise flag ignored | refused-otherwise test (`'?'` handed over) |
| M6 | trash check removed | editor + screen trash tests |
| M7 | screen does not listen | both screen sentence tests |
| M8 | any refusal starts a burst | Internal/OffsetOutOfRange and refused-otherwise tests |
| M9 | a refused JoinWithPrevious sent once more | the row-start backspace test |
| M10 | burst handed over at its refusal | 4 red |
| M11 | `!acceptsEdits` guard removed | the lock-race test only (the gone test passes without it) |
| R1 | resend against the OLD view (`_view` not taken) | 9 red |
| R2 | title's equality ignored (`title == title`) | **nothing** |
| R3 | hand over `''` on every read | 13 red across the editor folder |
| R4 | Copy writes `''` | the screen's Copy test |
| R5 | fake refuses a retired view once, not until a read | 5 red: the multi-keystroke tests need the core's stickiness |

The fake: `_refusedAsTheCoreRefuses` refuses an `Edit` or `HoldCaret`
below `floor` with `held` = the current view, and on a closed session
`NoteNotOpen`; `OpenNote` after `closesTheSession` retires; a read on a
closed session is `NoteNotOpen`; a read answers the written text. That
is the core's contract (`application-api.md`: a view is never issued
twice, a reopen answers a view past every one drawn). R5 shows no burst
test passes because the fake forgets a refusal. The screen's `_Note`
uses a one-shot refusal, but types one value per test, so it is not
kinder there. One place it is kinder: the lock-race test answers a
later-sent hold before the earlier-sent read (defect 2).

### Defects

1. **The title's comparison is untested.**
   `open_note_editor.dart:962`: R2 (`title == title`) leaves every test
   green, so a title burst over a title that moved (a pass while closed,
   a reset) would be diffed into the other device's title - B151's
   anomaly in the title - with nothing red. Nor does any test hold a
   burst in both fields (all-or-nothing, `_typedOver`'s join).
   Fix: a test "a title burst whose title moved is not sent into it, and
   is handed over", and one with a burst in both fields and only one
   moved.
2. **A read landing on the lock drops the burst silently, while the doc
   says the lock keeps it.** `open_note_editor.dart:956` returns false,
   so `_show` runs: it clears the lock, writes the note over the field
   the lock kept, and resets `refusedAnAct`. Probe of the lock-race test
   (`B152-review-probe-lock.txt`): after the release the editor is
   locked again (the redraw's hold meets the stopped core), the field
   reads `'Oat milk'`, nothing is handed over, and the lock's sentence
   no longer says typing was lost. The test asserts only "1 operation
   sent". The comment (`:947`) and editor.md:371 say "the read is what
   the lock's own rules draw", which are that the fields keep what they
   show. The ordering the test stages (a hold sent after the read
   answered before it) is not one an ordered `CoreClient` produces, so
   the guard covers a case the app may not reach; either way it should
   not turn it into a silent loss.
   Fix (smallest): when `unreadable`, answer true (leave the field and
   the lock as they stand) and assert the field and `refusedAnAct` in
   the test; or drop the guard and the test with a sentence saying why
   the case cannot arise.
3. **A burst at two places recreates what lies between: rows, ticks,
   line attributes, not only marks.** `_sendBodyAgain`
   (`open_note_editor.dart:987`) sends one `diffTexts` stretch. Probe
   (`B152-review-probe-rows.txt`): checklist `milk/bread/eggs`, a
   retirement, `!` typed in row 0 and in row 2 -> resent as
   `DeleteText(4..15)`, `InsertText "!"`, `SplitLine`, `InsertText
   "bread"`, `SplitLine`, `InsertText "eggs!"`: the row `bread` is
   deleted and made again, so its tick, its id and any heading on a
   line between are lost, silently, in text the person never touched.
   The trap (editor.md:373) says only "loses its marks". The same
   single stretch also turns a refused `Backspace` into a `DeleteText`
   (no `caretWasAt`), which is not the operation the person's key made.
   Fix, the maintainer's pick:
   - A. replay the refused typed operations in order against the read's
     view (exact: each was counted in `countedIn` plus the ones before
     it, which is what the new view holds; keeps the key's operation
     and the undo steps). Costs a list beside the two counted-in texts;
     the plan rejected it as redundant with the field, which this probe
     shows it is not. **Recommended.**
   - B. hand over (as moved) a burst whose resend would delete text the
     burst did not type; conservative, but needs the typed ranges.
   - C. keep it, widen the trap to rows, ticks and line attributes, and
     file a task (against the "known limit is a bug" rule).

### Doc nits

- editor.md:681 is 83 columns (the `ResolveCaret` line of the
  `Command.start` paragraph); new in this branch.
- editor.md:371 and the `_burstSentAgain` comment's last sentence: see
  defect 2.
- editor.md:373: see defect 3.
- The sentence is a `SnackBar` with an action, so it persists until
  dismissed (`persist` defaults to `action != null`) and outlives the
  screen on the app's messenger; any later `removeCurrentSnackBar()`
  (a greyed control's sentence) removes it and with it the only copy of
  the typing. Worth one line in the trap, or a test.

### Verdict

**accept after fixes**, smallest first:

1. editor.md:681 to 80 columns.
2. Defect 2: the lock branch keeps the field (or goes, with the reason),
   and its test asserts what the person is left with.
3. Defect 1: the moved-title test and the two-field test.
4. Defect 3: option A (or the maintainer's B/C), with a two-row test.

### Findings to file

- **A reconcile read that answers after the lock landed clears it and
  writes over the kept fields** (`_reconcileNow` checks only `_closed`
  and the generation after its awaits). Pre-existing, B142's ground;
  reachable only if an answer can overtake an earlier command's.
- **A core refusing every hold for the view it hands over loops**
  (`_show` holds, the hold is refused `ViewOutOfDate`, `_holdRefused`
  reads, `_show` holds...). Seen while probing the bound (killed);
  pre-existing, a core defect only (B133 trusts the core).
- **B156**: an `Internal` refusal now also silences the view-refused
  tail of the same burst (`_typedRefusedOtherwise`); B156's answer must
  cover it.

## Round 2 (on f64b659f)

Rebased with `git rebase dd978bfe` (T072, core-only: no file in
common), then the branch re-cut into three commits so exactly one
carries the footer:

```text
193cc5d9 fix(editor): keep typing the core refused for an out-of-date view
94a52a3d fix(editor): say when typing could not be placed, and offer it to copy
f64b659f doc(editor): say what a keystroke refused for its view leads to  (Closes B152)
```

### The fixes

1. editor.md: the `ResolveCaret` line rewrapped; no added line over 80
   columns (`git diff -U0 8c044ab8 -- mobile` answers 0). Line 294's
   116 columns is the base's.
2. Defect 2: `_burstSentAgain` answers true on `unreadable || _gone`
   when a burst is kept, so `_show` does not run: the lock and the field
   stay as they stand, `refusedAnAct` with them. The lock-race test now
   checks the field (`'Oat milk!'`), `shownBody`, `unreadable` and
   `refusedAnAct`. On reachability: `CoreClient.send` answers in the
   order sent, so over the bridge a hold sent after the read cannot be
   answered before it; the test stages that order through `_Holding`,
   which holds the read alone. The case is reachable only if an answer
   can overtake an earlier command's (the reviewer's pre-existing
   finding); the guard keeps the field safe either way.
3. Defect 1: two tests - a title burst over a moved title (not written,
   `'!'` handed over), and a burst in both fields with only the title
   moved (sent into neither, `'!\n?'` handed over, title before body).
4. Defect 3, option A (the lead's): the editor keeps, beside each
   field's counted-in text, the typed operations refused for the view
   in the order sent (`_bodyRefused` / `_titleRefused`, each with its
   `decidesCaret`), and the resend replays them against the read's view
   (`_sendAgain`), a title insert holding a break still asking for
   `automatic`. The equality check and the once-per-view bound are
   unchanged. The hand-over is now what the refused operations inserted
   (`_typedIn`: InsertText, TitleInsert, SplitLine as `\n`), per field,
   title before body, joined by `\n` - so a moved two-place burst hands
   over what was typed, not the text between. Three tests: a two-place
   body burst (replayed as [Insert 8 "!", Insert 0 "X"]), a burst in
   rows 0 and 2 of a checklist (replayed as [Insert 4 "!", Insert 16
   "!"], no DeleteText or SplitLine, so the row between is neither
   deleted nor made again), and a refused backspace (replayed as
   Backspace). Two existing expectations changed with it: the first
   burst test now sees the two keystrokes replayed, not one "!?", and
   the NoteNotOpen test four edit views [0, 0, 1, 1], not three.

The fake does not model ticks or ids, so the checklist test holds the
row's tick and id through the operations: the core only loses them
when the line is deleted or split, and nothing is.

editor.md's trap section: the resend described as a replay; the
"loses its marks" paragraph gone (the loss is); a paragraph for the
lock (a read on a locked editor draws nothing) and one for the
reviewer's snackbar nit (the sentence is the only copy once drawn, and
a later sentence replacing it takes the typing with it).

### Red evidence

```text
lock returns false (round 1's shape)      B152-r2-m-lock-title.txt
  lock-race test: Expected 'Oat milk!'  Actual 'Oat milk'
R2 title == title                         same run
  title moved:     Expected 'Groceries'  Actual 'Grocerie!s'
  two-field:       Expected 'Groceries'  Actual 'Grocerie!s'
one diffTexts stretch (round 1's resend)  B152-r2-m-stretch.txt, 5 red
  two places:      Actual (deleteText(at: 0, end: 8), ...)
  checklist rows:  Actual (deleteText(at: 4, end: 15), ...)
  backspace:       Actual [backspace(9), deleteText(at: 8, end: 9)]
  first burst:     one insert "!?" for two keystrokes
  NoteNotOpen:     views [0, 0, 1], one resend for two keystrokes
```

All reverted; the tree was checked clean of them before the gate.

### Gate on the rebased tree

```text
fvm dart format .     Formatted 221 files (0 changed)
fvm flutter analyze   No issues found!
fvm flutter test      +1704: All tests passed! (base 1678; +26: 23 editor, 3 screen)
boundary diff --stat  empty against dd978bfe
```

Tip `f64b659f`, tree clean.

## Review round 2 (on f64b659f)

Same reviewer, detached at `f64b659f`; outputs `B152-review-r2-*.txt`.

```text
fvm dart format .     Formatted 221 files (0 changed)
fvm flutter analyze   No issues found!
fvm flutter test      +1704: All tests passed!
boundary diff --stat  empty against dd978bfe; no added line over 80
```

| Mutation | Caught by |
|---|---|
| R2 title comparison ignored | title-moved and two-field tests (`'Grocerie!s'`) |
| lock branch draws (returns false) | lock-race test: `'Oat milk!'` expected, `'Oat milk'` |
| replay in reverse order | 7 red |

```yaml
round-1 defects:
  1 title comparison:  closed; R2 now red twice
  2 lock race:         closed; the read draws nothing on a locked or gone
                       editor, the test holds field, shownBody, unreadable
                       and refusedAnAct
  3 two places:        closed by the replay. Each refused op was counted in
                       the burst's text plus the ops before it, which is
                       what the read's view holds when it equals that text,
                       so the replay is exact; a backspace stays one
walked:
  checklist rows: the claim "the middle row keeps its tick and id" rests
    on the operation list [Insert 4 "!", Insert 16 "!"] with nothing
    after. That is the right pin with a fake that models no ticks: the
    core changes a line's attributes only on a delete, split or join
    across it, and the list rules all three out. Accepted
  undo: one Edit per replayed op, so the undo steps are the ones the
    typing would have made (as the core coalesces them or not); the doc's
    sentence is true
  hand-over: _typedIn per field, title before body, joined by '\n';
    a field's inserts are concatenated in order
  part-way: an op of the first burst taken and the rest refused -> the
    counted-in text is the refused value's, so the replay is the rest
    only (the existing test holds it)
doc: the section describes the replay, the lock and the snackbar; true,
  no narration, 80 columns, cairn context hands it out
```

Nits, not blocking:

- A moved burst at two places hands over its inserts run together
  (`"!!"` for a `!` in row 0 and one in row 2): the person gets the
  characters but not where each went.
- A retirement landing between two replayed operations reads as moved
  (the replay's counted-in text is the burst's, not the text after the
  ops already taken), and hands over only the refused remainder, while
  the taken part is in the note. The same conservative shape as veto 5,
  and it needs two retirements inside one read gap.

**Verdict: accept.** The round-1 findings to file stand.

Rebased by the lead onto ac9fc79f (B110: the picture tiles, no overlap); the two editor test files green on the rebased tip b79caf1f; accepted there.
