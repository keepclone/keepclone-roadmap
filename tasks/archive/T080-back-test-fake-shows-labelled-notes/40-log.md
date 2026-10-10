# Log — T080

Executed under the milestone lead. Branch
`test/T080-back-test-fake-shows-labelled-notes`, cut from `adbb5139`.
The lead runs the status commands (`start`, `review`) and commits this
directory; this session runs none.

## Assumptions, checked at adbb5139 before the first edit

```yaml
- assumption: only the five files decide which notes a view holds
  held: yes
  shown_by: grep -rln "ViewFilter_" test tool finds exactly the five;
    test/support/golden_path.dart names a filter only to decode a
    recorded OpenView, and admits nothing
- assumption: no drag, selection or new note test opens Trash; no trash
  view test opens Archive or a label's view
  held: yes
  shown_by: drawer taps — drag Archive, Work; selection Archive, Work;
    new note Work, Notes, Archive (the "+ outside a label view" loop;
    the plan's list omits Archive, which changes nothing here);
    trash view Trash, Notes
- assumption: no drag test holds an archived labelled note
  held: yes
  shown_by: the archive test's notes are unlabelled (873), the label
    view test's are unarchived (891)
- assumption: the back fake's cards carry no label chip
  held: yes
  shown_by: _Note.card has labels: const [], so 'at work' is drawn once
    and 'Work' only in the drawer and the bar
```

T061 had not landed on this base; `_in` and `_count` are where the plan
says.

## Where the work went past the plan's letter

- V4 leaves "the order inside a view" as each fake has it. The drag and
  selection fakes put pinned notes first in every view, Trash included,
  while V4 has them answer 0 pinned in Trash. The core decides both
  from one rule, `leads` (views.rs 386), so these two fakes now do too:
  a private `_leads` and `_last` used by `_in` and `_count`. No test
  opens Trash in either file, so nothing observable moved.
- The trash view fake's `pinnedCount` setting was answered for every
  view, so Notes there claimed a pinned note while holding none. Its doc
  says it stands for the trash's answer; it now answers only a trash
  view, and every other view 0. The one test that sets it
  ("draws no Pinned header even when the view counts some") reads only
  the trash.

## Red run (V2)

The old Notes rule put back with the new `at work` expectation kept:
6 of 18 back tests fail, the six that end on `_checkShowsNotes`, each on
`Found 0 widgets with text "at work"`. The core's rule restored after.
- 2026-10-10 review round 1 at 89e4900b: exit accept, 0 findings, no RFC. The reviewer ran its own probes.
- 2026-10-10 lead rebased the branch onto main 052267e9 with no conflict; new tip 6271aaa7. Rerun in agent1: dart format 0 changed, analyze no issues, flutter test +2247 all passed.
