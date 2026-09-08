# Log

## Baseline

Cut from `main` at `606c796`, one doc-only commit past the `37332e0` the
plan was written against. Before the first edit: `fvm flutter analyze`
clean, `fvm flutter test` `+1857: All tests passed!`. Nothing in the gate
was already failing, so every line below is read against green.

## The plan's two lines about `IconButtonTheme` are one line

The plan asked for a fill-less entry in `AppTheme` *and* for no
`IconButtonTheme` on `ChecklistMenu`. Both hold: `PopupMenuButton.style`
takes a `ButtonStyle` and hands it straight to the `IconButton` it builds
(`popup_menu.dart:1707`), where `IconButton` merges it over its own
defaults, so `AppTheme.bareGlyphs(...).style` states the chrome in the
theme file and needs no wrapper. Nothing had to be resolved against the
maintainer.

## `Clip.none` is not what makes an overhanging control tappable

The plan's mechanism — centre each control on its line box, and the
48dp box "overhangs that box by the same amount at each end — so the
stack does not clip" — is right about the shape and wrong about what the
overhang costs. A child positioned past its `Stack` is not merely
clipped: `RenderBox.hitTest` refuses any position outside its own size
before it asks a child at all, so the overhang would have been drawn,
looked pressable and answered nothing. `Clip.none` buys back the
painting and not the taps.

So the overhang is *inside* the stack: the field carries it as padding,
and the 45 and 24 around the title pay for it, which leaves B027's two
figures stating the same distances they always did. Written down as a
trap, because the next person to position something over that field will
reach for `Clip.none` first.

## The clear button had to be told it is part of the field

Not in the plan, and it is what would have made the control useless on
two of the three platforms this client ships to. `EditableText`'s default
tap-outside handling drops the field's focus on **pointer-down** for
every desktop platform and for every mouse anywhere
(`_EditableTextTapOutsideAction`, `editable_text.dart:6541`); only a
touch pointer on a phone is exempt. "Outside" is decided by tap region,
not by what is drawn over the field — so the focus-gated button would
have rebuilt away under the pointer and never fired. `TextFieldTapRegion`
is the fix, and it is what Flutter's own suffix icons ride in.

Held by a test that taps with a mouse rather than a finger, which is what
makes it fail on this host's default Android platform too. Removing the
wrapper was tried on purpose: the test fails on the focus check, so it
can fail.

## Two figures are read off the theme rather than stated

`ThemeData.materialTapTargetSize` is platform-dependent — `padded` (48dp)
on Android and iOS, `shrinkWrap` (the 40dp fill itself) on every desktop
— and both the overhang and the anchor are measured off it. Hardcoding
48 would have put every control 4dp off on Linux desktop and on the web,
where nothing in the suite runs.

## The 4dp the anchor gives back

Each control is anchored 4dp past the field's right edge so that its
*fill* ends on the note's own ruler, the line the app bar's trailing
action already ends on. The cost is that the outermost 4dp of the touch
target — transparent padding, never the fill — falls outside the stack
and is dead to taps, by the rule above. Taken deliberately: the fill is
what a finger aims at and it is live to its last pixel, and a pill 4dp
inside the ruler under an app-bar pill that ends on it would be visible.

## After the rebase onto F067: the focus gate was wrong on a device

Found by looking, which is what the by-hand check is for. `F067` landed
first and the branch was rebased onto it; the suite stayed green and the
picture did not. With the caret in a body line the title's clear button
was still drawn.

The cause is not F067's. **The screen's one-caret rule runs one way**:
`_onTitleFocusChanged` clears the body's selection when the title takes
focus, and nothing does the reverse, because AppFlowy places a selection
from a tap without moving Flutter's focus. So `titleFocus.hasFocus` is
still true while the caret blinks in the body — and the description's
"`B026` already gave the screen the title's `FocusNode`, so the
condition is read, not built" reads that node as the whole answer, which
it is not.

The rest of the screen never believed it either: `canFormat` is
`editorState.selection != null`. The gate is now the pair —
`hasFocus && selection == null` — and the two controls flip together,
which is what "the note has one caret" means on screen. Read off the
device, before and after:

```text
caret in the title      focused=true  clear=shown   formatting=disabled
after tapping a line    focused=true  clear=shown   formatting=enabled   <- wrong
after the fix           focused=true  clear=absent  formatting=enabled
via F067's '+ List item' row, after the fix
                        focused=true  clear=absent  formatting=enabled
```

**No widget test that taps the editor would have caught it**: in a widget
test the tap moves focus and on a device it does not. The regression test
therefore sets `editorState.selection` directly, the way the rest of that
file drives the caret, and it fails without the fix.

Written down as a trap. It is the other half of one already on that page
— the editor's node reports focus for a descendant, the title's reports
focus it no longer deserves, and neither answers where the caret is.

## What is left, and is not this task's

The title's `TextField` keeps Flutter focus after the body takes the
caret, so it goes on painting its own cursor: on a checklist note the
title's caret and the body line's are both visible at once, which is what
`B026` says must never happen. Nothing here can fix it without taking the
one-caret machinery apart, which is the screen's and not this control's.
