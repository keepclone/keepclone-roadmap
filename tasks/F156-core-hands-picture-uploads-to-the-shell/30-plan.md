# F156 plan: the core hands a picture upload to the shell and reads its answer

Prepared 2026-10-18 under the v2.1 lead, from main `89a03e26`, on
F155's prepared plan (part A of its Split), RFC011 d, RFC028 h1 with
its two corrections and RFC029 c. No question with a signal is left
open. Every other open point is closed by a default in "Open to veto".
"Changed from F155's design" says what moved and why.

Words used below:

```yaml
order:        one picture upload the core hands to the shell: the PUT
              as the core builds it, minus the body, plus the path of a
              file holding the body
file copy:    that file: the picture's sealed bytes, written by the core
mover:        who sends the bytes. "The core's own": the core sends the
              PUT through its Http port, as today. "The shell's": the
              core hands out orders and the shell sends them
out set:      the addresses whose orders are out, in memory on the engine
start report: the shell's list of the orders it still holds, sent once
              per Start (Command::UploadsHeld)
```

## Open to veto

| # | Default | Why | The other choice |
|---|---|---|---|
| V1 | The mover is chosen when the core is started, not per `Command::Start`. The binding's `start()` takes it beside `database_path` (the core's own, or the shell's with the file-copy directory); `Session` takes it through a builder method that defaults to the core's own. `Command::Start` stays a unit variant. Every shell keeps the core's own mover in F156 | One process has one session (`actor.rs:216-251`), like its database path. `Command::Start` is matched bare at 66 Rust sites in 19 files and about 27 Dart sites; a field there churns all of them for no gain. The host, the playground and the browser keep the core's own | F155's V1 as written: `Command::Start` gains the mover |
| V2 | The port is messages, not a trait (F155 V2): `CoreEvent::UploadsOrdered`, `CoreEvent::UploadsCancelled`, `Command::UploadsHeld`, `Command::UploadAnswered`. ADR-0038 keeps three ports; the order pair joins `Lifecycle` as plain-data messages | ADR-0038's 2026-09-21 revisions: a port is a trait the core calls out through; what a shell tells the core is a command. No Dart callback that can turn a throw into a panic | A `Mover` trait filled by Dart closures, as `SecureStore` is |
| V3 | Under the shell's mover, orders go out at three points, none of them before the report and none while the account is full or stopped: a transfer pass hands out every owed picture not out; an attach hands its picture out in the same command; the start report hands out every owed picture the shell does not hold. Leaving the app hands nothing out and cancels nothing. Under the core's own mover, an attach makes a transfer due now (F155 V5) | A pass can be out for its 30 s budget on downloads; an attach that waited for the next pass would often reach the shell after the person left the editor, when Android no longer lets the job start (F155 V4). The report hand-out is what RFC029 c needs: a start with no screen orders the owed pictures | F155 V5 alone: the attach makes a transfer due now under both movers, and the next pass hands out |
| V4 | The start report hands out whatever the lifecycle says (Foreground or Background) | RFC029 c: after a kill the job starts the core with no screen, and the core orders every owed picture. The report comes only after a shell restart, so it is not a departure starting a transfer | Hand out at the report only in the foreground; F158 adds the screenless case |
| V5 | `Command::UploadsHeld` is accepted only while an account is open (the phase rules refuse it before, as every account command). After a `Start`, and on a fresh open, no order goes out until the report. A `Start` that finds no open account, under the shell's mover, raises `UploadsCancelled` for every order and empties the file-copy directory | Orders exist only from an open account in this process; `let_go` cancels them all. A cancel event can still be lost: the sink drops pushes while no isolate listens (`actor.rs:62-70`), which is what a hot restart looks like. A `Start` in a closed phase is the shell restarting, so it is where the shell learns to drop what it holds | Accept the report in every phase and keep it in the session until an open |
| V6 | The engine keeps the out set and reads every answer through today's `blob_answer` and `record_upload`, outside a pass. The facade (`keepclone-core`, native only) writes and removes the file copies with `std::fs`, raises the events and wires the session | `record_upload` is the one meaning of an upload's answer and is private to the engine. The engine stays storage and ports, with no file I/O (F155's boundary) | A `FileCopies` port filled by the binding; or the binding writes the files from the events |
| V7 | A file copy is written to a temporary name in the directory and renamed to its address. A file copy is removed when its answer is taken, when its order is cancelled, at a report for every file no order out names, and the whole directory at a sign-out, at the server's drop and at a `Start` with no open account | A cancel followed by a new hand-out of the same address (a picture removed and attached again) must not truncate a file the shell's sender is still reading: a rename leaves the open file whole | Write in place |
| V8 | The device token rides in the order as a `SecretString` holding the whole `Authorization` value ("Bearer ..."); the other headers ride as plain name/value pairs. `application-api.md`'s "The device token never enters it at all" is revised to say where it does and why | F155 V6 and RFC029 c put the token in the order, in memory. `application-api.md` ("Why a secret is a type here too"): every secret-bearing field in `messages.rs` is a `SecretString`, so `Debug` redacts it wherever an event is printed. `tests/session.rs:2006` pins that no secret reaches a string the API produces | Plain headers with the token in clear |
| V9 | An order's bounds are the native adapter's: `RequestBounds::default()`'s connect bound, `headers_for(Carries::Upload, length)` and its body bound, as milliseconds in `u32` | The engine holds no bounds; every shell's adapter uses `RequestBounds::default()` (`http/native.rs:22-27`). `u32` is the vocabulary's rule for numbers (`messages.rs:9`) | Bounds held on the engine or passed in at start |
| V10 | An answer is taken only for an address in the out set. `UploadAnswered` is replied `Done` once its meaning is written, or when it writes nothing (an address not out, an answer before the report); the shell forgets it on `Done`. It is refused only for a fault in this device's storage, and the shell then keeps it for the next report | One rule the shell needs no reading for: `Done` means forget. An answer the core did not take leaves its picture owed, and it goes again; a PUT of stored bytes answers 200 and writes nothing (`doc/architecture/wire-contract.md`) | A refusal for an answer the core did not take, so the shell keeps it |
| V11 | A 507 answer marks the account full (as `mark_account_full`), cancels every other order, and makes the storage read due on the next record pass (`read_storage_on_next_push`, `push.rs:386`). Nothing is handed out while the account reads full | A full account's push reads the storage whenever the read is due (`push.rs:60-72`), with or without rows to send. An answer outside a pass has no pass to park a storage read in | Park a storage call outside a pass, as today's pass does after its 507 |
| V12 | The transfer slot (how the last transfer ended, `SyncState::last_transfer_ending`) under the shell's mover: an order's answer writes it as a one-upload pass would end; a pass that ends `Completed` while any order is out leaves it as it stood; any other pass ending writes it as today | Today the slot is written after the upload's answer is known. Writing `Completed` at a hand-out would clear a failure before the order that may fail again is answered, which the parity criterion forbids | A pass's ending always writes the slot |
| V13 | A file copy that cannot be written leaves its picture owed and not out, and is recorded in the transfer slot as a transfer that failed on this device (`record_transfer_refusal`) | The status then says what is wrong (a full disk is its own cause, `sync.rs:176`), as a transfer that failed on this device does today | Skip it silently and try at the next pass |
| V14 | An answer's body is read up to 64 KiB; the port contract asks the shell to send no more | The core reads only an `{"error": ...}` body from an upload's answer (`http.rs:57-75`); a proxy's page can be large | No cap |
| V15 | ADR-0014 stays `built: full`. Its revision describes the two movers and what the core does under each; which shell takes the shell's mover is the shell's page (F157) | No sentence in ADR-0014 says a shell uses it; ADRs record the target, not the transition | `built: partial` until F157 |

## Changed from F155's design

On RFC028 (h1, plain http app-wide, the job refuses every redirect):

- The port contract says a mover sends the order as given: no
  redirect followed, no retry, the status and body passed back unread.
  A redirect's status is answered as the response it is. The core
  reads a 3xx as `blob_answer` already does (`http.rs:283`, `_ =>
  Refused`): the picture stays owed and is named `rejected`. The parity
  table gains a redirect row. Trust (user CAs, cleartext) is the
  shell's config and changes nothing in the core.
- `doc/security.md`'s new section "A CA installed on the phone" is
  about the core's own TLS, which F156 does not touch. Nothing in part
  A changes for it.

On RFC029 (c, a restart that starts the core with no screen):

- The start report hands out every owed picture the shell does not
  hold, whatever the lifecycle (V4). F155 had hand-outs inside passes,
  which run only in the foreground (`sync.rs:417`).
- The orders a command hands out are among its events, so they reach
  the shell before its reply (the binding posts events before the
  answer). After the report's reply the shell knows whether anything is
  owed; a job started with nothing owed can end at once.
- One core per process outlives a Dart engine (`actor.rs:216-251`). A
  `Start` therefore clears the out set and waits for a new report; the
  report rebuilds the out set from what the shell holds.
- The token rides in the order in memory (F155 V6), typed as a secret
  (V8). Nothing is written by the core to hold it.

From this preparation, not from an RFC: V1 (the mover at start-up, not
on `Command::Start`), V3 (an attach hands out at once), V5 (the report
only while open; a closed-phase `Start` cancels all), V7 (rename), V10
to V14.

## Analysis

What the code does today (main `89a03e26`; no file below changed since
F155's `23fdf916`, only `keepclone-document` did):

```yaml
core/crates/keepclone-sync/src/transfer.rs:
  transfer_start_beside (367): clears the pass, stops on a stopped
    account, runs the free's walk, plans owed uploads, reads the cap
    first if owed
  owed_uploads (505): pending rows a note names, oldest first; none
    while Full
  next_call (525): an upload's turn, then a download's; the PUT is
    blob_request(Method::Put, ..., bytes)
  next_upload (572): skips an address that owes a delete
  upload_step (835), after_upload (866), record_upload (882-946): what
    each answer does to the row; Failed stops the pass's uploads;
    ReadStorage parks the storage read
  uploading_a_removed_blob (473): the removal check while an upload is
    out
  mark_account_full (1185)
core/crates/keepclone-sync/src/http.rs:
  blob_request (237), blob_answer (254-285), stop_or_response (294:
    401 and 426 recorded here), request (321: Authorization, API
    version, Content-Type when there is a body)
core/crates/keepclone-sync/src/ports.rs: Request, Response,
  Unreachable (NotConnected, BeforeHeaders, AfterHeaders),
  RequestBounds and headers_for
core/crates/keepclone-sync/src/http/native.rs: the adapter holds
  RequestBounds::default(); it follows no redirect
core/crates/keepclone-sync/src/push.rs: a full account's push reads
  storage when due (60-72); read_storage_on_next_push (386)
core/crates/keepclone-sync/src/engine.rs: with_policy (585) moves
  every engine field by name
core/crates/keepclone-core/src/application/transfer.rs:
  InFlight (41), transfer (69), leave_transfer (124, B167's kept call),
  cancel_transfer (153), stop_upload_of_removed_picture (193),
  after_step and its events
core/crates/keepclone-core/src/application.rs: a writing command runs
  stop_upload_of_removed_picture, reprojects, restates (285-311)
core/crates/keepclone-core/src/application/session.rs:
  new / new_with (84, 96), start (264), open (422: Application::new),
  sign_out (496: closing, then the tables), delegate (514: the
  signed-out watch), dropped (640), closing (679), let_go (705: cancels
  the passes before the account closes)
core/crates/keepclone-core/src/application/sync.rs: activity (234:
  Uploading while an upload or a push is out), schedule_over (379),
  passes_run (417: foreground only), shell_lifecycle (435)
core/crates/keepclone-core/src/application/messages.rs: Command::Start
  (30) is a unit variant; the vocabulary is plain serde data compiled
  for wasm too
core/bindings/flutter/src/api.rs: start (104) takes the sink, the
  database path and three store callbacks
core/bindings/flutter/src/actor.rs: start (216), start_in (234: a live
  thread re-subscribes and reads no argument), open (373:
  Session::new)
mobile/lib/core/core_bindings.dart: GeneratedCoreBindings.start (88-98)
  is the one Dart caller of the binding's start
core/doc/architecture/application-api.md (3634-3645): "The device
  token never enters it at all"
```

## Implementation Strategy

The core keeps every rule; the shell carries bytes and brings back
what came, unread.

```text
SD  a picture attached under the shell's mover (fake mover in a test)

 shell / test        core (facade)                engine
   | Start ----------> out set cleared; report pending
   | UploadsHeld [] -> reconcile ---------------> owed, not held: A0
   |   <- UploadsOrdered [A0] (file written, renamed)
   |   <- Done
   | Edit AttachPicture(A1)
   |                   seal, row pending -------> hand out A1
   |   <- UploadsOrdered [A1], StatusChanged (Uploading)
   |   <- Edited
   | TransferPass ---> free, cap, downloads; no PUT on Http
   | UploadAnswered A1 (201, body)
   |                   ------------------------> blob_answer,
   |                                              record_upload: confirm
   |                   file A1 removed; cards, notes, status
   |   <- Done
```

**The port.**

```yaml
binding start(..., mover): the core's own, or the shell's with the
                     directory for file copies. Read when the thread
                     starts; a re-subscribe reads it no more than it
                     reads the database path
CoreEvent::UploadsOrdered: orders, oldest first. Each: the address
                     (its key), the URL, the headers as request()
                     builds them minus Authorization, the Authorization
                     value as a SecretString, the file copy's path, its
                     length, and its bounds (connect, headers grown for
                     the length, body), in milliseconds
CoreEvent::UploadsCancelled: some addresses, or every order
Command::UploadsHeld: the start report: each order the shell holds,
                     with its answer if one came. Open phase only
Command::UploadAnswered: one order's answer: a status and up to 64 KiB
                     of body, or which kind of no answer (the three
                     Unreachable kinds). Replied Done once written or
                     when nothing is written; the shell then forgets it
contract for a mover: send the request as given, from the file, with
                     the order's bounds; follow no redirect; retry
                     nothing; write neither the headers nor the token
                     anywhere; answer every order once
```

**The engine, under the shell's mover.** It knows the mover (in
memory, set by the facade). A pass plans no uploads and sends no PUT;
the free, the cap read and the downloads run as today, without turns.
New engine calls, in a file of their own beside `transfer.rs`: hand
out the owed pictures not out (the same filter as `owed_uploads` and
`next_upload`: a note names it, no delete owed, not marked, nothing
while full or stopped), each with its request and bytes; take a start
report; read an answer for an address out through `blob_answer` and
`record_upload` (its 410 remembered at the hand-out instant); cancel;
name the orders whose pictures now owe a delete. The out set maps an
address to its hand-out instant and lives only in memory.

**The facade, under the shell's mover.**

- Hand-out points are V3's. Each writes the file copies (V7), adds the
  addresses to the out set, and raises one `UploadsOrdered` among the
  command's events, before the status.
- An answer runs outside a pass, in its own transactions, and raises
  what a transfer step raises today: views whose cards moved, open
  notes, the status last, and a log line where a transfer ending would
  say one. It writes the transfer slot by V12.
- 401 or 426: the account's state is recorded as for any call; every
  order is cancelled. A 401 runs the server's drop through the
  session's signed-out watch, as a pass that ended signed out does.
- 507: V11. Unreachable, 5xx, 429, a lost body and a refusal leave the
  picture owed; the next hand-out point sends it again.
- A writing command or a record step that leaves an address out owing
  a delete cancels that order and removes its file, at the point where
  `stop_upload_of_removed_picture` runs today (`application.rs:292`
  and after every record step).
- `let_go` cancels every order and empties the directory before the
  account closes; a sign-out from a closed phase empties it too.
- `Start` (open phase) clears the out set and sets the report pending;
  in a closed phase it does V5's cancel.
- The status reads `Uploading` while any order is out. A handed-out
  picture is still pending, so it still counts wherever an owed
  picture counts.
- The schedule does not wait for orders: a pass is due on its interval
  whatever is out.

**The core, under its own mover:** unchanged. B167's kept call, the
turns, the budget and every existing transfer test stay as they are.
The one change both movers see is V3's second half: an attach makes a
transfer due now.

**Shapes rejected on the way.** A handed-out flag stored in the blob
table: what is out is a fact about this process and its shell, which
the report re-establishes, so no migration is needed. Orders carrying
the bytes over the bridge: megabytes through an event; a path is enough
on Android and iOS. A storage call parked outside a pass after a 507:
a second park site for a read the next record pass already makes. The
mover as a field on `Command::Start` (V1).

## What F157 and F158 need from this port

```yaml
F157 (Android job):
  - pass the shell's mover and its directory to the binding's start()
    (core_bindings.dart and its CoreBindings interface)
  - send UploadsHeld once per Start, once the phase is Open (after
    Start finds it open, and after an Open that opens), before any
    answer
  - reveal the order's Authorization SecretString only at the method
    channel; log no order field but the address
  - on UploadAnswered Done, forget the answer; on a refusal, keep it
    for the next report
  - the failure words (V9 there) read from Command::Status as today
  - keep the core's contract: no redirect, no retry, at most 64 KiB of
    body, each order answered once; a job Android refuses or stops
    answers NotConnected or BeforeHeaders
  - ADR-0021's revision is F157's; ADR-0014 and ADR-0038 already
    leave the background question to it
F158 (restart with no screen):
  - a fresh process: start(), Start, Open, then UploadsHeld with
    nothing held hands out every owed picture whatever the lifecycle;
    the orders arrive before the report's reply, so none means nothing
    is owed
  - a second engine in the same process: Start clears the out set and
    the next report rebuilds it from what Kotlin holds
```

## Files to Modify

```yaml
core/crates/keepclone-sync/src/transfer.rs: no uploads planned under
  the shell's mover; record_upload callable for an order's answer
core/crates/keepclone-sync/src/<new>.rs: the out set, hand-out, the
  report, an order's answer, cancels (name is the executor's)
core/crates/keepclone-sync/src/engine.rs: the out set and the mover
  as engine fields (and with_policy)
core/crates/keepclone-sync/src/http.rs: the order's headers from
  request(); no new classifier
core/crates/keepclone-sync/src/lib.rs: exports
core/crates/keepclone-core/src/application/messages.rs: the mover
  type, the order, the held entry, the answer, two events, two
  commands (doc comments are copied into Dart)
core/crates/keepclone-core/src/application/<new>.rs: file copies,
  hand-out events, answers, cancels (name is the executor's)
core/crates/keepclone-core/src/application.rs: dispatch of the two
  commands; the removal cancel beside stop_upload_of_removed_picture
core/crates/keepclone-core/src/application/transfer.rs: the pass's
  ending against V12; nothing else under the core's own mover
core/crates/keepclone-core/src/application/session.rs: the mover
  builder, Start's report flag and closed-phase cancel, open hands the
  mover over, let_go and sign_out empty the directory, the 401 watch
core/crates/keepclone-core/src/application/sync.rs: Uploading while
  an order is out; the attach's due-now; the transfer slot (V12)
core/crates/keepclone-core/src/application/editor.rs: the attach's
  hand-out (V3)
core/crates/keepclone-core/src/account/attachments.rs: forwarding to
  the engine
core/crates/keepclone-core/tests/<new>.rs: the shell's mover, with a
  hand-written fake mover beside it in tests/support/
core/bindings/flutter/src/api.rs, actor.rs: start's mover parameter,
  passed to the session at spawn
core/bindings/flutter/src/frb_generated.rs: regenerated
mobile/packages/keepclone_core/lib/src/rust/: regenerated
mobile/lib/core/core_bindings.dart: GeneratedCoreBindings.start passes
  the core's own mover; the CoreBindings interface does not change
core/doc/architecture/attachments.md: the two movers, orders, the
  report, cancels, file copies; traps for what surprised
core/doc/architecture/sync.md: an order's bounds mirror the adapter's
core/doc/architecture/application-api.md: the four messages, the
  report rule, the token line (V8)
core/doc/architecture/bindings.md: start's mover
core/doc/slices/application/application.md, core/doc/slices/sync/sync.md:
  the new files and tests
doc/adr/0014-attachments-as-content-addressed-blobs.md: §7 and §8
  revised, a dated revision entry, ADR-0021 named as where the
  background question sits
doc/adr/0038-one-rust-core-and-a-shell-per-platform.md: the diagram
  and the ports text name the order pair as messages; the alternative
  "Handing sync to the operating system's background scheduler"
  narrowed; a dated revision entry
```

## Task Checklist

1. Check the assumptions under "Definition of done" against the tree.
2. Add the messages and the mover type; the binding's `start` takes
   the mover; regenerate the bindings; `core_bindings.dart` passes the
   core's own mover. The mobile gate is clean.
3. The engine under the shell's mover: no uploads in a pass; the out
   set; hand-out; an answer read by `record_upload`; cancels.
4. The facade: the hand-out points (V3), file copies (V7), events,
   the transfer slot (V12), the status's `Uploading`.
5. The report and `Start` (V4, V5), in the session and the facade.
6. Cancels: a removal, a 507, a 401 or 426, `let_go`, a closed-phase
   sign-out and `Start`.
7. The attach: hand-out under the shell's mover, due-now under the
   core's own.
8. Tests for the claims below, each red against a build that breaks
   it; every existing test stays green under the core's own mover.
9. Docs, traps, the ADR-0014 and ADR-0038 revisions.

Claims the tests must prove (the executor picks how):

```yaml
the shell's mover (cargo test, a hand-written fake mover):
  - every answer leaves row, mark, account state and status as the
    same answer does under the core's own mover: 201, 200, 410, the
    server's 413, a proxy's 413, 400, a redirect (3xx), 507, a 5xx,
    429, 401, 426, NotConnected, BeforeHeaders, AfterHeaders (one table
    run under both movers)
  - an owed picture is handed out once, its file copy holds its sealed
    bytes, and no hand-out point hands it out again while it is out
  - a picture handed out again after a cancel leaves a reader of the
    earlier file copy with whole bytes
  - no order goes out after a Start, or after an open, before the
    report; a held order is not handed out again; an owed picture not
    held is; a kept answer is taken; a held order not owed is
    cancelled; every file no order out names is gone after the report
  - the report hands out in the background too
  - the orders a command hands out come before its reply
  - an answer for an address not out, or before the report, writes
    nothing and raises nothing, and is replied Done
  - a picture taken off its note, or its note deleted, cancels its
    order and removes its file; its late answer changes nothing
  - a sign-out and the server's drop cancel every order and empty the
    directory before the tables are emptied; so does a sign-out with
    no open account, and a Start with no open account
  - a 507 cancels the other orders, hands nothing out while full, and
    the next record pass reads the storage; a 401 runs the server's
    drop; a 426 cancels every order
  - an attach hands its picture out in the same command
  - a pass downloads while orders are out and sends no PUT through Http
  - leaving the app cancels no order
  - Uploading while an order is out; a handed-out picture still counts
    as owed in the status; the transfer slot follows V12
  - a file copy that cannot be written leaves the picture owed, not
    out, and reads as a failure on this device
  - no string the API produces carries the token of an order
    (the claim tests/session.rs:2006 already holds for other secrets)
the core's own mover:
  - an attach makes a transfer due now
  - every existing transfer test, B167's kept call among them, passes
    unchanged
```

## Boundaries

- **The core's own mover does not change.** `transfer_start`'s turns,
  the budget, `leave_transfer`, B167's `away` and every existing
  transfer test stay as they are under it. The only change it sees is
  that an attach makes a transfer due now.
- **`record_upload` and `blob_answer` stay the one meaning.** They may
  be made callable outside a pass; no outcome of either changes. No
  second classifier of a blob status.
- **No file I/O in `keepclone-sync`.** The engine reads the bytes; the
  facade writes the file.
- **No stored handed-out state**: no migration, no new table or column.
- **Downloads stay on the core's `Http` port**, under both movers. The
  port carries uploads only (B213 is separate).
- **No wire or server change.** The PUT, its headers and its body stay
  byte for byte what the core sends today. `backend/` is not touched.
- **No new dependency.** Tests make their directories under
  `std::env::temp_dir()`; no `tempfile`.
- **`Command::Start` stays a unit variant** (V1).
- **The app stays on the core's own mover.** In `mobile/`, only
  `core_bindings.dart`'s start call and the regenerated package change:
  no relay, no Kotlin, no manifest, no network security config (F157).
- **No restart, no screenless engine** (F158). `actor.rs` keeps one
  session per process and its re-subscribe as they are.
- **Records outside this part are not edited**: ADR-0021, ADR-0042,
  ADR-0044 (F157), ADR-0008 (unchanged), `doc/security.md` (F157).
- **Not touched**: the sign-out dialog's words (B204), the Offline
  headline on a slow upload (B211), the push's 413 (B236), and
  `frontend/`.

## Definition of done

Product checks the paths imply (`doc/toolbox.md`, `core/CLAUDE.md`,
`mobile/CLAUDE.md`):

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate   # then the toolbox's hash check over a second run
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate 2>&1 | grep 'randomly pick one'   # the toolbox's row
cd core && cargo build -p keepclone-flutter
cd mobile/packages/keepclone_core && fvm flutter test
cd mobile/packages/keepclone_core && fvm flutter analyze
cd mobile/packages/keepclone_core && fvm dart format .
cd core && cargo ndk -t x86_64 clippy -p keepclone-flutter -- -D warnings
cd core && cargo build --target wasm32-unknown-unknown -p keepclone-wasm
cd core && cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm -- -D warnings
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cd mobile && fvm flutter test tool/measure
grep -rn "^import 'package:keepclone_core" mobile/lib | wc -l
cairn arch check
cairn adr check
```

Then once, against a stack of the task's own (`backend/README.md`;
`WEB_PORT=<port> BACKEND_PORT=<port> docker compose -p <project> up
--build -d`), the live tests, under the core's own mover:

```sh
cd core && KEEPCLONE_SERVER_URL=<url> cargo test -p keepclone-core --test live_sync --test live_convergence --test live_account --test live_session --test live_attachments -- --ignored
```

Assumptions about the tree, to check before the first edit:

- `Command::Start` is a unit variant (`messages.rs:30`), matched bare
  at about 66 Rust sites in 19 files and about 27 Dart sites.
- The binding's `start` (`api.rs:104`) reaches `Session::new` only in
  `actor.rs` `open` (373-386), on a fresh thread; a live thread
  re-subscribes and reads none of `start`'s arguments (`actor.rs:234`).
- `GeneratedCoreBindings.start` (`core_bindings.dart:88-98`) is the one
  Dart caller of the generated `start`; the fakes in
  `mobile/test/core/core_client_test.dart` (705, 795) implement the
  `CoreBindings` interface, which V1 leaves unchanged.
- An upload's PUT is built only in `transfer.rs` `next_call` (525)
  through `blob_request` (`http.rs:237`) and read only in `upload_step`
  (835) and `record_upload` (882); `blob_answer` (`http.rs:254`) reads a
  3xx as `Refused`.
- `request` (`http.rs:321`) builds Authorization, the API version and,
  for a body, Content-Type, and nothing else.
- The request bounds live in the adapter (`http/native.rs:17-27`), not
  on the engine.
- `owed_uploads` (`transfer.rs:505`) answers nothing while the account
  is full; `stopped` (`pass.rs:668`) covers SignedOut and
  UpgradeRequired.
- `Application` is generic over `H: Http` and `C: Clock` only
  (`application.rs:142`); `keepclone-core/src` uses no `std::fs` today,
  and the crate has no `tempfile` dev-dependency.
- `let_go` (`session.rs:705`) is the one place a sign-out and the
  server's drop cancel the passes, before `into_account().close()`;
  `sign_out` (496) empties the tables after it, also from a closed
  phase.
- The signed-out watch is `delegate` (`session.rs:514-528`) over
  `says_signed_out` and `ended_signed_out` (771-805).
- A full account's push reads the storage when the read is due
  (`push.rs:60-72`), whatever the outbox holds.
- A writing command runs `stop_upload_of_removed_picture` before its
  status (`application.rs:292-311`); an `Edit` restates, so a schedule
  change after an attach raises `StatusChanged`.
- `SyncState::lifecycle` starts at Foreground (`sync.rs:87-89`) and
  `passes_run` (417) gates the schedule on it.
- The event sink drops pushes while no isolate listens
  (`actor.rs:62-70`), and the actor posts a command's events before
  its answer (`actor.rs:527`; `application.rs:191`).
- `application-api.md` (3638) says the device token never enters the
  vocabulary, and `tests/session.rs` (2006) pins that no secret reaches
  a string the API produces.
- `SyncEngine::with_policy` (`engine.rs:585`) moves each field by name,
  so a new engine field is carried there.

## Risks

- **Status drift**: an answer outside a pass must leave the status a
  pass's upload left. The parity table is what shows a gap; V12 is the
  rule most likely to be got wrong.
- **The report's walk**: naming the owed pictures needs the notes'
  walk (or the index's superset query). The walk reads the device's
  note index, which `Start`'s trash sweep fills first (about 0.4 s at
  10,000 notes on a first start, `application-api.md:922-927`); later
  walks decode only what was written since. A screenless start (F158)
  pays the first walk itself.
- **A lost event**: an `UploadsOrdered` or `UploadsCancelled` pushed
  while no isolate listens is lost. The report after the next `Start`
  recovers both; in between, a picture may wait or go twice, never be
  lost.
- **A file copy left behind** by a crash between the write and the
  rename: the next report's sweep removes it. Visible as a file in the
  directory that no order names.
- **Churn in tests that read the schedule after an attach**: V3's
  due-now changes it under the core's own mover. A failing existing
  test there is the expected change, not a regression; say so in the
  log for each one touched.
- **Overlap with `B240`** (ready; the attach path in `editor.rs` and
  `account/attachments.rs`) and `B217` (backlog; a removed picture's
  bytes): whichever lands second rebases on the other.
