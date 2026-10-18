- 2026-10-18 lead: prepared under a lead; ready, no signal. Executor in its own worktree from cd8aa6e1, beside B201 and B202 (text overlap in editor.md only).

## Execution, 2026-10-18

Branch `fix/B203-stop-reloading-when-the-caret-is-refused`, cut from
main `cd8aa6e1`; tip `d7960be7`.

### Assumptions (30-plan.md, Definition of done)

```yaml
line numbers: shifted. At cd8aa6e1 the hold path sits at 950-1013
  (_holdCaret 950, _holdFailed 966, _holdRefused 998), _resentAgainst
  278, _loggedHoldTrouble 292. Read by name, not by number.
_holdRefused has one caller, _holdFailed; _holdFailed one, onError:
  held (grep of open_note_editor.dart)
_holdCaret is the only place a HoldCaret is sent, and sends nothing
  while !acceptsEdits: held. lib/ has one call of _core.holdCaret.
  _holdCaret has eight callers, not only draws (typing 723, caret move
  841, row and checklist paths); none changes the bound
_Core.refusesEveryHold refuses at most `times` (default 20); OpenNote
  answers Done with no new view unless closesTheSession: held
_Note answers every HoldCaret with caretHeld: held (before this task)
CoreRefused.toString names the case only: held,
  'CoreRefused(${failure.runtimeType})'
```

### Notes

- The base run of the full suite picked up the new tests: they were
  written while it ran, and lib/ was still the base. That run is the
  red-at-base record: 2410 passed, 4 failed, all four new. Base
  without the new tests: 2409.
- The per-view test (two real moves, one read each) is green at the
  base by design: it guards the bound against becoming once per
  editor. Its mutation is below.
- The log line can also be written by a correct core, rarely: two holds
  sent at one view and both refused before the read answers. The
  second asks nothing, which is right (its read is already asked), and
  its line says what the editor did ("a caret hold refused again at
  its view asks no read"), not that the core is faulty.
- Veto row 3 (the hold's own view, not `_view` at the refusal) has no
  test of its own: in every staging `_view` and the hold's view are
  the same when the refusal lands. Not filed; a nit.

### Mutations (each on lib/, editor test file, then reverted)

```yaml
none (the base, lib/ unchanged):
  hold refused ViewOutOfDate at the handed-over view: reads 20, want 1
  hold refused NoteNotOpen, session kept: reads 20, want 1
  first stop logged: 0 records, want 1
  screen test: reads 21, want 2
bound once per editor (`_holdReadAskedAt != null` for the compare):
  red: "a caret hold refused on each of two views the core moved past
  asks one read for each" -- Expected <2>, Actual <1>
no once-flag on the log:
  red: "the first stop is logged once at warning ..." -- length 2,
  want 1
bound for ViewOutOfDate only (NoteNotOpen left unbounded):
  red: "a caret hold refused as not open while the session stays open
  reopens and reads once, and no more" -- Expected <1>, Actual <20>
```

Each run's whole output is in the executor's scratchpad, prefixed
`B203-`; none was rerun to see more.

## Review round 1, 2026-10-18

Reviewer, fresh context, own worktree detached at tip `d7960be7`
(base `cd8aa6e1`). Exit: **back**, two findings.

### Criteria

```yaml
- criterion: ViewOutOfDate at the handed-over view, one read, then none;
    editable, typing sent and kept
  shown: yes
  by: base lib under the new tests, reads 20 want 1; tip green
- criterion: NoteNotOpen with the session kept, one reopen and read
  shown: yes
  by: base reads 20; "ViewOutOfDate only" mutation red (20)
- criterion: a moved view reads once, a later move once again
  shown: yes
  by: "once per editor" mutation red (Expected 2, Actual 1)
- criterion: a fault still asks nothing
  shown: yes
  by: existing test green; the bound sits after the fault's return
- criterion: first stop logged once, by case, nothing of the note
  shown: yes
  by: base 0 records; "no once-flag" red (2); my probe putting the
    field's text in the line red (contains 'milk')
- criterion: editor.md says the bound
  shown: partly
  by: the entry states it, but with a false sentence (finding 2)
- criterion: analyze and test clean
  shown: yes
  by: format 0 changed; analyze no issues; test +2414 all passed;
    cairn arch check no findings
- screen: nothing on screen, typing taken
  shown: yes
  by: base reads 21 want 2; tip green
```

Boundaries and veto rows: only `_holdCaret`, `_holdFailed`,
`_holdRefused`, two fields and `_holdStopped` changed in lib/;
`_endsWhenGone` still first; `_resentAgainst` separate; no screen,
widgets, support, core or binding file; editor.md changed in the
"a refused caret hold" entry only; no added line over 80 characters.
ADR-0043 r4 says "A view number is never given out twice for a note
while the app runs": with it, a correct core's read never hands back a
view it refused, so row 1 holds for the loop it bounds.

### Findings

1. **Veto row 3 has no test that can fail.**
   `open_note_editor.dart:968` (`final view = _view`) and `:978`
   ("`_view` may have moved since"). Probe: in `_holdRefused`, compare
   and remember `_view` instead of `view`. `cd mobile && fvm flutter
   test` (whole suite): `+2414: All tests passed!`. Either a test that
   moves `_view` between a hold's send and its refusal, or, if no
   draw can run there (the bridge and `WithholdingCore` answer in send
   order), say so where the claim is made.

2. **Two doc sentences say only a faulty core meets the same view
   again; a correct core does too.** `open_note_editor.dart:280-283`
   ("A view is never handed over twice (ADR-0043), so a hold refused
   again at it answers a core that refused the view it had just handed
   over") and `mobile/doc/architecture/editor.md:1116-1118` (same
   claim). Probe test, `_Core(body: 'milk')..writes = true`, open,
   `core.retiresTheViews()`, two caret moves (`_types` caret 2, then
   3) with no settle between, then settle:
   `PROBE reads 1`, `PROBE view 1 accepts true`,
   `PROBE warnings [a caret hold refused again at its view asks no
   read: CoreRefused(Failure_ViewOutOfDate)]`. The behaviour is right
   (one read, editable) and the log line's own words are true. The
   doc sentences are not: two holds at one view, both refused before
   the read lands, meet the same view on a core with no defect. Also,
   a read of an unchanged note hands over the same view each time;
   ADR-0043 r4 says a number is never *given out* twice. The commit
   body says the same ("meets only a faulty core").

### Probes run (each reverted; `git status` clean after each)

```yaml
once per editor:            red, per-view test (Expected 2, Actual 1)
no once-flag:               red, log test (length 2)
ViewOutOfDate only:         red, NoteNotOpen test (Expected 1, Actual 20)
row 3, judge by _view:      green, whole suite 2414 passed (finding 1)
note text in the log line:  red, log test (contains 'milk')
fault refusal also logged:  green, editor file (not a finding: the
                            boundary keeps it unlogged and no test pinned
                            that before this task either)
race on a correct core:     warning logged once, one read (finding 2)
base lib, new tests:        editor 3 red (20, 20, 0 records); screen
                            red (Expected 2, Actual 21)
```

Outputs are in the reviewer's scratchpad, prefixed `B203-`.
- 2026-10-18 lead: review round 1 at d7960be7, exit back, 2 findings (row 3 has no test that can fail; two sentences say only a faulty core meets the same view again), reviewer ran its own probes. Executor fixes them for round 2.

## Review round 2 (executor), 2026-10-18

Tip amended to `03b5fe22` (was `d7960be7`).

1. **Row 3 now has a test that can fail.** A draw can run between a
   hold's send and its refusal, but only with no caret held. With an
   anchor, the read is followed by `ResolveCaret`, sent after the hold,
   so in-order answers hand over the hold's refusal first. That is why
   my first try (anchor held) stayed green under the reviewer's
   mutation, whole suite 2415 passed. Without an anchor, the read draws
   as soon as it is answered. New test, "a caret hold refused after a
   read moved the editor past its view leaves the next view its own
   read". The open's hold is refused as a fault, so no anchor is held.
   The views retire, every answer is withheld, a caret move sends
   Hold@0, the read is let through first and draws (Hold@1 sent), then
   the rest. A later real retire refuses Hold@1: one read. Reviewer's
   mutation (compare and remember `_view`), whole suite: `+2414 -1`,
   only the new test red (Expected <1>, Actual <0>). Reverted. The
   `_holdRefused` doc now says when `_view` has moved.
2. **The two sentences are true now.** `_holdReadAskedAt`'s doc and
   editor.md's entry quote ADR-0043 r4 ("never given out twice for a
   note while the app runs"). They say a read that cures the refusal
   hands over a later view. A second refusal at the same view is a
   hold sent before that read landed, or a core refusing the view it
   had just handed over. The commit body is amended to match.

Gates: format 0 changed; analyze no issues; `fvm flutter test` +2415,
all passed; `cairn arch check` no findings.

Tooling: I ran a single test by name once
(`fvm flutter test <file> --plain-name ...`), to see the probe's
command sequence. The toolbox row names a file path, not the flag.

## Review round 2 (reviewer), 2026-10-18

Tip `03b5fe22`, own worktree. Exit: **accept**.

1. Finding 1, closed. Row 3 probe (compare and remember `_view` in
   `_holdRefused`), whole suite: `+2414 -1`, the one red the new test
   "a caret hold refused after a read moved the editor past its view
   leaves the next view its own read" (Expected <1>, Actual <0>).
   Reverted. The reasoning holds: with an anchor, `_resolvedCaret`
   (and `_answeredNow`) send `ResolveCaret` after the hold, and the
   draw waits for its answer; answers come in send order, so the
   hold's refusal lands first and `_view` has not moved. The no-anchor
   case is the only one where row 3 shows, and it is now tested.
2. Finding 2, closed. `_holdReadAskedAt`'s doc, editor.md's entry and
   the commit body quote ADR-0043 r4 ("never given out twice") and
   name both ways one view is refused twice. My round 1 race probe
   (two holds at one retired view) is the first way; the faulty core
   the second. No other way found: a stale draw from a read already
   out is also a hold sent before the asked read landed.

At the tip: editor test file all passed; `fvm flutter analyze` no
issues; no added line over 80 characters. Round 1's checks of the
criteria and boundaries stand: lib/ changed only in docs since
`d7960be7`, and the test file gained one test.

In round 1 I also ran one test by name (`--plain-name`) for the race
probe; the toolbox row names a file path only.
- 2026-10-18 lead: round 2 at 03b5fe22, exit accept, 0 findings; reviewer ran its own probes both rounds. Rebased without conflict onto 23fdf916: tip e9e8f54b; mobile suites and cairn arch check rerun by the lead.
