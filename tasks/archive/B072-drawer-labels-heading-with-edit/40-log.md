# B072 — log

## Baseline (9890705, before the first edit)

```yaml
branch: fix/B072-drawer-labels-header, cut from 9890705 (main, with
        F121's Settings tile and onSettings; kept as the plan says)
format:   "Formatted 165 files (0 changed)"
analyze:  "No issues found!"
test:     "00:48 +998: All tests passed!"
grep _LabelsHeading:          0
grep "label: 'Labels'":       notes_drawer.dart:96
grep "drawer's `Labels`":     4 hits — labels.md:5, slices/labels/labels.md:3,
                              slices/list/meta.yml:47, labels_screen.dart:29
```

## Red first

Written before the drawer changed, all eight failed on 9890705's drawer:
the three new drawer tests, the three `Edit` cases of the screen-tile
loop, and the two list tests that now tap `Edit`.

Then each mutation on the finished drawer, run against
`notes_drawer_test.dart`, and reverted from a saved copy:

| Mutation | Red |
| --- | --- |
| `_LabelsHeading(onEdit: onLabels)` replaced by the old `_ScreenTile(icon: Icons.label_outline, label: 'Labels', onTap: onLabels)` in the same place, above the rows | "Labels heads the label rows and is no tile" — `Found 1 widget with type "ListTile" that are ancestors`, the position half passing; plus the heading/Edit tests, which find no Edit |
| `Navigator.of(context).pop();` dropped from Edit's `onPressed` | "Edit closes the drawer and asks for its screen, over Notes / Archive / Work" — only those three |
| `if (labels.isNotEmpty) _LabelsHeading(...)` | "the heading shows with no labels, and when they could not be read" — only that one |

The mutation "put the `_ScreenTile` back" is taken in the heading's
place rather than beside it: beside it, two `Labels` texts make the
position check throw, red for a reason the test does not claim.

## Review round (accept, with items)

Two tests added, each red under its mutation and reverted:

| Mutation | Red |
| --- | --- |
| `_LabelsHeading`'s `Padding` wrapped in `InkWell(onTap: onEdit, ...)` | "tapping the Labels title opens nothing and leaves the drawer open" — only that one; the suite before it did not catch this |
| `Semantics(header: true, ...)` dropped around the title | "the Labels title is a heading to a screen reader" — only that one |

The class comment grounds the heading-with-no-labels on the old client
(its `app_drawer.dart:59` drew it unconditionally) and no longer claims
Keep does: nobody checked Keep. Rebased onto 2bf9507 (B051, core only;
no conflict). After the rebase `flutter analyze` flagged
`containsSemantics` as deprecated (`deprecated_member_use`, info); the
test uses `isSemantics`, the partial matcher that replaces it, and was
seen red again under the header mutation.

## Plan correction

`test/auth/no_secret_is_rendered_test.dart:326` walks the drawer's
`Labels` and `Create new label` into the labels screen, and the plan's
checklist did not name it. With the heading, tapping `Labels` taps a
title: three of its cases failed ("the list on the open phase renders
nothing either" and the two refused variants). Its walk now taps
`Edit`; the claim is unchanged, the file is outside the plan's list.

## Wording

The docs say "the Edit on the drawer's labels heading" rather than
"the drawer's `Labels` heading": the gate's third grep matches the
latter, and the doc is about the heading's button, not a `Labels`
entry.
