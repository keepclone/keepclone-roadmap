# Put a Flutter shell over the core: Android

# Abstract

The umbrella of the phone shell's transition: a new Flutter tree in
`mobile/` over the core through `flutter_rust_bridge`, the core's
application API built once for both shells, the Dart underside deleted
with `frontend/`; this page is the map the parts hang under.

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
  knowledge of Keep's phone UX are ported out of it — until the closing
  unit deletes it. This settles F096's rename question.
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
  keeps the core's API from being shaped twice.

## What stays, what goes

Ported into `mobile/`: the screens' knowledge of Keep's phone UX, the
theme, the lifecycle observers, the keychain and the pickers, the last
three as ports the shell fills. Not ported, and deleted with
`frontend/`: `notes/domain`, `notes/data`, `sync/`, `auth/domain`,
`auth/data`, `core/crypto`, `core/network`, `database/`, drift, AppFlowy,
and the state logic that is rule state (`EditorSession`, `NoteService`,
the sync scheduler and status tracker). Presentation talks to a
hand-written Dart interface in front of the generated bindings, so
widget tests fake that interface and stay fakes. The editor becomes one
text field over the note's body while checkboxes are hidden, and one
field per line while they are shown, as Keep's is (ADR-0039 r7, r12) —
if U009 says it can.

Flutter web and Flutter Linux are dropped as products (ADR-0038);
whether `linux/` survives as an unshipped development runner is U008's
to measure. Dropping Flutter web empties `:9090` in the compose stack
until F099 fills it.

## The map

```text
SC  order and parallelism            (║ = can run in parallel, ◆ = the gate)

 U007 build chain ║ U008 bridge proof ──▶ U010 worker twin (F099's)
        └────┬────┘
           U009 editor input ──◆ gate
                               │
   ┌───────────────────────────┼───────────────────────────┐
 1 build chain productised   2 core: application API     3 core: account
   (pins, gradle, .so/ABI,     events, windowed views,     lifecycle  F103
   mobile/ boots the core)     cards, note + trash cmds,   (needs no gate;
                               typed settings, status,     may start now)
                               sync schedule + Lifecycle
   └───────────────────────────┼───────────────────────────┘
                 4 bridge + core_client interface + fakes + test harness
                               │     (the contract; everything below fakes it)
   ┌────────────┬──────────────┼──────────────┬──────────────────┐
 5 auth &     6 list, cards,  7 editor: text  9 sync surface:   10 pictures:
   account      masonry,        body, marks,    indicator, held,   core half F104
   screens      labels, trash,  title, undo,    quarantine, the    (may start now),
                settings        live remote     copy notice        then the shell's
                                │
                              8 editor: checklist mode
   └────────────┴──────────────┼──────────────┴──────────────────┘
                 11 close: frontend/ deleted, docs, CLAUDE.md and slices
                    describe a shell, golden path on Android, ADR-0038 built_note
                               │
                 12 iOS  F037 (after this task; needs macOS)
```

| Unit | Task | Shared with F099 | Runs |
|---|---|---|---|
| spike: phone build chain and TLS | U007 | no | now, beside U008 |
| spike: one slice through the bridge | U008 | its findings | now, beside U007 |
| spike: editor input on Android | U009 | no | after U007, U008 |
| spike: the worker twin | U010 | it is F099's | after U008 |
| 1 build chain productised | after the gate | no | beside 2, 3 |
| 2 core: application API | after the gate | in full | beside 1, 3 |
| 3 core: account lifecycle | F103 | in full | now |
| 4 bridge, `core_client`, fakes, harness | after the gate | the fixtures | after 1, 2, 3; serial |
| 5 auth and account screens | after the gate | no | after 4, beside 6–10 |
| 6 list, cards, labels, trash, settings | after the gate | no | after 4 |
| 7 editor: text body | after the gate | no | after 4 |
| 8 editor: checklist mode | after the gate | no | after 7 |
| 9 sync surface and the copy notice | after the gate | no | after 4 |
| 10 pictures | F104, then a shell task after the gate | core half in full | F104 now; shell after 4 |
| 11 close | after the gate | the golden-path scenario | last |
| 12 iOS | F037 | no | after this task |

Unit 4 is serial on purpose: `api.rs` and the five committed generated
files are one place where parallel branches conflict, so the bridge moves
in one task and the screens work against its fakes.

Search is not on the map: the Dart search screen searches nothing, and
F021 is where it is built, in the core.

## The gate

After U007, U008 and U009 the maintainer decides, and units 1, 2, 4–9
and 11 are written as tasks only then, because their shape depends on
it:

- the wording of the acceptance criteria below, confirmed or amended
  from U008's write-up
- the phone's TLS route, as a decision record from U007's proposal
- ADR-0039 r12: go, or revised from U009
- whether ADR-0038 r4 gets a clarifying revision that names view state
  as the shell's

## Leading a set of these tasks

Everything needed is here and in the design note under Evidence; no
session's memory is. Before preparing or creating a unit: read this
page, the note, and P001 with ADR-0038, and run `cairn context` on the
paths the unit touches. A unit's task depends on the tasks named in its
row and on nothing that merely sounds earlier. A core unit is Rust only,
is reviewable through `cargo test` and the live tests, and is judged by
whether the web client could consume it unchanged. A shell unit works in
`mobile/` against unit 4's fakes and ports screens out of `frontend/`
without editing it. When a unit gets a task, put its id in the table in
the same edit; when a finding moves the map, change the map here first
and the tasks after. Committing and accepting are the maintainer's.

## Open questions

- How much of the notes list's masonry (ADR-0031, superseded) is kept:
  the packing over windows of a projection, fed in order, or a simpler
  grid. `note_card_metrics` measures a card from its preview runs and
  attachment plan, so the core's card has to carry both.
- What the sync indicator (ADR-0032) and the conflict review (ADR-0027
  as a fallback) look like once forks are rare.
- Whether per-device preferences (theme mode, columns, sort) live in
  the core's `meta` table or in the shell; sort order feeds a
  projection, theme does not.
- Whether the core owns the sync schedule and the shell only feeds it
  lifecycle and connectivity, which the three-kinds cut implies and unit
  2 has to confirm.

## Left by F101 and F098

- **The copy notice needs a screen.** A device back after the ninety-day
  horizon keeps its unsynced note edits as a copy and raises a notice;
  no shell renders it yet. Unit 9.
- **`bootstrap` is the call a freshly enrolled device makes**: it finds
  the labels and devices records through the settings before it pulls.
  F103.
- **The facade may be reshaped** for this shell; F101 and F098 built it
  for tests, not for a UI. This shell shapes it first, under the
  message-shaped rule, and U010 checks F099 can follow.
- **Android's TLS pulls in C.** `reqwest` brings `aws-lc-rs` into the
  native builds. U007.

# Goal

An Android app built from `mobile/` runs over the core with no rule left
in Dart, passes the golden path against a stack of this branch, and
shows a second device's edits land live in an open editor; `frontend/`
is gone.

# Acceptance Criteria

The umbrella is done when its units are and these hold:

- `mobile/pubspec.yaml` has no `drift`, `http`, `cryptography` or
  `appflowy_editor`; `fvm flutter analyze` is clean.
- Exactly one slice imports `package:keepclone_core`, and
  `cairn arch check` enforces it.
- No Dart file parses a record, holds a key, or decides which notes a
  view holds. Cubits may exist; none holds a rule.
- Widget tests fake the Dart interface in front of the bindings; no
  widget test reaches the core.
- The golden path passes on an Android device against a backend of this
  branch, checked twice over as today: what the screen publishes, and
  the on-device SQLite file, now the core's.
- A note edited on a second device appears in the phone's open editor
  without closing it.
- `mobile/`'s architecture page, `CLAUDE.md` and slice registry describe
  a shell; `frontend/` is deleted; ADR-0038's `built_note` names the DOM
  shell (F099) and iOS (F037) as what remains.

# Evidence

- `doc/design-notes/2026-09-20-shell-over-the-core-the-cut-and-the-order.md`
- ADR-0038 r3, r4, r7; ADR-0039 r7, r12; P001 r3; ADR-0022 and ADR-0031
  as superseded
- `doc/design-notes/2026-09-16-one-core-thin-shells.md`, forks 1 and 2
- `frontend/doc/architecture.md` and `frontend/CLAUDE.md`, the tree this
  replaces
