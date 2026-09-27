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
