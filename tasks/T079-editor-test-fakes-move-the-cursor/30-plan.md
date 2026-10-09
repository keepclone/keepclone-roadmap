# T079 plan: the editor tests' fakes answer the core's caret

## Open to veto

Closed under a lead on 2026-10-09 with the best-grounded default. The
maintainer has not read these.

| # | Question | Default | Why | Rejected |
| --- | --- | --- | --- | --- |
| V1 | Which operations get a default caret | InsertText `at + scalars(text)`; DeleteText `at` (none for an empty span); Backspace `caret - 1` (none at 0); DeleteForward `caret`; SplitLine `at + 1`. JoinWithPrevious and AppendItem: none unless a test sets it. Every other operation: none | Each of the five follows from the operation's own offsets and is exact wherever the shell reads an answer (checkboxes shown). A typed deletion reaches the core as Backspace or DeleteForward, not DeleteText, so "a delete" has to mean all three. Join and add-item answer from the checklist's order, which no fake keeps | Insert and DeleteText only, as the AC first read: typed deletions stay unfaithful. Join and add-item too: each fake would have to model the order |
| V2 | How a test says "something else" | One field per fake, `int? Function(Operation operation) caretFor`, defaulting to the shared rule. An override names its operations and ends in the shared rule for the rest; `answersInsertCarets` and `_caretAfter` go | One shape across the three fakes; an override can no longer silently switch the default off for the operations it does not name | A nullable override with `?? default`: a test could not say "no caret". Keeping the flag: two mechanisms for one thing |
| V3 | Where the rule is written | A new file, `mobile/test/notes/editor/answered_caret.dart`: one top-level function, its doc naming the core functions it copies | Three copies would drift, which is what T063 removes elsewhere. `note_fixture.dart` is about building notes, and F134 (in progress) is editing it | `note_fixture.dart`; a copy per test file; `mobile/test/support/` (the `core` slice's, T063's ground, and the rule is the editor's) |
| V4 | Which fakes | The three named in the AC, and `note_editor_hashtag_test`'s `_Account` (amended in review round 1, the lead's decision). `note_editor_screen_test`'s `_Note`, `note_pictures_test` and `note_purged_elsewhere_test` stay as they are | Those three run text notes only, and `_answered` keeps no answered caret unless checkboxes show, so no caret they answered could reach the screen. Since F134 landed, the hashtag test runs checklists (group `in a checklist row`) and raises another device's edits (`itemsElsewhere`), so its fake can carry B103's fault; it was left out only to avoid a conflict with F134, which is gone | All seven: three files touched to change nothing a test can see |
| V5 | Anchor tokens | `_Checklist` keeps pairing a caret with a token as now. The two `_Core`s keep answering no `anchorId` (the core's "could not hold it" answer) | `open_note_editor_test`'s `_Core` resolves every token to the test's `resolvesTo`; a token on every return would route split carets through it and change what those tests prove. Tokens are B111's subject, not this task's | Tokens on every caret in all three fakes |
| V6 | A backspace right after an automatic edit (the core takes the edit back and answers no caret) | Not modelled: Backspace answers `caret - 1` | Automatic edits happen only with checkboxes hidden (bullets, list continuation), where the shell reads no answered caret | Tracking the last answer's `automatic` in each fake |
| V7 | A red test that shows a real shell fault | Filed as a finding by the board's rules; the test keeps an explicit override reproducing today's answer, with a comment naming the filed task; the executor tells the lead | The task files and does not fix (Context). The suite must stay clean, and the repository has no skipped tests | Fixing the shell here (outside the boundaries); `skip:` (a practice the tree does not have) |

## Analysis

The three fakes answer `Reply.edited` with a caret only when a test
sets one:

```yaml
note_checklist_body_test.dart, at 68bc4230:
  _Checklist (2229): `int? Function(Operation)? caretFor` (2241);
    `_edited` (2293-2311) answers `caretFor?.call(operation)` and, when
    that is not null and holdsAnswered, a token >= 1001 kept in
    `_answered`; a null caret drops the token (2298-2301)
  overrides: 211, 235, 267, 619, 1261, 1287, 1317, 1352, 1393 - each a
    single SplitLine, JoinWithPrevious or AppendItem, `null` for the
    rest; _composedWond (1437-1445) answers inserts `at + text.length`;
    _madeWithTwoRows (2087-2091) uses _Typed.caretAfter (2188), returns
    only
checklist_editor_test.dart:
  _Core (464): the same nullable `caretFor` (492), answered at 539, no
    anchorId; one override (269, AppendItem); ResolveCaret always
    refused (545-546)
open_note_editor_test.dart:
  _Core (3221): `answersInsertCarets = false` (3242); `_caretAfter`
    (3417-3421) answers inserts `at + text.length`, UTF-16 units, while
    the flag is on; used at 3603, no anchorId; turned on at 170 and 196
    (text notes)
```

What the core answers is in `10-description.md`, Context. Offsets in an
`Operation` are scalars, so the fake's `at + text.length` is wrong for
any character outside the BMP; the shared rule counts `text.runes`.

Where the shell reads the answer: `open_note_editor.dart` `_answered`
(867-877) sets `_answeredCaret` only while `showsCheckboxes`, and to
null unless the operation decides the caret: a typed value with a line
break (1787), a return (1885), a join (1899), and every `_operation`
(2070). A typed character's or a typed deletion's answer is dropped.
So flipping the default changes what the screen draws only where a
test sends a return (now answered `at + 1`) or a deciding operation
whose override used to answer null for the other operations. Few red
tests are expected; the count is the executor's to give.

The trap in `mobile/doc/architecture/editor.md` (1559-1582) ends:
"The checklist tests' fake answers no caret unless a test says so; one
that types and then reconciles has to answer the insert as the core
does (`_composedWond`), or it cannot see this." That sentence becomes
false and is rewritten.

## Implementation Strategy

One function, `answeredCaret(Operation operation) -> int?`, in
`mobile/test/notes/editor/answered_caret.dart`, holds V1's rule. Its doc
says it is the core's answer as `keepclone-document` computes it, which
functions it copies, and why join and add-item answer none (V1).

Each of the three fakes gets `int? Function(Operation operation)
caretFor = answeredCaret;` (V2) and answers `caretFor(operation)`.
Every existing override keeps the operation it names and ends in
`answeredCaret(operation)` instead of `null`. `_composedWond`'s
override is removed (the default is what it wrote by hand);
`_Typed.caretAfter` keeps its return and ends in the default.
`answersInsertCarets` and `_caretAfter` are removed from
`open_note_editor_test.dart`'s `_Core`, and the two tests that set the
flag stop setting it; their titles stay true.

Then the three files run; each red test is read and either corrected
or reported (V7). The trap's last sentences are rewritten to say the
three fakes answer the core's caret by default through
`answeredCaret`, and that a test sets `caretFor` only for the
operations it is about.

Rejected on the way: a mode flag on the shared `FakeCoreClient` (it
answers no edit itself; each fake builds the reply); answering from a
document model inside each fake (V1, join and add-item).

## Files to Modify

```yaml
mobile/test/notes/editor/answered_caret.dart (new):
  the one rule, V1
mobile/test/notes/editor/note_checklist_body_test.dart:
  _Checklist.caretFor defaults to the rule; the overrides end in it;
  _composedWond's override goes; _Typed.caretAfter ends in it; red
  tests corrected
mobile/test/notes/editor/checklist_editor_test.dart:
  _Core.caretFor defaults to the rule; the one override ends in it;
  red tests corrected
mobile/test/notes/editor/open_note_editor_test.dart:
  _Core: answersInsertCarets and _caretAfter replaced by caretFor; the
  two opt-ins removed; red tests corrected
mobile/doc/architecture/editor.md:
  the trap "A typed character's answer carries a caret the row already
  has", its last sentences
```

## Task Checklist

1. Check the assumptions below against the tree; a broken one is a
   line in `40-log.md`.
2. Write `answered_caret.dart` with V1's rule.
3. Switch the three fakes to `caretFor = answeredCaret` (V2), and the
   existing overrides to fall back to it.
4. Run the three files. For each red test, write in `40-log.md` the
   test, the failure line, and which it is: an assertion on a caret the
   core never answers (correct the test's arrangement or assertion to
   the core's answer), or a fault of the shell (V7). Claims that must
   hold afterwards:
   - a test that types a character outside the BMP and then a return
     is answered the caret in scalars, not UTF-16 units;
   - no override answers null for an operation the core answers a
     caret to, except one V7 requires, which names its filed task.
5. File each fault found with `task-create`, by the board's placement
   rule, and name it in the result.
6. Rewrite the trap's last sentences.
7. Product checks, below.

## Boundaries

- **No file under `mobile/lib/`.** This task makes the tests faithful;
  a fault they show is filed (V7), not fixed. `_answered` and
  `decidesCaret` in `open_note_editor.dart` stay as they are.
- **The three other editor fakes stay** (V4): `note_editor_screen_test`,
  `note_pictures_test`, `note_purged_elsewhere_test`.
  `note_editor_hashtag_test`'s fake takes the rule by additions only;
  no test there changes its claim.
- **`note_fixture.dart` and `mobile/test/support/` are not touched**
  (V3): F134 edits the first, T063 owns the shared fakes in the second.
- **The withholding decorators stay as they are**: `_Holding` in
  `open_note_editor_test.dart` and `checklist_editor_test.dart`,
  `_Gate` in `note_checklist_body_test.dart`. T063 folds them; this task
  changes only the answering fakes.
- **No token change** (V5): the two `_Core`s answer no `anchorId`;
  `_Checklist`'s `holdsAnswered`, `refusesAnswered`, `carry` and
  `rebase` keep their meaning.
- **No test is made green by switching the default off**, except
  under V7, where the override names the filed task. An override states
  what a test is about; it does not restore the no-caret fake.
- **No test changes its claim.** A title and the behaviour it names
  stay; what changes is an arrangement or an expected value that
  depended on a caret the core never answers.
- `golden_path.dart` replays recorded replies; it is not a fake and is
  not touched.

## Definition of done

Product checks, from `mobile/` (`doc/toolbox.md`):

```bash
fvm dart format .
fvm flutter analyze
fvm flutter test
```

Assumptions about the tree at 68bc4230, for the executor to check:

- `caretFor` occurs only in `note_checklist_body_test.dart` and
  `checklist_editor_test.dart`; `answersInsertCarets` and `_caretAfter`
  only in `open_note_editor_test.dart`.
- Among the editor tests, only those three fakes answer
  `Reply.edited` with a caret; the four in V4 answer none and run no
  checklist (`checklistOf` does not occur in their files).
- The shell reads an answered caret only in `_answered`
  (`open_note_editor.dart` 867-877), only while checkboxes show and
  only for an operation that decides the caret.
- The core's answers are as listed in `10-description.md`, Context;
  nothing in `keepclone-core/src/application/editor.rs` changes the
  caret but its count into the reply (`edited`, 423-446).
- The trap at `editor.md` 1559-1582 is the only doc naming the fakes'
  caret (`grep -rn "caretFor\|answers no caret" --include=*.md`).

## Shared with tasks in flight

```yaml
F134 (in progress, the # picker in a checklist row):
  mobile/doc/architecture/editor.md - F134 edits "The `#` picker
    decides no name's sameness" (1769ff); this task one trap (1559-1582)
  note_fixture.dart and note_editor_hashtag_test.dart - F134's; this
    task does not touch them (V3, V4)
T063 (being prepared, shared dialogs, sentences, test fakes):
  open_note_editor_test.dart, checklist_editor_test.dart,
  note_checklist_body_test.dart - if T063 folds the editor's
  withholding decorators (_Holding, _Gate); this task changes the
  answering fakes beside them, not the decorators
F133 (being prepared, the indent move): likely
  note_checklist_body_test.dart (drag tests) and editor.md's drag
  section; different tests and section
T062 (in progress, notes list): no shared file
not in flight: T083 (fakes refusing what the core refuses) edits the
  same three fakes' read and hold arms; B111 is done
```

**Order against T063: this task first.** It is small and touches only
test files and one paragraph, so it lands soon; T063 is wide (`lib/`
and many tests) and has an open question for the maintainer (where the
shared dialog lives). T063's criterion is that no test changes what it
asserts; that is easy to show against a suite this task has already
settled, and muddled if this task's corrected assertions land in the
middle of it. The two edit different classes in the same files, so
the merge either way is textual.

## Risks

- **A return answered `at + 1` reaches a test that relied on no
  answer.** The test drew the anchor's caret before; it now draws the
  answer's. Either the test asserted a caret no device shows (correct
  it) or it shows a shell fault (V7). The red test and its failure
  line show which.
- **An override's fallback was `null` on purpose.** A B111-era test
  may rely on a typed insert dropping the split's token. The fake
  already dropped it on a null caret (2298-2301), and the core replaces
  it with every answer, so the token's life does not change; a red
  test here names what it read.
- **UTF-16 to scalars.** A test that typed a character outside the BMP
  and read the old `text.length` answer now gets a smaller caret; that
  test was asserting a caret the core never answers.
- **Merge with F134, T063, F133** in the files above; textual, in
  different classes and sections.
