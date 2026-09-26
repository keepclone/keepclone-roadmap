# Put a Flutter shell over the core: Android

# Abstract

The umbrella of the phone shell's transition: a new Flutter tree in
`mobile/` over the core through `flutter_rust_bridge`, the core's
application API built once for both shells, the Dart underside left
behind in `frontend/`, which is frozen as a reference; this page is the
map the parts hang under.

# Context

ADR-0038 r7 puts this first of the two shells, ahead of the web client
(F099): the Dart client does not speak the core's wire, so the phone
shell is the shortest way back to an app that runs, and it exercises the
core through use rather than through tests. The core's document and
sync engine are proven without a shell — F101 and F098 ran live against
a backend, including every row of the convergence table — and what the
Dart client specified is written down in
`core/doc/architecture/document.md` and `sync.md` and in F097's and
F098's tests.

What an inventory on 2026-09-20 found is that the task held three jobs,
one of them unnamed. The bindings expose crypto and a storage handle
only; the facade's `Account` is native-only and hands out every note in
full; nothing in the core notifies a shell of a change; enrolment, the
keyring's creation, the passphrase, recovery, attachments, the sync
schedule and three of the five ports (`SecureStore`, `Lifecycle`,
`Image`) are absent. ADR-0038 r4's application API — projections in
windows, changed ranges, commands — is the largest part of the work and
is shared with F099 in full. The phone build chain has never run, and
iOS cannot be built on the machine there is.

## Settled with the maintainer, 2026-09-20

- **A new tree.** The shell is developed in `mobile/` with a clean
  analyzer, a clean slice registry and tests on fakes from its first
  day; `frontend/` stays a read-only reference — screens and their
  knowledge of Keep's phone UX are ported out of it — and the closing
  unit freezes it rather than deleting it (the maintainer, 2026-09-22).
  This settles F096's rename question.
- **Android closes this task.** There is no Mac yet. iOS is F037, last,
  and does not hold this task open.
- **Three kinds of state, not two.** P001's test (drawing or reading
  input?) is read with a middle: *rule state* is the core's — which
  notes a view holds and in what order, what a card shows, the editor's
  operations and undo, a remote edit merging in, sync status, when to
  sync; *view state* is the shell's, in the platform's own state library
  — selection, an open sheet, scroll, a drag in flight, the text
  controller, combining core streams into one screen; *platform glue* is
  the shell's and is not presentation — keychain, lifecycle, picker,
  theme, wiring, the hand-written interface in front of the bindings and
  its fakes. `flutter_bloc` and stream-driven widgets stay. A cubit may
  exist; it may not hold a rule. Models are Rust types generated into
  typed Dart, never reached by string key.
- **The API is message-shaped.** The browser reaches the core by
  `postMessage`, so everything crossing is plain data: ids and windows
  rather than a handle per object, one event enum. That rule is what
  keeps the core's API from being shaped twice. U010 ran the same slice
  through a Web Worker and confirmed it: twelve of the API's types
  crossed field for field, and every difference was the bridge's shape
  being dropped.

## What stays, what goes

Ported into `mobile/`: the screens' knowledge of Keep's phone UX, the
theme, the lifecycle observers, the keychain and the pickers, the last
three as ports the shell fills. Not ported, and left in `frontend/`:
`notes/domain`, `notes/data`, `sync/`, `auth/domain`,
`auth/data`, `core/crypto`, `core/network`, `database/`, drift, AppFlowy,
and the state logic that is rule state (`EditorSession`, `NoteService`,
the sync scheduler and status tracker). Presentation talks to a
hand-written Dart interface in front of the generated bindings, so
widget tests fake that interface and stay fakes. The editor becomes one
text field over the note's body while checkboxes are hidden, and one
field per line while they are shown, as Keep's is (ADR-0039 r7, r12) —
and U009 ran that on an Android keyboard and says it holds.

**`frontend/` is frozen, not deleted (the maintainer, 2026-09-22).**
"The frontend/ should not be deleted but remain as reference. I will
eventually remove it in the future, but will still need it for my
reference for the foreseeable future." This page said the closing unit
deletes it. It now stays as a read-only reference — not built, not
tested, bound by no record and read by nothing live — and is removed
when the maintainer chooses; F117 is what freezes it.

Flutter web and Flutter Linux are dropped as products (ADR-0038). U008
measured what a `linux/` development runner buys — two and a half
seconds a turn against a connected device, at the price of nineteen
generated CMake and C++ files that track the Flutter pin — so **no
`linux/` runner is kept**; a test root outside `test/` that opens the
host `.so` by path is what earns its keep instead. Dropping Flutter web
empties `:9090` in the compose stack until F099 fills it.

## The map

```text
SC  the units, and what runs beside what    (║ parallel, ◆ the gate)

 U007 build chain ║ U008 bridge proof ──▶ U010 worker twin (F099's)
        └────┬────┘
        U009 editor input ──◆ the gate, passed 2026-09-20
                            │  TLS is ADR-0042; freezed in the shell
                            │  only; no linux/ runner; the API is
                            │  message-shaped; ADR-0039 r12 is a go
   ┌────────────────────────┼─────────────────────────┐
 F106 build chain        F107 application API:      F103 account
   productised in          the vocabulary and         lifecycle ✓ done
   mobile/                 the list side
   (ADR-0042, ADR-0010)         │                   F104 pictures in
                        ┌───────┴───────┐             the core ✓ done
                     F108 editor     F109 sync
                       session         surface,
                       + the open      the schedule,
                       note defect     the Lifecycle port
                          │   (T024, T026 run beside these)
   └──────────────────────┼─────────────────────────┘
                     F110 the bridge, core_client, its fakes and the
                          widget-test harness   ── the serial point ──
                              │
 ┌───────────┬────────────────┼───────────────┬────────────────┐
F111 auth   F112 list,      F113 editor:    F115 sync        F116 pictures
  and         cards,          the text        surface and      in the
  account     labels,         body            the copy         shell
  screens     trash,            │             notice
              settings       F114 editor:
                               checklist mode
 └───────────┴────────────────┼───────────────┴────────────────┘
                     F117 close: frontend/ frozen, the docs, the
                          registry, the golden path on Android
                              │
                     F037 iOS, after this task (needs macOS)
```

| Unit | Task | Shared with F099 | Runs |
|---|---|---|---|
| spike: phone build chain and TLS | U007 | no | done |
| spike: one slice through the bridge | U008 | its findings | done |
| spike: editor input on Android | U009 | no | done |
| spike: the worker twin | U010 | it is F099's | done |
| 1 build chain productised in `mobile/` | F106 | no | done |
| 2a core: the vocabulary and the list side | F107 | in full | done |
| 2b core: the editor session, and the open-note defect | F108 | in full | done |
| 2c core: sync, status, settings, labels, devices | F109 | in full | done |
| — core: one write per keystroke | T024 | it is F099's blocker | done |
| 2d core: the account's lifecycle as commands — server info, enrol, unlock, passphrase, recovery, API keys, sign-out | T026 | in full | done |
| 3 core: account lifecycle | F103 | in full | done |
| 4 bridge, `core_client`, fakes, harness | F110 | the fixtures | done |
| 5 auth and account screens | F111 | no | done; a by-hand list on a phone is open, in its 50-result.md |
| 6a the notes list over a core view: cards, the masonry, sections, the drawer's shell | F112 | no | done |
| 6b acting on notes from the list: selection, batch bar, sort, the drawer's filters | F118 | no | done; landed in aee658b7 |
| 6c manual ordering by dragging a card | F119 | no | done; landed in fa289383 |
| 6d the trash screen and the labels screen | F120 | no | done; landed in d9e5509d |
| 6e the settings screen and the standing kit nudge | F121 | no | done; landed in 9890705f |
| 7 editor: the text body | F113 | no | done; six by-hand checks on a physical phone are open, in its 30-plan.md |
| 7b core: an edit lands where it was typed when the field is older than the core | B041 | in full | done |
| 8a core: the checklist's resolved view on the editor's `Note` | F122 | in full | done; text order differs from checklist order after a drag, and the shell may not derive it (found preparing F114, 2026-09-22) |
| 8 editor: checklist mode | F114 | no | done; landed in f91e5054, after F113, B041, F122 and B065; B065 is the core's split at an item's end, recorded one position off (found reviewing F114, 2026-09-22) |
| 9 sync surface and the copy notice, **and the timer that runs a pass** | F115 | no | done; before it the shell ran no pass after `Open`, so nothing synced while the app was open (found on a phone, 2026-09-22) |
| 9b the copy review's third outcome: keep the copy, trash the note | F127 | no | done; landed in d04fe2ba; the Dart client offered three outcomes and F115 shipped two (2026-09-22) |
| 10 pictures: the core half | F104 | in full | done |
| 10 pictures: the wire half — per-picture delivery state, and the event that says a picture arrived | F125 | in full | done; landed in e9f2ba17; absorbs T049 (2026-09-22) |
| 10 pictures: the shell's half | F116 | no | done; landed in 76ed6ddf |
| 10b core: park the transfer pass at the network, and serve commands meanwhile | F150 | in full | done; landed in b76b8adb; before F117 |
| 10c core: park the record pass at the network, and refresh an open note in its page's step | F151 | in full | at review; after F150, before F117 |
| — core: the browser check keeps its schema version in step with the migrations | T091 | its check | done; landed in 84607642; before F117 |
| — sync surface: the headline says changes are waiting while an edit is unsealed | U018 | no | done; landed in 08814195 |
| — core: keystrokes reaching the core after their note's purge are lost and said | U016 | in full | ready; after B119 and F151 |
| — the lane keeps moving while more pictures download than frb has workers | B169 | no | backlog; after F151, before F117 (found in F151's review, 2026-09-26) |
| 11 close | F117 | the golden-path scenario | last; needs 5-10, 6b-6e, 7b and B070 (the open editor redraws nothing while the keyboard composes - a remote edit, an indent - found on the phone 2026-09-23; it breaks the second-device criterion below); makes `mobile/` the client and freezes `frontend/` as a reference rather than deleting it (the maintainer, 2026-09-22) |
| 12 iOS | F037 | no | after this task |

**The account's lifecycle had no unit (found 2026-09-21, preparing
F109).** F103 built enrolment, unlock, the passphrase, recovery, the API
keys and sign-out on the facade; F110 bridges "every command F107, F108
and F109 built"; F111 draws the screens for exactly those things — and
nothing turned them into commands. They happen before an account is
open, so the vocabulary needs a state before `Application` exists.
`T026`, filed for the narrower gap that no binding can name an `Http`,
is widened into unit 2d and carries both.

**What T024 measured moves one number on this page (2026-09-21).** The
0.33 ms "native" keystroke U008 and U010 quote was taken against a
database in memory; on a real file one keystroke costs 11-17 ms, nearly
all of it one durable commit per character, and F110's release
measurement over the bridge agrees (the bridge itself is 0.13 ms of it).
The phone has the browser's problem, so T024 runs beside the screen
units rather than after them. T024 landed on 2026-09-21: a keystroke
over the bridge costs 1 ms, the log is checkpointed at every sync pass,
and **F113's field does not await the core between keystrokes** either
way.

F110 is serial on purpose: `api.rs` and the committed generated files
are one place where parallel branches conflict, so the bridge moves in
one task and the screens work against its fakes. **Every later unit that
needs a new message goes through a small change in F110's files** rather
than editing `api.rs` on its own branch.

Search is not on the map: the Dart search screen searches nothing, and
F021 is where it is built, in the core.

## The gate, and what it decided

The gate was taken on 2026-09-20, after U007, U008, U009 and U010. What
it settled:

```yaml
the phone's TLS:  ADR-0042 — rustls on ring with rustls-platform-
                  verifier. The core keeps its own TLS on phones; a
                  person reaches a private server by installing their
                  CA, and there is no in-app trust waiver
freezed:          taken, in the shell package only. The application API
                  is a command set and an event stream, which is what
                  sum types are for; the trap on bindings.md stands for
                  keepclone_core, whose surface is crypto primitives
the linux/ runner: not kept. It saves 2.5 s a turn and costs nineteen
                  generated files that track the Flutter pin
the API's shape:  message-shaped, confirmed by use rather than argued —
                  U010 crossed it through a Web Worker unchanged.
                  #[frb(sync)] refused; the asynchronous default taken
ADR-0039 r12:     a go, as written. U009 ran one text field over the
                  body and one field per line with checkboxes shown,
                  with one input layer under both, on a real Android
                  keyboard: the field and the core agreed after every
                  keystroke, an anchor carried the caret across a remote
                  edit without crossing the bridge, and a keystroke cost
                  2-8 ms warm. What the emulator never exercised — a
                  composing region above all, and with it autocorrect as
                  a replacement, emoji and ZWJ through the keyboard's
                  picker, a remote edit landing mid-composition, a
                  second keyboard and CJK — is carried by F113 as
                  acceptance criteria checked on a physical phone
```

## Taken after the gate, 2026-09-20

```yaml
ADR-0038 r4:      revised. The record now says which state stays in a
                  shell: rule state is the core's, view state is the
                  shell's in its platform's own state library, and
                  platform glue is the shell's and is not presentation
the fvm guard:    cairn guards several folders and reads which from
                  .cairn/cairn.yml; this repository pins mobile beside
                  frontend, so F106 is no longer blocked
an open note:     sealed and pushed by every sync pass — no second timer
                  and no idle flush. Sealing on close comes from
                  snapshots; a CRDT document can send a half-written
                  sentence harmlessly, and one mechanism is less
                  machinery during the migration. F108
the sync timer:   the core owns the rule of when a pass is due and
                  answers when to be asked again; the shell owns the
                  timer and feeds lifecycle through the Lifecycle port.
                  A worker and a phone have different facilities. F109
who measures a picture:
                  the shell, before it calls, with the platform's
                  decoder; the attach command carries the bytes with
                  width, height and mime as plain data and the core
                  keeps the caps and the sniffing. The Image port goes:
                  F108 changes the facade, F116 fills the numbers
```

The API sentence U008 drafted for r4 — that the core's surface is
commands and one event stream and hands out ids rather than handles — is
not in the record; r4's revision is about the cut.

## Open questions

Each now belongs to the unit that answers it; they are repeated in that
task's own page.

- How much of the notes list's masonry (ADR-0031, rewritten for the
  core on 2026-09-22) is kept:
  the packing over windows of a projection, fed in order, or a simpler
  grid. `note_card_metrics` measures a card from its preview runs and
  attachment plan, so the core's card has to carry both. **F107** shapes
  the card, **F112** decides the packing.
- What the sync indicator (ADR-0032) and the conflict review (ADR-0027
  as a fallback) look like once forks are rare. **F109** and **F115**.
- Whether per-device preferences (theme mode, columns, sort) live in
  the core's `meta` table or in the shell; sort order feeds a
  projection, theme does not. **F109**.

## Left by F101 and F098

- **The copy notice needs a screen.** A device back after the ninety-day
  horizon keeps its unsynced note edits as a copy and raises a notice;
  no shell renders it yet. **F115**.
- **`bootstrap` is the call a freshly enrolled device makes**: it finds
  the labels and devices records through the settings before it pulls.
  Built in F103; **F111** calls it.
- **The facade may be reshaped** for this shell; F101 and F098 built it
  for tests, not for a UI. **F107**, **F108** and **F109** shape it under
  the message-shaped rule, and U010 has already checked F099 can follow.
- **Android's TLS pulls in C.** Settled: ADR-0042 takes `ring`, which
  drops `aws-lc-sys` and `cmake` out of the graph entirely.

# Goal

An Android app built from `mobile/` runs over the core with no rule left
in Dart, passes the golden path against a stack of this branch, and
shows a second device's edits land live in an open editor; `frontend/`
is a frozen reference that nothing outside it builds, tests or reads
(the maintainer, 2026-09-22 — it was "gone" before).

# Acceptance Criteria

The umbrella is done when its units are and these hold:

- `mobile/pubspec.yaml` has no `drift`, `http`, `cryptography` or
  `appflowy_editor`; `fvm flutter analyze` is clean.
- **Exactly one Dart file names the generated output directory, and it
  exports the generated value classes**, enforced by the toolbox's grep
  row over `^import` lines (`doc/toolbox.md`, the core slice's page), not
  by `cairn arch check`, which does not open Dart files.
  This replaces the earlier "exactly one slice imports
  `package:keepclone_core`" on U008's amendment: the generated classes
  are the interface's vocabulary and are reached everywhere; what must be
  reached in one place is `RustLib`, `ExternalLibrary` and the generated
  free functions. A criterion forbidding generated types outside one
  slice would force a second set of models with a converter between them
  — the mapping layer the typed bridge exists to remove.
- No Dart file parses a record, holds a key, or decides which notes a
  view holds. Cubits may exist; none holds a rule (reviewed, not
  grepped).
- Widget tests fake the Dart interface in front of the bindings, and
  **the suite passes with no core library present**; no widget test
  reaches the core.
- `flutter_rust_bridge` is pinned without a caret on all three sides,
  and both generated halves are committed.
- The golden path passes on an Android device against a backend of this
  branch, checked twice over as today: what the screen publishes, and
  the on-device SQLite file, now the core's.
- A note edited on a second device appears in the phone's open editor
  without closing it — and the note this device has open reaches the
  other device too, which F108 is what makes true.
- `mobile/`'s architecture page, `CLAUDE.md` and slice registry describe
  a shell; `frontend/` is a frozen reference — not built, not tested,
  not in the compose stack or the slice registry — rather than deleted
  (the maintainer, 2026-09-22); ADR-0038's `built_note` names the DOM
  shell (F099) and iOS (F037) as what remains.

# Evidence

- `doc/design-notes/2026-09-20-shell-over-the-core-the-cut-and-the-order.md`
- `doc/design-notes/2026-09-20-working-over-the-bridge.md` (U008) and
  `doc/design-notes/2026-09-20-the-same-slice-through-a-worker.md` (U010)
- U007's, U008's, U009's and U010's `50-result.md`
- ADR-0038 r3, r4, r5, r7; ADR-0039 r7, r12; ADR-0042; P001 r3;
  ADR-0022 as superseded; ADR-0031 as rewritten on 2026-09-22
- `doc/design-notes/2026-09-16-one-core-thin-shells.md`, forks 1 and 2
- `frontend/doc/architecture.md` and `frontend/CLAUDE.md`, the tree this
  replaces

# Leading a set of these tasks

Everything needed is here and in the design notes under Evidence; no
session's memory is. Before preparing or creating a unit: read this
page, the notes, and P001 with ADR-0038, and run `cairn context` on the
paths the unit touches. A unit's task depends on the tasks named in its
row and on nothing that merely sounds earlier. A core unit is Rust only,
is reviewable through `cargo test` and the live tests, and is judged by
whether the web client could consume it unchanged. A shell unit works in
`mobile/` against F110's fakes and ports screens out of `frontend/`
without editing it. When a finding moves the map, change the map here
first and the tasks after. Committing and accepting are the
maintainer's.

**What belongs in v2 (the maintainer, 2026-09-22).** v2 is the milestone
that finishes the transition to the Rust core: the same feature set as
the old Dart client in `frontend/`, mostly the same UI/UX — minor
improvements allowed, no feature dropped — and the cleanup: ADRs
matching the code and the code the ADRs, docs true, tidy-ups.
Everything that was previously shipped in `frontend/`, including its
docs and its tidy-ups, belongs in v2. What was v4 or later before the
transition — search, link previews, drawing, audio, i18n, history,
onboarding, QR, biometrics, Wi-Fi-only, account deletion — stays where
it was. An agent on a transition task still does not fold adjacent
findings in; it records them as tasks. The goal is a usable dev build
soon, then v2 closes the transition before v3.

**What can run in parallel.** F106 beside F107; F108 beside F109 and
beside T024; then F110 alone; then F111, F112, F113, F115 and F116 all
beside each other, with F114 after F113. F117 is last and needs them
all.

**One branch at review at a time.** `roady task accept <ID>` amends the
status change onto the branch's tip commit and prints a merge that
fast-forwards `main` to that tip. A branch carrying two tasks therefore
lands both, whatever the review said about only one of them. So a
worktree takes one task to review, waits for it to be accepted and
merged, and starts the next from the new `main`.

**Disk, not CPU, is what limits the parallelism.** Each isolated
worktree builds its own `core/target`, which runs 10-25 GB, and this
machine is tight. Two or three concurrent shell units are realistic; a
worktree's build output is cleaned when its task is accepted, and a unit
that is only editing Dart does not need a Rust target directory at all.

**`roady` in a worktree that is not beside the store.** `.cairn/
roady.yml` says `store: ../roadmap`, which resolves from every checkout
that sits beside the store and from none that does not. The read
commands take an override — `roady roadmap status --roadmap <abs path>`,
`roady task path <ID> --roadmap <abs path>` — and the writing ones
(`task new`, `task place`, `task ready`, `task review`, `task accept`)
take none, by design: they write this repository's tree. From such a
worktree, make the status edits from a checkout that sits beside the
store.
