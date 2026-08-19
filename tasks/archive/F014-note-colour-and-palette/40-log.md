# Log

## The plan's derivation constant does not clear the plan's own gate

`30-plan.md` said to take the derived dark's lightness as the median HSL
lightness of the eleven table darks, and to hold the derivation to
`onSurface` clearing 4.5:1 over it in dark. Those two are incompatible. The
median is 0.251 (Peach's `#692B17`), and at 0.251 the derived dark for Sand
reads 3.72:1 — Sand's light value is fully saturated, and keeping the
saturation at that lightness leaves a colour far brighter than Keep's own
`#7C4A03`.

Measured the whole band instead. `onSurface` over a fully saturated colour in
the dark scheme reaches 4.69:1 at lightness 0.20 and 4.49:1 at 0.205, with
the worst hue at 60 — pure yellow. **0.20 is therefore the constant**, and it
is a better-founded one than the median: it holds for *every* hue rather than
for the eleven this app happens to ship, which is what the derivation is for.
It is still inside the `[0.18, 0.30]` band the plan named, and inside the
range Keep's own darks occupy (0.145 to 0.324).

## The bar's alpha is a ceiling, not a preference

The plan left the alpha for `barSurfaceOf` to "comparable to the uncoloured
step". That underdetermines it, and the binding constraint turned out to be
somewhere else: an off style toggle and a disabled action sit on that bar with
no fill of their own, so `onSurface` over it has to clear 4.5:1. Measured per
swatch: 0.07 leaves Fog at 4.54:1 in dark and 0.08 drops it to 4.46. So 0.07,
and the contrast test carries both halves — the floor and the step's size —
rather than the number being a taste in a doc comment.

## A `Chip` paints an opaque `canvasColor`, and no chip property reaches it

The plan predicted a risk here and named the wrong mechanism: it expected
`_ChipDefaultsM3.backgroundColor` to be the lever. It is not one.
`RawChip` wraps itself in a `Material` with no colour, and a `Material` of the
default `canvas` type falls back to `ThemeData.canvasColor` — `surface` under
M3 — while `backgroundColor` only reaches the `Ink` *inside* it, which the M3
defaults leave unset. Verified by reading the `RenderPhysicalShape` a chip
paints: opaque `#FFF8F2` in the light scheme.

So the label chips would have been grey blobs on every coloured card. The
lever is the theme, and it is now `AppTheme.chipsWithoutAFill`. It cost one
file the plan did not list — `note_label_chips.dart`, the editor's own chips,
which sit in the middle of a screen the task requires to be all one colour.
Recorded as a trap on `notes-list.md`, since the fact is Flutter's and not
this app's.

## `surfaceOf` takes a `String?`, and the non-string case moved

The plan's test list asked `note_palette_test.dart` to prove that "a
non-string" renders null. It cannot: `surfaceOf` takes a `String?` because
every call site has one, and widening it to `Object?` would invite a caller
to pass anything. The place a non-string can actually arrive is
`NoteSnapshot.fromJson`, where `json['colour'] as String?` would throw on a
writer that sent a number — and a note whose payload throws is a note
quarantined over its decoration. The guard is an `is String` test there, and
the case is proved in `payload_format_test.dart`.

## The done gate's placeholder grep is broader than what it meant to catch

`grep -rn "not built yet" frontend/lib/notes/presentation/note_editor/` still
returns two hits. Both predate this task and are about other features: the
generic `not_yet_implemented_dialog.dart` ("This is not built yet.") and a
doc comment in `note_editor_screen.dart` about the bar's remaining
placeholders. The string the check was written for — "Note colours are not
built yet." — is gone.

## Two documents outside the plan's list were claiming this was unbuilt

`doc/prototype.md` and `frontend/doc/architecture/scope-and-limits.md` both
listed "background colors/images" as planned-and-unbuilt. Half of that is now
false. Narrowed both to background *images*, which stay out of scope, and
added the built line to the prototype's list.

## The ADR id collided at rebase, and the rule reads as forbidding the repair

`F058` landed on `main` during this task and minted ADR-0032; this branch had
minted the same id. Nothing could have caught it earlier: `cairn adr check`
passed on both branches, because on each one the number was free. The rebase
conflicted in `doc/adr/README.md` and this record became ADR-0033 — the file,
its `id`, its heading, its reverse-edge comment and nine references across
code and docs. `00-RULES.md` says "a record is never renumbered", which reads
as forbidding exactly that; taken to govern the corpus rather than an
unlanded record, it does not, and the id on `main` is the one that stands.
