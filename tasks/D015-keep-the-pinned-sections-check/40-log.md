# Log: D015

## Preparation

- The third criterion as filed ("the invariant is stated where the
  list's own documentation is") was already met on main:
  `notes-list.md:264-272` and `slices/list/list.md:64` state it. The
  criteria were rewritten to what is still missing: a test, and a
  heading that makes `cairn context` name the rule.
- The either/or between a test and a toolbox row was closed for the
  test. The existing widget test at `notes_list_screen_test.dart:301`
  catches a list that sections by the flag alone, but not one that also
  reads it, and it does not check which card sits in which section.
