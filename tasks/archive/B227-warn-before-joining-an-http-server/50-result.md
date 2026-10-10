# Result: B227

## Commit

On `fix/B227-warn-before-joining-an-http-server`, tip `33331a9c`,
rebased onto main `1de4f4ee` (first cut from `52a4a96a`); committed by
the executor under the lead's permission:

```text
fix(auth): warn before joining an http:// server, and join only once ticked

An http:// address showed at most one line under the field, which said
the notes could not be read, and joined with no further step, though a
listener can take the key or the token and delete every note for good.
ADR-0044 asks for a warning that is always shown, a box that names the
loss, an (i) that explains it, and the core's own verdict.

Test connection now asks the core how it reads the address before it
asks the server. For http:// the join form starts with the warning, its
(i) and the box; the four controls that send a credential wait for the
tick, which crosses as plainHttpConfirmed. An edit unticks it. The Dart
verdict in server_address.dart is gone, and the hint is https://.

The operator docs say what the app accepts and how to get https:// at
home.

Closes B227
```

Steps the lead's brief took over: `roady task start` and
`roady task review` (the lead runs them), the commit (made here, with
the lead's permission), and the device checks (the lead's answer:
skipped here, run by the reviewer from a slot with a built library).

## Summary

Test connection asks `Command.addressVerdict` first, then
`ServerInfo`. For a verdict of `http` the join form starts with the
warning, an (i) and a box; the four controls that send a credential
are disabled until the box is ticked, and each passes the box's state
as `plainHttpConfirmed`. The tick lives in the screen's `State`; an
edit of the address unticks it. `Failure.plainHttpNotConfirmed` has a
sentence. `server_address.dart` and its test are gone; nothing in Dart
reads a scheme outside the test fake. Docs and operator docs follow.
Where to look first: `connect_screen.dart` (`_testConnection`,
`_mayCarryACredential`, `_PlainHttpWarning`, `_PlainHttpExplanation`),
then `connect_screen_test.dart`'s three new groups.

## Acceptance Criteria

```yaml
https:// joins with no warning and no checkbox:
  evidence: connect_screen_test "an https:// address joins with nothing
    in the way", 2 tests: no warning text, no CheckboxListTile, no (i);
    Connect and Create enabled; Enrol, RestoreKeysAndEnrol,
    CreateAccount and both joins of a new account carry false.
  can fail: with the confirmation fixed to true in _connect, the first
    fails (mutation run B).
http://, any host, shows the warning and the box once the server
  answered; every credential control disabled until ticked:
  evidence: "<address> warns, and Connect and Create wait for the box"
    for http://notes.example.com and http://192.168.1.10:8080 (no
    warning before Test connection, Connect and Create disabled, then
    enabled once ticked); "joining the account just created waits for
    the box"; "the keys-back repair waits for the box". Each ticked
    send carries true.
  can fail: _mayCarryACredential => true fails all four (mutation A).
the (i) opens the five points in plain words:
  evidence: "the (i) beside the warning explains, and closes with the
    keyboard shut": title and one phrase of each paragraph found, Close
    shuts it, API key field not refocused, keyboard not raised. "has a
    name a screen reader reads": find.bySemanticsLabel finds one node.
    Words: plan rows 3 to 5, verbatim. Frames below.
  can fail: without the unfocus it fails (mutation A).
the box unticks when the address changes:
  evidence: "an edit of the address unticks the box": after an edit and
    a second Test connection the box reads unticked, Connect is
    disabled, and Enter in the recovery field sends false to the new
    address.
  can fail: with the untick removed from _addressChanged and
    _testConnection it fails (mutation B).
the confirmation crosses with the command; Dart decides nothing:
  evidence: the tests above check plainHttpConfirmed on every command.
    "the warning follows the core, not the text": a fake answering http
    for https://notes.example.com shows the warning; one answering https
    for http://notes.example.com does not. grep: no 'http://' reading
    under lib/ (git grep -n "startsWith\|Uri.parse" -- mobile/lib/auth
    finds none); the only scheme reading is FakeCoreClient._verdictOn.
  can fail: mutation A fails the http-for-https test.
the core's refusal has its own sentence:
  evidence: "Enter in the recovery code, unticked, says to tick it":
    the fake refuses with plainHttpNotConfirmed and the screen shows
    "To connect over http://, tick the box above first."
  can fail: with the arm removed it fails (mutation B).
the hint is https://:
  evidence: connect_screen.dart hintText 'https://notes.example.com';
    at 52a4a96a it was 'http://192.168.1.10:8080' (git show, :329). No
    test pins the hint.
server_address.dart and its test deleted, verdict from the core, no
  doc under mobile/ names the file:
  evidence: git diff --stat 52a4a96a HEAD shows both deleted;
    git grep "server_address\.dart" finds nothing outside frontend/;
    core_client_test "the verdict on a typed address is the core's, as
    it answered": 4 verdicts come back as themselves, Reply.done throws
    CoreAnsweredOtherwise.
mobile auth.md and slices auth.md describe the warning, the box and
  the verdict's source:
  evidence: auth.md "An http:// address joins only once the person
    ticks the box" with "Where the verdict comes from, and when it is
    asked"; the SC drawing; the dialog trap names the (i). slices
    auth.md: the connect_screen row, the server_address row and the
    named exception gone.
ADR-0044 built: full; security.md "Still to build" has nothing of it;
  no doc names B227 as work to come:
  evidence: frontmatter built: full, built_note removed, prose
    untouched; README row "Accepted, built" (cairn adr list prints
    full); the bullet removed and the rule paragraph says the screen
    asks. git grep B227 over doc/ and mobile/doc: 5 hits at 52a4a96a,
    0 now. cairn adr check: no findings.
widget tests with FakeCoreClient: see the rows above.
golden_path_check.py ticks the box:
  evidence: _confirm_plain_http after Test connection: http:// URL ->
    box present, tapped until it reads checked; https:// URL -> fails
    if the box shows. Not run: see "Device check".
backend/README.md, docker-compose.yml, deployment.md say what the app
  accepts and the way to https:// at home:
  evidence: deployment.md "What the app accepts, and the way to
    https:// at home" (https silently, http after the box, no redirect,
    the stack is http on :8080, own CA installed on the phone once per
    ADR-0042, Let's Encrypt by DNS challenge); README one sentence and
    a link; compose three comment lines.
format, analyze, test clean: see Tests.
```

Mutation runs, each on top of the commit and reverted with
`git checkout`, whole suite:

```yaml
A: _mayCarryACredential => true; unfocus removed; _busy false at the
   start of _testConnection
   -> 8 failed: the 2 "warns, and Connect and Create wait", joining
      just created, keys-back, edit unticks, follows the core: http,
      the (i) explains, the address cannot be edited while asked
B: untick removed from both places; _connect sends true; refusal arm
   removed
   -> 3 failed: edit unticks, Enter says to tick it, https carries no
```

## Changes

```yaml
mobile/lib/core/core_account.dart:     addressVerdict(typed)
mobile/lib/auth/connect_screen.dart:   verdict asked first, field
  disabled from then on; _verdict and _plainHttpConfirmed; the warning,
  (i), dialog and box; four sends pass the box; hint; caution, import
  and B226's comment removed
mobile/lib/auth/widgets/busy_button.dart:   onPressed nullable
mobile/lib/auth/widgets/refusal_text.dart:  plainHttpNotConfirmed arm
mobile/lib/auth/server_address.dart, test/auth/server_address_test.dart:
  deleted
mobile/test/support/fake_core_client.dart:  one arm in plainly and a
  private scheme reading
mobile/test/auth/connect_screen_test.dart:  caution group replaced by
  three groups (16 tests); 2 more on empty text and the disabled field;
  command lists include the verdict
mobile/test/auth/largest_font_sideways_test.dart: the http form at 2.0
  upright and sideways (words whole, dialog to its last word); position
  tests over the http form too
mobile/test/auth/no_secret_is_rendered_test.dart: falls back to plainly
mobile/test/core/core_client_test.dart:     the wrapper, 5 tests
mobile/tool/measure/core_bridge_test.dart:  real core answers http and
  https (not run)
mobile/tool/golden_path_check.py:           ticks the box (not run)
docs: mobile auth.md, slices auth.md, doc/security.md, ADR-0044 and
  the README row, doc/toolbox.md (golden path row),
  doc/architecture/deployment.md, backend/README.md, docker-compose.yml
```

## Tests

```yaml
cd mobile && fvm dart format .:      0 changed (after the first pass
                                     formatted two test files)
cd mobile && fvm flutter analyze:    No issues found
cd mobile && fvm flutter test:       +2246, all passed at 33331a9c
                                     (+2239 before the rebase, on
                                     52a4a96a; B049 and B127 add tests)
cairn adr check / cairn arch check:  no findings
python3 tool/golden_path_check.py --help: parses
not run: fvm flutter test tool/measure, golden_path_check.py (below)
```

## Device check

Not run here: this worktree has no core library, and the lead said the
core is built only in the review slots. The reviewer runs both from a
slot whose library is built from this branch's core (unchanged from
`52a4a96a`), against a stack of its own started with the maintenance
override `core/doc/architecture/sync.md` names:

```sh
cd core && cargo build --release -p keepclone-flutter --lib --examples
cd mobile && KEEPCLONE_SERVER_URL=http://localhost:<port> \
  KEEPCLONE_CORE_LIB=../core/target/release/libkeepclone_flutter.so \
  fvm flutter test tool/measure
# the cargo ndk row of doc/toolbox.md, then, with adb reverse for <port>:
cd mobile && python3 tool/golden_path_check.py \
  --server-url http://10.0.2.2:<port>
```

Watch in the walk: the box is found and reads checked after one tap,
and a person looking at the screen sees the box above the key fields.

## Frames for the maintainer

Drawn at `f3a48276`, before the rebase; `git diff f3a48276 33331a9c --
mobile/lib/auth` is empty, so the screen is the same at `33331a9c`. A
throwaway widget test drew them over the real
`ConnectScreen` on the fake core, address `http://192.168.1.10:8080`,
`AppTheme` light and dark, Roboto and Material Icons from the pinned
SDK, 412 logical wide at 2x. The font-2x frames use a 1700-logical-tall
canvas so the whole form is in one frame. The test was deleted and never
committed; the folder is ignored by this directory's new `.gitignore`.

```yaml
unticked:     {keepclone}/roadmap/tasks/B227-warn-before-joining-an-http-server/artifacts-171052df/unticked-light.png
              {keepclone}/roadmap/tasks/B227-warn-before-joining-an-http-server/artifacts-171052df/unticked-dark.png
ticked:       {keepclone}/roadmap/tasks/B227-warn-before-joining-an-http-server/artifacts-171052df/ticked-light.png
              {keepclone}/roadmap/tasks/B227-warn-before-joining-an-http-server/artifacts-171052df/ticked-dark.png
the (i):      {keepclone}/roadmap/tasks/B227-warn-before-joining-an-http-server/artifacts-171052df/explanation-light.png
              {keepclone}/roadmap/tasks/B227-warn-before-joining-an-http-server/artifacts-171052df/explanation-dark.png
font scale 2: the same six names with -font-2x before .png
```

## Documentation

Updated as listed under Changes. Left alone on purpose: ADR-0044's
prose (its r5 still says the client follows redirects "today", noted
by B226's review for the maintainer), ADR-0042, `frontend/` (same old
hint), B046's description (cites lines this task deletes; re-read when
B046 is prepared).

## Follow-up

- Folded in: B226's review noted a 101-character line in `auth.md`;
  it was in the rewritten section and is gone.
- Noticed: the box's checkbox sits about 8 dp right of the padlock
  above it (the tile's own padding); visible in the frames.
- Noticed: a proxy that redirects `http://` to `https://` answers Test
  connection as "not a keepclone server" (B226's note); deployment.md
  now tells the operator to give the phone the `https://` address, but
  the screen still says the misleading sentence.

Accepted tip after the lead's rebase onto `2dbd33b5`: `171052df` (the reviewed change, unchanged in content). Frames: `{keepclone}/roadmap/tasks/B227-warn-before-joining-an-http-server/artifacts-171052df`.
