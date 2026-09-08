# Log

## Baseline, before the first edit

```
cd frontend && fvm flutter analyze   # No issues found!
cd frontend && fvm flutter test      # exit 0, all green
grep -c "static const opacity = 0.38" .../drawn_rows.dart          # 0
grep -c "Opacity(" .../drawn_rows.dart                             # 0
grep -c "DuplicatedParentLine.opacity" .../note_checkbox_test.dart # 0
grep -rn "drawnParentOpacity" frontend/                            # nothing
grep -c "checkedLineOpacity = 0.65" .../app_theme.dart             # 1
git diff --name-only -- frontend/                                  # nothing
```

Every Definition-of-done grep returns its pre-change value, and no line's
own expectation was already contradicted. The tree was clean.

## The new test had to be made to fail twice

Reverting `drawn_rows.dart` wholesale makes the test file fail to compile —
`DuplicatedParentLine.opacity` is not a symbol yet — which is a failure
that says nothing about the assertion. So it was run a second time with the
constant in place and only the `Opacity` removed: `it is fainter than the
ticked line it heads` fails on `Actual: <1.0>` for the copy's box. That is
the claim biting rather than the compiler.

Worth knowing for the next change here: an assertion written against a
constant that the same commit introduces cannot be shown to fail by
reverting the whole file.

## Where the tests went

The plan says "beside the geometry test", which sits in `which columns a
boxed line stands in`. A dim claim is not a column claim, so the three went
into a new group `what a drawn parent looks like` immediately after it —
beside it in the file, without making the neighbouring group's name a lie.
