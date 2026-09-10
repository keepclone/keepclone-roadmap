# Log — B030

## Baseline, before the first edit

`main` at `2151afb`, branch `fix/B030-read-only-note-refuses-the-caret`.

```
cd frontend && fvm flutter analyze   → No issues found! (exit 0)
cd frontend && fvm flutter test      → +1968: All tests passed (exit 0)
```

Nothing in the tree to explain away, so every hit below is this change's.

## A press over the title clears the body's selection on desktop anyway

The reverse direction of the one-selection rule — a range in the title
clears the body's — was first proved through a long press on the title, and
it passed on the tree before the change. AppFlowy wraps its `header` in
`IgnoreEditorSelectionGesture`, a `canTap` interceptor; the *desktop*
selection service consults it and answers a refused press with
`updateSelection(null)`, so the body's selection was already going. The
mobile service keeps the same interceptor list and never asks it, so nothing
of the kind happens on a phone — and a widget test always builds the desktop
one. A gesture-driven test for that direction would therefore have passed
without the rule and proved nothing about the device it was written for.

The test now drives the title's selection with no pointer over the editor,
which is what `Select all` in the title's own popup and Ctrl+A do. It fails
on the tree before the change, as do four others in the group. This is the
same shape as the plan's own argument against a gesture interceptor, one
level further out: it is not only that a rule built on a gesture would be
inert on a phone, it is that a *test* built on one is.

## What the plan expected of the widget's own tests

Step 6 asks that both new test sets fail on the tree before step 2.
`read_only_selection_test.dart` drives a widget that does not exist there,
so it fails to compile rather than to assert; only the screen-level set can
carry that claim, and it does — five of its eight fail, and the three that
pass are the ones asserting nothing changed.
