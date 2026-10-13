# Log — B184

- 2026-10-13 prepared from main d7080225 under a lead. V3 (both the start screen and the opening screen) stands; the lead widened the abstract to name both.

## Execution, from main 4a0acbfe under a lead

- The plan's four tree assumptions held at 4a0acbfe:
  - `Center(` once in each file: `start_screen.dart:134`,
    `opening_screen.dart:203` (grep).
  - `StartScreen(` and `OpeningScreen(` are built in `lib/main.dart`
    only; tests build `OpeningScreen` in `opening_screen_test.dart` and
    `no_secret_is_rendered_test.dart` (grep over `lib/` and `test/`).
  - No test finds `Center`, `Align` or `SingleChildScrollView`; the only
    layout finders in the three test files are `Scrollable` under a
    `Drawer` and the notes list (grep).
  - The route's first frame shows "Starting…" without the slow line and
    one `pump()` later shows it, over `_startingAfter(refusals: 99)`;
    the opening screen's first frame and `_openingAfter(refusals: 99)`
    do the same.
- The plan's Risks say every first-line claim must fail at base. One
  half of "after Try again the spinner is back at that place" cannot:
  after a press the route clears the slow flag, so at base the spinner
  comes back to its first place too (the plan's Analysis table says
  so). The test also checks the spinner is drawn at the height the
  stop's sentence started, which fails at base (401 vs 417 dp). The
  opening screen's Try again test does the same.
- The spinner frame after Try again needs the start held:
  `WithholdingCore` holds `Command_Start` (and `Command_Open` on the
  opening screen), or a refused start can land before the frame is
  drawn.
- The frames test runs from outside the checkout:
  `fvm flutter test <absolute path>` from `mobile/` resolves
  `package:keepclone`, and the shared fake is imported by a `file:///`
  URI. Nothing was put under `mobile/` for it.
- The spinner draws as a dot in a frame taken on the first animation
  tick; the frames pump 400 ms first.
- The "same stop again" claims hold at base by design, so the centred
  layout cannot show they fail. The mutation used instead draws a stop
  40 dp lower once Try again has been pressed (a top-level flag in
  `start_screen.dart`, a state field in `opening_screen.dart`). Run
  together with the group, the start screen's flag was already set by
  the test before it, so that test passed; run alone, it fails. A
  mutation built on a global has to be run test by test.
- Rebased from 4a0acbfe onto main e30998e2 (D038, docs only) at the
  lead's request: no conflict. D038 changed only the index table of
  `mobile/doc/architecture.md`, and the new trap section stays after
  the scroll-view one. Tip 02fccde6 -> a536ef99. After the rebase:
  format 0 changed, analyze clean, 2290 tests passed, `cairn arch
  check` no findings. The frames directory was renamed to
  `artifacts-a536ef99/`; the frames were not redrawn, since
  `mobile/lib` and `mobile/test` did not change.
- 2026-10-13 review round 1 at a536ef99: exit accept, 0 findings, no RFC; the reviewer ran both mutations (its own per-state version of the second) and looked at all 14 frames. Noticed by the reviewer, not a finding: the opening screen's keystore sentence shows the platform's message (auth.md:471 says so on purpose) while the start screen keeps it in the log; a product wording question outside this task. Rebase onto d7065f1f follows, with the gates run again.
- Rebased from e30998e2 onto main d7065f1f (D039, docs only, nothing
  under `mobile/`) at the lead's request: no conflict. Tip a536ef99 ->
  558094d1. After the rebase: format 0 changed, analyze clean, 2290
  tests passed, `cairn arch check` no findings. The frames directory
  was renamed to `artifacts-558094d1/` and not redrawn.
