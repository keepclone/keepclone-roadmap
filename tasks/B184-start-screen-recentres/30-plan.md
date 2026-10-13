# Plan: B184 — keep the start and opening screens still when what they say changes

Prepared at main d7080225 (2026-10-13) under a lead, with the maintainer
away. Every row below is the preparer's default and open to veto; a veto
of a layout becomes a follow-up task, not a reopening. No ADR is touched
(ADR-0038/P001 leave pixels to the shell). No core, message or binding
change.

## Open to veto

| # | Question | Default | Alternative(s) | Why the default |
|---|---|---|---|---|
| V1 | Act at all | **Act**: stop the move | Close the task with frames that show the move is harmless | The fix is the one B063 already made and documented; it costs two `build` methods and a few tests. The slow line and a stop are exactly the moments a person is looking at this screen, waiting |
| V2 | Where the column sits | **Hung from the top**, the connect screen's shape: `SafeArea > SingleChildScrollView(padding 24) > Align(topCenter) > ConstrainedBox(maxWidth 420) > Column` | (b) hung from a fixed line a third of the way down (a `LayoutBuilder` and a top padding of a third of the height), so the spinner sits near where it is today; the doc says why it differs. (c) centred as today | One shape for every full-screen state before the notes, and no number to pick. (b) keeps a spinner alone nearer the middle, which is how Android's launch screen sits, but it leaves less room under the column sideways at a large font, and on a normal launch both screens are gone before a screenshot catches them (`doc/toolbox.md`, the release check), so the spinner-alone frame is rarely seen. The frames show (a) beside today's centred look, which is what (b) would resemble |
| V3 | Which screens | **Both**: the start screen and the opening screen | Start screen only (the task's first scope); the opening screen as a follow-up | A launch goes from one to the other, and the opening screen changes the same way (slow line, stop, Try again). One fix, one test shape, one doc section |
| V4 | The 420 dp width cap | **Included**, as on the connect screen | No cap: the sentence runs the full width | It is the connect screen's shape exactly, and sideways it keeps a sentence to a readable line length instead of one 800 dp line |
| V5 | A shared layout widget | **None**: each screen writes the shape (five lines), and the doc names it once | One widget in `lib/shared/` used by the start, opening and connect screens | A shared widget needs a new `app -> shared` edge in `mobile/doc/slices/app/meta.yml`, and the connect screen would be its third user — a change to `B063`/`B058`'s tested layout with no behaviour to gain |
| V6 | A button whose sentence changes length while it stays on screen | **Accepted**: it moves by the difference. It happens only on the opening screen, after a confirmed sign-out fails ("Signing out did not finish. Try again." replaces the refusal) | Pin the buttons to the bottom of the screen, so no sentence moves them | The move comes after a question was answered and a wait, not under a finger on its way; and the one control that can come under a tap meant for Try again is Sign out, which asks first (`B205`). Pinning is a new look for two screens |
| V7 | Frames and a device step | **Frames from a throwaway widget test** (B058's way), today's tree and the change, upright phone, light; **no device step** | Frames from the emulator | The slow line and the stops cannot be made on the emulator on demand (the keystore answers), and on a normal launch both screens are gone before a frame catches them. A widget test with Roboto loaded draws the real layout at the emulator's size. The executor may add emulator frames if cheap |
| V8 | Where the doc says it | A **new trap section in `mobile/doc/architecture.md`**, beside the shell-wide scroll-view trap, binding both screens; `auth.md`'s connect-screen trap gains one sentence linking to it | Widen `auth.md`'s connect-screen trap to all three screens | The claim is shell-wide and the start screen is not auth's; a trap binds code, not the page that holds it |

Signals: none.

## Analysis

What a person sees today, and what moves (both screens: a `Column(min)`
inside `Center`; a change of the column's height `d` moves its top by
`d/2`):

| screen | from -> to | what moves |
|---|---|---|
| start | Starting… -> + slow line | spinner and "Starting…" go up by half the slow line's height (8 dp gap + one or two lines of `bodySmall`) |
| start | Starting… (or slow) -> a stop | the sentence's first line starts at a different height from the spinner's; with Try again the column is taller, so it starts higher |
| start | stop -> Try again -> Starting… | the button vanishes; the spinner reappears at its first place (no slow line after a press: `main.dart` `_tryAgain`) |
| start | Try again -> the same stop | sentence and Try again come back where they were (same content, same centring) |
| opening | "Opening your account…" -> + slow line | the line goes up by half the slow line's height |
| opening | opening line -> a refusal with Try again and Sign out | the sentence starts much higher than the line was, since the column gains two buttons |
| opening | refusal -> Try again -> opening line -> a refusal | the line jumps down to the middle, then the sentence jumps up again; a different refusal of another length puts the buttons elsewhere |
| opening | refusal -> Sign out -> confirmed -> sign-out fails | the sentence is replaced with buttons on screen; both move by half the length difference |

After the change every top edge is fixed: a line's place depends only on
what is above it. The first line (spinner, or "Opening your account…",
or a stop's sentence) is always at the column's top; the slow line and
the buttons are added below without moving anything above them.

Code today:

```yaml
mobile/lib/start_screen.dart:
  StartScreen.build: Scaffold > SafeArea > Center >
    SingleChildScrollView(padding 24) > _Starting | _Stopped
  _Starting, _Stopped: Column(mainAxisSize.min), centred children
mobile/lib/auth/opening_screen.dart:
  _OpeningScreenState.build: Scaffold > Center > Padding(24) >
    Column(min) [ _Opening | sentence, Try again, Sign out ]
  no SafeArea and no scroll view, against the shell-wide trap
  "A scroll view can end under the navigation bar"
mobile/lib/auth/connect_screen.dart (the shape to copy, B063):
  SafeArea > SingleChildScrollView(padding 24) > Align(topCenter) >
  ConstrainedBox(maxWidth 420)
drawn by: main.dart PhaseRoute only (StartScreen when there is no
  phase, OpeningScreen on Phase_Enrolled)
tests:
  mobile/test/phase_route_test.dart, group "a start the core refuses":
    drives the start screen through PhaseRoute over FakeCoreClient
    (_startingAfter(refusals:), the slow line, Try again)
  mobile/test/auth/opening_screen_test.dart: the opening screen over
    the harness, including "a keystore that did not answer" and
    "signing out from a failed open"
  mobile/test/auth/connect_screen_test.dart: B063's test shape —
    a phone-sized view (1080x2400 at 2.625) and a map of each
    control's getTopLeft, compared before and after
docs:
  mobile/doc/architecture/auth.md "A centred column moves every control
    when the keyboard opens" (binds connect_screen.dart)
  mobile/doc/architecture.md "A scroll view can end under the
    navigation bar" (binds lib/**/*_screen.dart)
```

## Implementation strategy

1. **The start screen.** `StartScreen.build` takes the connect screen's
   shape: `Scaffold(body: SafeArea(child: SingleChildScrollView(padding:
   EdgeInsets.all(24), child: Align(alignment: Alignment.topCenter,
   child: ConstrainedBox(maxWidth 420, child: _Starting | _Stopped)))))`.
   `_Starting` and `_Stopped` are unchanged. The class comment says in
   one line why the column hangs from the top, and links nothing.
2. **The opening screen.** `build` takes the same shape around the same
   `Column` and children. It gains `SafeArea` and the scroll view the
   shell-wide trap asks for.
3. **The doc (V8).** A trap section in `mobile/doc/architecture.md`,
   heading the claim — a centred column moves everything in it when
   what it shows changes height — binding `mobile/lib/start_screen.dart`
   and `mobile/lib/auth/opening_screen.dart`: why, the shape, and the
   one move left (V6). `auth.md`'s connect-screen trap gains one
   sentence pointing at it.

Rejected on the way:

- **Reserving room** (laying out the slow line or a button invisibly so
  the height never changes): the sentences differ in length, so the
  height still changes, and an invisible button is a hit target to
  guard.
- **An `Align` with a non-top alignment** (`Alignment(0, -0.3)`): any
  alignment but the top moves the top edge when the height changes.
- **A spinner on the opening screen** to match the start screen: not
  asked; a look change.

## Files to modify

| file | why |
|---|---|
| `mobile/lib/start_screen.dart` | `StartScreen.build`'s wrappers; one comment line on why |
| `mobile/lib/auth/opening_screen.dart` | `build`'s wrappers; one comment line on why |
| `mobile/test/phase_route_test.dart` | the start screen's claims, beside "a start the core refuses" |
| `mobile/test/auth/opening_screen_test.dart` | the opening screen's claims |
| `mobile/doc/architecture.md` | the trap section (V8) |
| `mobile/doc/architecture/auth.md` | one sentence in the connect-screen trap linking to it |

Frames go in the task directory, not the checkout (below).

## Task checklist

1. Baseline: `fvm flutter analyze` and `fvm flutter test` at the branch
   point; record counts.
2. Draw the "before" frames from the base tree (below).
3. Write the tests (claims below); the ones that can fail at base fail
   there.
4. Change both `build` methods.
5. Draw the "after" frames.
6. The doc sections.
7. Format, analyze, test; `50-result.md` with the frames' path.

## Tests: what has to be proven

Widget tests on a phone-sized view (B063's 1080x2400 at 2.625), named
after behaviour; each compares positions (`getTopLeft` or `getRect`)
across a change in what the screen says. The executor picks the
mutation that shows each one load-bearing.

In `mobile/test/phase_route_test.dart`, through `PhaseRoute` and the
shared fake:

- the spinner and "Starting…" do not move when the slow line appears
- a stop's sentence starts where the spinner started — for a stop with
  Try again and one without
- after Try again the spinner is drawn where it was first drawn
- the same stop after Try again draws its sentence and Try again where
  they were (this one holds at base too; it guards the button against a
  later change)

In `mobile/test/auth/opening_screen_test.dart`:

- "Opening your account…" does not move when the slow line appears
- a refusal's sentence starts where "Opening your account…" started
- after Try again the opening line is back at that place, and the same
  refusal draws its sentence, Try again and Sign out where they were

Every existing test in both files passes unchanged.

## Frames for the maintainer

A throwaway widget test draws them, as `B058`'s did: Roboto loaded from
the pinned Flutter's `material_fonts`, the phone view above, upright,
light only (nothing changes a colour).

```yaml
states:
  start:   Starting…; Starting… with the slow line; the keystoreSilent
           stop (sentence and Try again); the deviceFull stop (no button)
  opening: Opening your account…; with the slow line; a refusal with
           Try again and Sign out
trees:   before (the branch point) and after, one png per state each
out:     artifacts-<sha>/ in this task's directory; sha: the commit the
         after frames are drawn from, short
files:   every file prefixed B184-, the scratch test beside the frames
never:   a golden file, a font or the scratch test under mobile/
```

No device step. The executor may add emulator frames if they are cheap
to make; they are not required.

## Boundaries

- **Only the files in *Files to modify*.** In `start_screen.dart` only
  `StartScreen.build` and its class comment change: `StartStop`, its
  sentences and flags, `_Starting` and `_Stopped` stay as they are. In
  `opening_screen.dart` only the wrappers in `build` and the class
  comment change: the `Column`'s children, `_Opening`, `_busy`,
  `_slow`, `_said`, `_tryAgain`, `_signOut`, the pauses and the
  attempts stay.
- **`lib/main.dart` is not touched**: the attempts, the pauses and the
  `slow` flag are the route's and stay.
- **`connect_screen.dart` is not touched**: its shape is the model, and
  `B058`'s sideways tests hold it.
- **No sentence and no button changes**, and nothing a button sends.
- **No shared widget and no slice edge** (V5): `mobile/doc/slices/` is
  not edited.
- **Not this task**: `TroublePanel`, the passphrase and devices screens'
  "Reading your account…" lines, and every other centred state.
- **No core, message or binding change**; no new dependency; nothing in
  `frontend/`; no ADR.

## Definition of done

Product checks (`doc/toolbox.md`):

```sh
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
```

Assumptions about the tree, to check before the first edit:

- `Center(` appears once in `start_screen.dart` (`StartScreen.build`)
  and once in `opening_screen.dart` (`build`).
- `StartScreen` and `OpeningScreen` are built in `lib/main.dart` only;
  tests build `OpeningScreen` directly in `opening_screen_test.dart`
  and `no_secret_is_rendered_test.dart`.
- No test finds `Center`, `Align` or `SingleChildScrollView` on either
  screen.
- `phase_route_test.dart` already has a way to hold the route on the
  slow line (`_startingAfter(refusals:)` with a pause running), and
  `opening_screen_test.dart` one for the opening's slow line.

## Risks

- **The spinner at the top reads like an unfinished page.** The frames
  show it beside today's; a veto (V2's (b)) is a follow-up.
- **An existing opening-screen test at the default 800x600 view taps a
  button the new scroll view puts elsewhere**: the column now starts at
  the top, so every button is higher, not lower; a failing tap would
  show it.
- **`B176`** (backlog, v2.1: start over on a phone whose notes will not
  open) adds to the start screen's stop; whichever lands second keeps
  the shape.
- **A claim that cannot fail at base** passes for the wrong reason: the
  first-line claims must fail on the base `build` methods; the
  "same stop again" claims hold at base by design.
