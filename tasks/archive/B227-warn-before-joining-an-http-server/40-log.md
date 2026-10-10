# Log: B227

Executed under a lead, on `fix/B227-warn-before-joining-an-http-server`,
cut from main `52a4a96a` (B226 landed).

## The plan's assumptions, checked at 52a4a96a

```yaml
generated names (Command.addressVerdict(typed:), Reply_AddressVerdict
  with verdict, enum AddressVerdict empty|unusable|https|http,
  Failure_PlainHttpNotConfirmed), re-exported by core_bindings.dart:
  held. messages.dart :61-78, :709, :1360, :2278; keepclone_core.dart
  exports messages.dart, core_bindings.dart re-exports the package
connect_screen.dart compiles beside two AddressVerdict names:
  held, by `import '../core/core_bindings.dart' hide AddressVerdict`
  with a three-line comment naming B227
three methods take required plainHttpConfirmed; true at four places
  with one comment: held. Five calls (createAccount and its enrol are
  one place); the one comment is above _connect's enrol
no verdict wrapper in core_account.dart, no answer in FakeCoreClient:
  held
refusalSentence has no PlainHttpNotConfirmed arm: held (default arm)
the address field is disabled while Test connection runs:
  held for ServerInfo (enabled: !_busy); the Dart verdict is read
  before _busy is set, which is what the plan changes
no golden-path fixture holds a connect-screen command: held. Only
  typing.json mentions enrolment, in a comment saying it is not there
server_address.dart imported only by connect_screen.dart and its test:
  held; named also in mobile/doc/architecture/auth.md and
  mobile/doc/slices/auth/auth.md
B226 left security.md and ADR-0044 naming B227, and one sentence in
  auth.md's caution section: held, with a difference. auth.md has two
  passages: three sentences in "The verdict is server_address.dart"
  and a whole paragraph "Every join and create passes
  plainHttpConfirmed: true, because the screen does not ask yet".
  doc/adr/README.md's 0044 row names B227 too. All are rewritten here
line numbers: moved by B226; the plan's ranges are read as places, not
  lines
```

## What happened

- The veto table's rows 1 to 7 are used word for word. Not in the
  table: the warning's words are `bodyLarge`, the size of the box's
  title (a `ListTile` title). At `bodyMedium` the frames showed the
  consent sentence larger than the warning it answers. The old caution
  was `bodySmall`.
- The two layout traps on `connect_screen.dart` hold: the warning and
  the box are inside the join form, which appears at once; a new test
  shows ticking the box moves no control, and the sideways
  largest-font position tests now run over the http form too (16
  instead of 8).
- Dead end in the tests: after an edit of the address, `enterText`
  ends with `idle()`, not a frame, so Test connection was not built yet
  when the helper tapped it. The helper pumps once after typing; the
  old tests never met it because they typed into a fresh screen.
- The default 800x600 test view puts Connect and Create below the
  fold once the warning is up; the new tests scroll a control into
  view only when it is off screen (`_press`), so the old tests'
  positions are unchanged.
- `FakeCoreClient.plainly` gains one arm and a private static
  `_verdictOn`, which reads the scheme only (T083 edits the same file).
  `no_secret_is_rendered_test.dart`'s fallback became `plainly` as the
  plan says, so its other walks now get `plainly`'s answers to a batch
  and to an emptying as well; all of them pass.
  `largest_font_sideways_test.dart` changed only the connect screen's
  fallback; its other three fakes answer no verdict and need none.
- No core library in this worktree. Asked the lead whether to build
  one for `tool/measure` and `golden_path_check.py`; answer: no, the
  core is built only in the review slots; skip both, write the commands
  under "Device check", and the reviewer runs them. Both files are
  changed and unrun. `golden_path_check.py --help` was run to show the
  module still parses.
- Fold-in: B226's review noted a 101-character line in `auth.md`; it was
  in the section this task rewrote and is gone.
- Frames: a throwaway widget test drew the real `ConnectScreen` on the
  fake core, `AppTheme` light and dark, Roboto and Material Icons from
  the pinned SDK, 412 logical wide at 2x; at font scale 2 the canvas is
  1700 logical tall so the whole form is in one frame. Deleted, never
  committed. A first set at `44ea291d` was redrawn at `f3a48276` after
  the size change above.
- Emulator: not touched.

## Rebase onto 1de4f4ee (lead's request)

- `git rebase 1de4f4ee` (B049 and B127 landed): no conflict. One
  commit, footer `Closes B227`, new tip `33331a9c` (was `f3a48276`).
- `git diff f3a48276 33331a9c -- mobile/lib/auth` is empty, so the
  frames were not redrawn; their folder is renamed `artifacts-171052df/`.
- At `33331a9c`: `fvm dart format .` 0 changed; `fvm flutter analyze` no
  issues; `fvm flutter test` +2246, all passed; `cairn adr check` and
  `cairn arch check` no findings.
- 2026-10-11 review round 1 at 33331a9c: exit accept, 0 findings, 2 notes (the dialog test checks one phrase per paragraph; the box sits about 8 dp right of the padlock), no RFC. The reviewer ran its own probes, tool/measure and the golden path on the emulator against its own stack. The sentences (rows 1 to 7) are open to the maintainer's veto; frames under artifacts-171052df/.
- 2026-10-11 lead rebased the branch onto main 2dbd33b5 with no conflict; new tip 171052df. Rerun in agent1: dart format 0 changed, analyze no issues, flutter test +2274 all passed, cairn adr check and arch check no findings. Frames directory renamed to artifacts-171052df (content unchanged).
