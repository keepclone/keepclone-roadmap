# Give the editor's controls their own chrome, not a bar's

# Abstract

The bottom bar is a filled surface across the screen; the controls
themselves carry nothing

# Context

The editor's bottom strip is a `BottomAppBar`
(`editor_bottom_bar.dart:102`, `markup_toolbar.dart:37`), so it paints a
full-width surface under plain `IconButton`s. Once the strip floats above the
keyboard (`B014`) that surface is a band of colour separating the note from
the keyboard, and the controls inside it read as part of the band rather than
as things to press.

The app bar has the opposite problem: pin and archive
(`note_editor_screen.dart:169-188`) are bare icons on the app bar's own
colour, with nothing marking their hit area.

What is wanted is chrome on the *control*:

- Each icon button on the action row sits on a circular filled background,
  which is what separates it from the note behind it.
- Each app-bar icon button sits on a filled rounded rectangle.
- The formatting row is the exception, because there a fill already means
  something: a style toggle carries one only while it is on, and then a
  rounded rectangle. Clear formatting and close carry none, and acknowledge a
  press by flashing that same fill twice rather than keeping it.
- The strip itself paints nothing of its own.

`frontend/CLAUDE.md` puts colour decisions in
`lib/core/theme/app_theme.dart` and asks for components to be styled through
`ThemeData` rather than widget by widget, so the fill and radius belong in a
theme, not inline in each button.

## What the strip's background does afterwards is `F056`'s

This task was first written as "the strip has no background, full stop". That
is not what the two bars should end up doing: the app bar and the bottom
strip both paint a surface *while the note scrolls under them*, and neither
paints one at the edge it is joined to — top for the app bar, bottom for the
strip. That behaviour, on both bars, is `F056`, split out on 2026-08-15
because it is a different piece of work: it needs the note's scroll position,
which the controls' chrome does not.

What this task owes `F056` is a strip whose background is *some widget's*
business rather than `BottomAppBar`'s baked-in surface, so that adding the
scroll-aware one later is an addition and not an undo. Until `F056` lands the
strip paints nothing, which is the correct resting state anyway: a note short
enough not to scroll gets no surface under either bar.

# Goal

The editor's icon controls carry their own background — circles on the action
row, rounded rectangles in the app bar, and in the formatting row a rounded
rectangle only while a style is on — and the strip behind them carries none.

# Acceptance Criteria

- The bottom strip paints no background: the editor's surface shows through
  behind it, with no divider, elevation or shadow of its own, in either row.
- Every icon button on the action row — add, colour, formatting, undo, redo,
  more — has a circular filled background sized to the touch target.
- Every icon button in the editor's app bar — pin, archive — has a filled
  rounded-rectangle background, and that fill is the same whether the note is
  pinned or archived or not.
- In the formatting row, H1, H2, Aa, bold, italic and underline carry no
  background while off, and a filled rounded rectangle while on.
- Clear formatting and close carry no background either. A press flashes that
  same fill on and off twice, quickly, and leaves them bare; what the press
  *does* happens exactly when it does today, with nothing waiting on the
  flash.
- A disabled control is still legible as disabled: fill and icon both change,
  and contrast stays at 4.5:1 in both brightnesses
  (`frontend/CLAUDE.md`, Accessibility).
- An unfilled control's icon clears 4.5:1 against the surface behind the
  strip, since in the formatting row that is what it sits on.
- Fill colours are the roles named under **Decision** below, taken from
  `Theme.of(context).colorScheme`; the shapes are set through a theme rather
  than repeated on each `IconButton`; no hardcoded `Color`
  (`frontend/CLAUDE.md`, Theming).
- Every existing `tooltip` survives, on every control on both rows and in the
  app bar. `B012` will add `Semantics` labels on top of them; this task must
  not take away what it is going to build on.
- Both brightnesses checked, since the app follows `ThemeMode.system`.

# Decision

## Which role fills a control

Two families, because a fill answers a different question in each.

**An action control is filled whenever it is on screen** — the whole action
row, and pin and archive. The fill marks the hit area and says nothing else;
where such a control has a state, its glyph already carries it.

| State | Fill | Foreground |
| --- | --- | --- |
| enabled | `surfaceContainerHighest` | `onSurface` |
| disabled | `surfaceContainerLow` | `onSurfaceVariant` |

**A formatting control is filled only while it is on.**

| State | Fill | Foreground |
| --- | --- | --- |
| off | none — the strip shows through | `onSurface` |
| on | `secondaryContainer` | `onSecondaryContainer` |

Nothing in the formatting row is ever disabled: the row is only shown on a
note this device may write (`note_editor_screen.dart:347`).

**Neutral, not `secondaryContainer`, for an action's resting fill** —
confirmed by the user on 2026-08-15. The seed of this app *is* amber
(`app_theme.dart`), so `secondaryContainer` is a pale amber: filling every
control with it would put the app's accent on eight buttons that mean nothing
in particular, and would leave the style toggles — the one place where "on"
has to be visible — with no colour left to say it with. It is the same trap
`StatusColors` is written to avoid, one role over. The neutral
surface-container ramp says "this is a control" without saying anything else,
and it is what this screen already reaches for: the attention strip above the
body is `surfaceContainerHighest` on `onSurfaceVariant`
(`note_editor_screen.dart:525-537`).

**Disabled loses its chrome rather than its contrast.** Material's default
disabled icon button is `onSurface` at 12% behind `onSurface` at 38%, and 38%
does not reach 4.5:1 in either brightness. Here the fill drops to
`surfaceContainerLow` — nearly the surface behind it, so the control visibly
stops looking pressable, which under this task's own premise is the strongest
disabled signal available — and the icon steps down one role, from `onSurface`
to `onSurfaceVariant`. Fill and icon both change, and every pair above clears
4.5:1 in both brightnesses with room to spare (worst case, disabled in light,
is about 8:1 off the Material tonal ladder).

**`outline` is not available for the disabled icon**, tempting as it is: it
is a 3:1 role, not a 4.5:1 one. On `surfaceContainerLow` in the light scheme
it lands near 4.1:1 and fails the criterion above. That is the kind of thing
that is only visible if someone computes it, which is why the contrast is
asserted in a test rather than judged by eye.

## Pin and archive keep a neutral fill, on or off

Put to the user on 2026-08-15 and settled there. Both are toggles, and this
task makes a filled rounded rectangle mean "on" three inches below them in the
formatting row, so the question is real: should a pinned note show a pinned
*button*?

No. The glyph already flips — `push_pin` against `push_pin_outlined`,
`unarchive` against `archive_outlined` — and the tooltip flips with it, so the
state is said twice before any fill is involved. A third signal would buy
nothing, and it would put the app's accent in the app bar, where the accent
currently means nothing at all. The fill in the app bar marks a hit area; the
fill in the formatting row reports a state. They are told apart by where they
are, which is the same way the two rows' shapes are told apart.

## Clear formatting and close blink rather than fill

Also settled with the user on 2026-08-15. Both sit in the formatting row and
neither has an on-state, so a permanent fill there would read as a style that
is stuck on. Bare is right at rest — but bare with no acknowledgement makes
them the only two controls on the screen that answer a press with nothing,
and clear-formatting on an unformatted selection changes nothing visible to
answer with.

So they flash: on a press, the *same* fill a live toggle wears appears and
disappears twice, quickly, and the button is bare again. Two flashes rather
than one, because one is indistinguishable from a toggle that turned on and
straight off again.

Concretely: about 80ms visible, about 60ms dark, twice, so the whole
acknowledgement is under 300ms — tuned by eye within that, since "very
quickly" is what was asked for and a number is only the starting point. The
flash is feedback and never a gate: `onPressed` does what it does today, at
the moment it does it, and the animation runs beside it. Pressing again while
one is running restarts it rather than queueing.

Material's own ripple stays. It starts on touch-down and reports *where* the
finger landed; the flash starts on the press and reports that something
happened. They are not the same statement and the second does not replace the
first.

## Corner radius

**12** wherever a control is a rounded rectangle — the app-bar buttons and an
active style toggle alike. Material's icon-button container is 40x40, so 12
reads unmistakably as a rounded rectangle beside the circles on the action
row, and it is Material 3's `medium` corner token — one step above the 8 this
app already uses for panels (`_AttentionStrip`, `recovery_kit_dialog`), which
is right for something smaller and pressable. One radius, not two, because
"rounded rectangle" has to be a single recognisable shape for the app bar and
the formatting row to be read as using the same one.

The action row's shape is `CircleBorder`, so it carries no radius of its own.

## How the shapes are applied

A **scoped `IconButtonTheme`**, not a global one. `ThemeData.iconButtonTheme`
would put a filled background on every `IconButton` in the app — the drawer,
the list, settings — which is not what was asked for. `IconButton.filledTonal`
is rejected for the same reason the fill is: it hardcodes
`secondaryContainer` and Material's disabled alphas, both of which this task
overrides, so it would be a constructor whose defaults are all replaced.

`app_theme.dart` gains three `IconButtonThemeData` builders — circular
action, rounded action, rounded toggle — over two shared private styles, and
each of the three places wraps its controls in an `IconButtonTheme` with the
right one. Colour stays decided in exactly one file, and no `IconButton`
repeats a shape.

# Evidence

- User report, 2026-08-15: the bar "should not have a background but only
  the icon-btns should have a circular background"; the app-bar buttons
  "should have a rectangle background with rounded-corners"
- User revision, 2026-08-15: "the icon buttons surface always render (appbar
  rounded rectangle, bottombar circular (but the text formatting buttons do
  not render background surface unless active and if active it is rounded
  rectangular)"; clear formatting and close are "bare, like toggles, but on
  tap they blink the surface twice very quickly, before they render bare
  again"; pin and archive keep one neutral fill whatever their state
- `frontend/lib/notes/presentation/note_editor/widgets/editor_bottom_bar.dart:102-123`
  — the `BottomAppBar` and its bare `IconButton` row
- `frontend/lib/notes/presentation/note_editor/widgets/markup_toolbar.dart:37`
  — the second `BottomAppBar`, and `:105-119` where `_BlockStyleButton`
  colours its `Text` label by hand
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:169-188`
  — the app bar's two actions
- `frontend/lib/core/theme/app_theme.dart` — where colour is decided, and
  the only place it may be
