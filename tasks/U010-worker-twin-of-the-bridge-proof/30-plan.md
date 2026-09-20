# Plan

## Analysis

### What U008 left to build on

The branch `doc/U008-bridge-proof-one-slice-through-the-core` carries the
spike in four commits (`6d05953`..`24575ed`) and the returning design
note in `7f86920`, which is already on `agent1` as `71231ac`. Under
`core/spike/bridge/src/`:

```yaml
api.rs      337 lines  the message vocabulary: CardDto, NoteDto, LineDto,
                       SpanDto, MarksDto, EditDto, OperationDto +
                       OperationKind, ViewSort, ViewFilter, Device,
                       PassOutcomeDto, CoreEvent + CoreEventKind, and the
                       second reading CoreSignal; plus `use
                       flutter_rust_bridge::frb` and StreamSink
devices.rs  759 lines  the slice itself: two `Account<FakeServer,
                       ManualClock>` over one fake server, the views and
                       their order, `moved_range`, the cards, the events.
                       Reaches the engine's fake server by `#[path]`
actor.rs               one std::thread, an mpsc Command enum with a reply
                       Sender per call, a `static OnceLock<Mutex<Sender>>`,
                       and a tokio current-thread Runtime it block_on's
```

`devices.rs` is the part the worker wants verbatim; `api.rs` is the part
under test; `actor.rs` is the part that cannot exist in a worker and
whose replacement is question 3.

### What the wasm side already is

```yaml
core/bindings/wasm/       cdylib over the facade, wasm-bindgen 0.2,
                          errors as JsError, openStorage installs the
                          OPFS VFS itself
core/bindings/wasm/check/ check.mjs serves pkg/, the page and the vectors
                          from a node server with every `add_header`
                          parsed out of frontend/nginx.conf, launches
                          `firefox --headless` or Playwright's Chromium
                          with `--headless=new`, waits for one POSTed JSON
                          result, prints YAML, exits 0 only on a full pass
core/playground/          the other wasm-in-a-page reference: wasm-pack
                          --out-dir www/pkg, a served static page, and a
                          driver that drives it through playwright-core
```

`check.mjs` is the model for this spike's runner: the same
header-parsing server, the same browser launch, the same one-POST
protocol. It is read, not edited.

### What keeps `Account` off `wasm32` today, read from the code

Four things, and only the first is what the task's description assumed:

```yaml
lib.rs:18        `mod account;` and its `pub use` block are behind
                 `cfg(not(all(target_family="wasm", target_os="unknown")))`
account.rs:29    `use keepclone_sync::{… NativeHttp …}` unconditionally,
                 and `H: Http = NativeHttp` as the default type parameter
                 (:80) with `Account::open` constructing it (:107)
account.rs:399   `SystemClock` calls `std::time::SystemTime::now()`, which
                 on wasm32-unknown-unknown is not a clock
Cargo.toml       `keepclone-document` is a native-only dependency of the
                 facade — although `keepclone-sync` depends on it
                 unconditionally, so the crate is in the wasm graph
                 already and this is a one-line gate, not a port
```

What is **not** in the way, and is the finding to confirm: the `Http`
port is `fn send(&self, …) -> impl Future<…>` with no `Send` bound
(`keepclone-sync/src/ports.rs`), so a `!Send` browser future satisfies
it as written; and the engine's fake server
(`keepclone-sync/tests/support/fake_server.rs`, 923 lines) is plain std
plus `serde_json` with an `async fn send` that returns a ready value — no
reactor, no threads.

### Machine facts, established 2026-09-20

```yaml
wasm-pack:   0.15.0                      (toolbox's pin)
cargo/rustc: 1.98.1, wasm32-unknown-unknown installed
clang:       Ubuntu 14.0.0-1ubuntu1.1, wasm32 in `clang -print-targets`
             — the minimum storage.md's trap names; CFLAGS_wasm32… is
             already in core/.cargo/config.toml
firefox:     153.0.4 on PATH
chromium:    Google Chrome for Testing 153.0.8010.12, both the full build
             and the headless shell, under ~/.cache/ms-playwright
             (chromium-1243, chromium_headless_shell-1243) — check.mjs's
             defaultChromium() finds them with no flag
node:        v22.14.0
wasm-opt:    not on PATH; wasm-pack fetches its own binaryen
brotli:      no CLI and no python module. Use node's
             `zlib.brotliCompressSync` at quality 11; gzip is `gzip -9`
```

### Rules the work sits under

`cairn context core/bindings/wasm/src/lib.rs` names ADR-0038 as the
record binding it and one trap, "The OPFS VFS exists only in a dedicated
worker" (`core/doc/architecture/storage.md`): `install_vfs().await` once
per worker before the first `open`, or `VfsNotInstalled`. `doc/design-
notes/` is outside every slice registry and no record binds it. The
`cairn guard bash` hook is about `fvm`, `flutter` and `dart` only; no
command in this plan touches them.

## Implementation Strategy

One throwaway crate compiled to wasm, one bare page, one runner, and a
write-up. The worker is the twin of U008's actor thread, and the
comparison is mechanical because the message file is copied rather than
rewritten.

**The branch and the worktree.** Cut `doc/U010-worker-twin-of-the-bridge-
proof` from `doc/U008-bridge-proof-one-slice-through-the-core` — which is
checked out in another worktree, so the branch is created at that commit
rather than switched to — and work in a worktree of its own. That branch
carries `core/spike/bridge` and `frontend/spike_bridge`, neither of which
is edited; what it buys is that the message types are one `cp` away and
`git diff` prices every change to them.

**The crate.** `core/spike/worker/`, a `cdylib` workspace member beside
`core/spike/bridge`:

```yaml
src/messages.rs  core/spike/bridge/src/api.rs copied, with the frb
                 attributes and StreamSink removed and serde + Tsify
                 derives put on. The diff against its origin is the
                 evidence for question 1 and is quoted in the note
src/slice.rs     core/spike/bridge/src/devices.rs copied; the same
                 `#[path]` to the engine's fake server, ManualClock kept,
                 `tokio::runtime::Runtime` and `std::time::Instant` gone
src/lib.rs       the wasm-bindgen surface: `start()`, `send(command)`,
                 a thread_local holding the slice, and the emit that
                 posts an event to the page
```

**The worker is the actor.** U008's actor exists because `FakeServer` is
`Rc<RefCell<…>>` and `rusqlite::Connection` is not `Sync`, so the state
had to sit on one thread reached by messages. A dedicated worker *is*
that thread: the state is a `thread_local!` in the module, a command
arrives as `onmessage`, and a reply or an event goes back by
`postMessage`. `wasm-bindgen-futures::spawn_local` drives the futures on
the worker's event loop; the reply carries the command id the page sent,
which is what U008's reply `Sender` was. Nothing blocks, so no executor
and no runtime is linked in. The claim to falsify: **the actor thread's
job is done by the worker itself, and the tokio runtime disappears
without anything taking its place** — with `sync_pass` over the fake
server as the case that would show otherwise.

**TypeScript from the Rust types: `tsify-next`.** Compared before
choosing:

| | What it buys | What it costs |
|---|---|---|
| `tsify-next` (+ `serde-wasm-bindgen`) | The `.d.ts` is an output of `wasm-pack build`: no second generator, nothing to keep in step, and a rename is a TypeScript error after the ordinary build. Serde attributes are honoured, so `#[serde(tag = …)]` gives a narrowing union | Two dependencies in the spike crate, one a community fork pinned against `wasm-bindgen` 0.2.x — a `wasm-bindgen` bump can block it. Per-call serde conversion, which the round-trip measurement prices anyway |
| `ts-rs` | No runtime at all, well maintained, independent of how the wasm boundary is spelled | The types are written by a separate `cargo test` run, so the gate has to prove the checked-in output is current — exactly the staleness the criterion is there to catch. It describes the shape and does not convert it, so `serde-wasm-bindgen` is still needed |
| `specta` | The most expressive of the three; Tauri's, so sum types and generics are well covered | The heaviest tree by far, a separate export run like `ts-rs`, and far more machinery than ten message types need |

**Taken: `tsify-next`**, because the acceptance criterion is that a
rename breaks the TypeScript build, and only a generator whose output
the build itself produces cannot go stale. Step 2 of the checklist is a
compatibility probe on one type before the rest is written; if it does
not track the pinned `wasm-bindgen`, fall back to `ts-rs` plus a gate
line that regeneration is a no-op, and say so in the note.

**Sum types cross tagged.** `#[serde(tag = "type", rename_all =
"camelCase")]` on `CoreEvent`, the command and the reply, so TypeScript
narrows on `event.type` in a `switch` the way U008's Dart narrows on a
`freezed` class — and an error is a variant rather than a message, which
settles the description's third question. Externally tagged
(`{"NoteChanged": {…}}`) is rejected: it reads `foo["NoteChanged"]` at
every call site, which is the thing this task is checking against.

**The page.** `core/spike/worker/page/`, written in TypeScript, type-
checked with `npx tsc --noEmit` against the generated `.d.ts` and emitted
to plain ES modules — no bundler, no framework, no dependency but
`typescript` at a pinned version the executor records. It shows a list
window as text rows, opens a note on a click, types into a plain
`<input>`, and prints the event log. The second account's edit is sent by
a button that issues the same `type_on_second_device` command U008 has,
and the page must show it landing in the open note without reopening it.

**The runner.** `core/spike/worker/check/run.mjs`, modelled on
`check.mjs` and reading the same headers out of `frontend/nginx.conf` —
cross-origin isolation is what OPFS and the worker need. It serves the
page, launches Firefox and Chromium as `check.mjs` does, waits for one
POSTed JSON report, prints it as YAML, and exits 0 only when every step
passed and the measurements arrived. Copying its ~80 lines rather than
importing them keeps the spike out of the shipped check's way.

**Storage.** `install_vfs().await` then `open` inside the worker, per
`storage.md`'s trap; device "here" on OPFS under its own file name,
device "there" in memory. If two databases in one worker's pool fights,
both go in memory and the note says so — the description allows it.

**`Account` on `wasm32`.** The smallest patch that makes
`cargo build --target wasm32-unknown-unknown -p keepclone-core` succeed
with `Account` compiled in: lift the four `cfg`s named in the Analysis,
move `keepclone-document` to an unconditional dependency, gate
`NativeHttp`/`Account::open`/`SystemClock` rather than the module. It
stays on the branch; what returns is the patch quoted in the note, with
each hunk's reason and what F099 would have to supply in its place —
above all a `Clock` for the browser (`Date.now()`), since `SystemClock`
is not portable and is the one that would silently panic at run time.
**No `fetch` adapter is written**: the slice's `Http` is the engine's
fake server, and what the note says about `fetch` is what the port
demands, read from `ports.rs`.

**The measurements.** Two, both compared against a number that already
exists:

```yaml
bundle:
  raw:      core/target/wasm32-unknown-unknown/release/*.wasm, the
            compiler's output before wasm-bindgen
  wasm-opt: pkg/*_bg.wasm from `wasm-pack build --release`
  gzip -9 and node's brotliCompressSync(quality 11) of that
  measured for both `keepclone-wasm` (the shipped binding, which is what
  F103's finding is about) and the spike module
  Loro's share: build `-p keepclone-wasm` again in a detached worktree at
  `a2fbb59`, the commit before F103 made keepclone-sync unconditional,
  and subtract. If that commit does not build for wasm32, fall back to
  the `cargo tree --target wasm32-unknown-unknown -p keepclone-wasm`
  count and say the delta could not be isolated
round trip:
  `performance.now()` in the page around: an empty message to the worker
  and back, and one keystroke command to the event that answers it.
  Median of at least five with the range, both browsers, comparable with
  U008's 129 µs empty / 787 µs keystroke over frb
```

**The deliverable is a design note of its own**, `doc/design-notes/
<YYYY-MM-DD>-<slug>.md` with an `Area` field and an `Outcome` block, plus
its row in `doc/design-notes/00-RULES.md`. A section inside U008's note
was considered and rejected: the repository's rule is to funnel into
scoped files rather than grow one, U008's is 798 lines about a different
shell, and its own text predicts this note ("a finding worth a note of
its own"). Anything the spike learns that is true of the **shipped**
wasm binding or the storage crate is a trap on that page instead, as
U008 put one on `bindings.md`.

### Shapes rejected on the way

```yaml
a crate depending on core/spike/bridge: it is a frb cdylib that does not
  build for wasm32; copying the one file is what makes the diff the
  evidence
comlink or any RPC library: it would answer the question the task asks —
  whether the vocabulary crosses — with a library's answer
JSON strings over postMessage: passes trivially and proves nothing about
  structured clone or about typed access; the page must read `foo.bar`
wasm-bindgen-rayon or shared-memory threads: the point is that there are
  no threads in the worker; re-introducing them dodges question 3
rewriting the message types for the browser: that is the failure mode
  being measured, not a strategy
touching core/bindings/wasm to carry the slice: the shipped binding is
  the facade's surface, not an application API; the spike gets its own
  crate as U008 got its own
```

### Open to veto

The maintainer was away; these were taken by default and each is cheap to
reverse before step 3. Vetoing any of them changes the plan and not the
task's Goal.

```yaml
1: tsify-next as the generator, over ts-rs and specta
2: the worker itself as the actor — a thread_local and spawn_local, with
   no executor and no tokio anywhere in the wasm build
3: the branch cut from U008's, and the message types copied rather than
   rewritten, so the diff is the answer
4: internally tagged sum types (`#[serde(tag = "type")]`) rather than
   serde's external default
5: a failure as a variant of the reply union, not a message string
6: patching the facade on the throwaway branch to get Account onto
   wasm32, and quoting the patch instead of landing it
7: a design note of its own rather than a section inside U008's
8: OPFS for one device and memory for the second, memory for both as the
   fallback
9: F099's amendment delivered as text in 50-result.md for the maintainer,
   rather than written into F099 by this task
```

## Files to Modify

Everything below is on the throwaway branch unless the last two rows say
otherwise.

| Path | Why it changes |
|---|---|
| `core/Cargo.toml` | one `members` line for `spike/worker`, as U008 added one for `spike/bridge` |
| `core/spike/worker/Cargo.toml` | new, package `keepclone-worker-spike`: `keepclone-core`, the four crates the `#[path]` fake server needs, `wasm-bindgen`, `wasm-bindgen-futures`, `serde`, `serde_json`, `serde-wasm-bindgen`, `tsify-next`, each pinned exactly |
| `core/spike/worker/src/messages.rs` | new: the copied vocabulary with serde and `Tsify` derives |
| `core/spike/worker/src/slice.rs` | new: the copied slice, without the runtime and `Instant` |
| `core/spike/worker/src/lib.rs` | new: the wasm-bindgen surface and the `thread_local` state |
| `core/spike/worker/worker.js` | new: the module worker — init, install the VFS, route `onmessage` into the module, post replies and events back |
| `core/spike/worker/page/*.ts`, `index.html` | new: the bare page, the list window, the note, the event log, the measurements |
| `core/spike/worker/check/run.mjs` | new: the headless runner over both browsers |
| `core/crates/keepclone-core/src/lib.rs`, `src/account.rs`, `Cargo.toml` | the `Account`-on-wasm32 patch — **branch only, never lands**; its diff is evidence |
| `doc/design-notes/<date>-<slug>.md` | **returns**: the write-up |
| `doc/design-notes/00-RULES.md` | **returns**: its index row |
| `core/doc/architecture/storage.md` or `bindings.md` | **returns**, only if the spike found something true of the shipped binding or storage crate: one `trap:` block on the page whose subject it is |

## Task Checklist

1. Record the baseline on a clean tree before the first edit: the three
   `core` gate lines, `cairn arch check`, `cairn adr check`, and the
   machine facts above re-read rather than trusted.
2. Cut the branch from U008's and take a worktree of it. Probe
   `tsify-next` against the pinned `wasm-bindgen` on one type — a build
   and a `.d.ts` that names it — before any other code is written; take
   the `ts-rs` fallback here or not at all.
3. Copy `api.rs` to `src/messages.rs` and make it cross: serde derives,
   `#[serde(tag = …, rename_all = "camelCase")]` on every sum type, the
   frb attributes and `StreamSink` gone, `CoreSignal` dropped (it was
   frb's second reading and has no counterpart here), `close_view` and
   the event `origin` added, since the proposal has them and U008's file
   does not. Keep the diff readable: it is the evidence.
4. Copy `devices.rs` to `src/slice.rs` and get it compiling for
   `wasm32-unknown-unknown` — no `Runtime`, no `Instant`, `ManualClock`
   kept. Establish here, and write down, the minimal `Account` patch that
   lets it link.
5. Write `lib.rs`, `worker.js` and the page so one command crosses end to
   end, and prove the page reads `foo.bar` off a generated type.
6. Write `check/run.mjs` and get the slice's four steps passing headless
   in both browsers: a window of cards, an open note, a typed edit, the
   second account's edit landing in the open note with no reopen.
7. Put storage under it: `install_vfs().await` then `open` in the worker,
   OPFS for one device. Prove a row survives a worker restart, or record
   that it fell back to memory and why.
8. Run the rename experiment once — one field in Rust, rebuild, `tsc
   --noEmit` — and keep its output verbatim. Revert it.
9. Measure the bundle and the round trip as the strategy sets out,
   including the `a2fbb59` build for Loro's share.
10. Write the design note: the six questions each answered or explicitly
    not, the message diff, the patch with its hunks, the numbers, and the
    list of what must move before F100's unit 2 builds the API. Add its
    index row; add a trap to its subject page if the spike found one.
11. Run the done gate. Write `50-result.md` with the proposed commit
    message for the returning commit alone, and F099's amendment as exact
    text for the maintainer.
12. Propose the commit; do not commit in the repository, and never push.

## Boundaries

- **Nothing under `core/crates/**` or `core/bindings/**` returns.** The
  `Account` patch exists to be measured and quoted; the returning commit
  must not contain a line of it. `core/bindings/wasm/` in particular is
  read as the reference and left alone — `check.mjs`, `index.html` and
  `worker.js` are not edited, extended or parameterised for the spike.
- **No `fetch` adapter, in any crate.** It is F099's, named so in
  `ports.rs` and in F099's description. The slice's `Http` is the
  engine's fake server. Writing one here moves work into a spike and
  leaves F099 reviewing a decision it did not make.
- **`frontend/**` is not touched at all**, `spike_bridge/` included.
  `frontend/nginx.conf` is read by the runner and never edited: the
  headers being parsed rather than copied is the property that keeps the
  check and the deployment from drifting.
- **`core/spike/bridge/**` is read, copied out of, and never edited.**
  U008 is in review; an edit there changes what a reviewer is reading.
- **No ADR is written or revised**, and `F100`'s description is not
  edited. ADR-0038 r4, r5 and r7 and the shape of the application API
  belong to the maintainer's gate; this task supplies evidence to it.
  Contradicting an ADR is a finding for the note, not an edit.
- **No other task's files are edited.** F099's amendment is text inside
  `50-result.md`; `task-update` is the skill that would apply it, and the
  maintainer's is the hand.
- **The machine-wide compose stack is not touched**, and no backend is
  needed: the fake server is in-process.
- **The `frontend/` toolchain is not run.** No `fvm`, no `flutter`, no
  `dart` — there is no Dart in this task.
- **No trap binds a path under `core/spike/**`.** Throwaway paths do not
  get documentation that outlives them; a finding about the shipped
  binding goes on the shipped binding's page.
- **`doc/toolbox.md` gets no row.** Every command here runs against
  throwaway paths, and the page covers this repository's shipped
  toolchain — the reasoning U008 recorded and this task follows.

## Definition of done

Run in the U010 worktree, never in another agent's checkout. The
baseline for the first three is taken in step 1, before any edit.

```sh
cd core && cargo fmt --check                            # clean
cd core && cargo clippy --all-targets -- -D warnings    # clean
cd core && cargo test                                   # no new failures
cd core && cargo clippy --target wasm32-unknown-unknown \
    -p keepclone-worker-spike -- -D warnings            # clean
cd core && wasm-pack build spike/worker --release --target web
cd core/spike/worker/page && npx tsc --noEmit           # no errors
node core/spike/worker/check/run.mjs --browser firefox  # exit 0
node core/spike/worker/check/run.mjs --browser chromium # exit 0
cairn adr check                                         # no findings
cairn arch check                                        # the baseline's count
```

On the returning commit — the one prepared for `main`, which is the
branch's tip and not the branch:

```sh
# the write-up, its index row, and at most one subject page
git show --stat --name-only HEAD
# no code, no spike, no other task's paths, in the returning commit
git show --name-only --format= HEAD | grep -E '^(core/(crates|bindings|spike)|frontend)/' | wc -l   # 0
# the write-up is a note, not a trap page
grep -c '^trap:' doc/design-notes/*-<slug>.md           # 0
# it is indexed
grep -c '<slug>' doc/design-notes/00-RULES.md           # 1
# the facade patch stayed on the branch
git show --name-only --format= HEAD -- core/crates/keepclone-core | wc -l  # 0
```

Every line above is scoped to `HEAD`, the one commit prepared for
`main`, and not to `main...HEAD`: the branch carries U008's spike
commits as well as this task's, so a range would answer for both. U008
had to restate its own last gate line for that reason.

Claims the note has to carry, each answered in it or explicitly recorded
as unanswered, with the evidence named:

- which message types crossed `postMessage` unchanged, and for each that
  did not, the shape it needed and why
- that `foo.bar` holds in the page for every generated type, sum types
  included, and that a Rust rename fails `tsc` — with the output
- what replaced the actor thread and the tokio runtime, and whether the
  engine's futures ran on the worker's event loop unchanged
- the minimal `Account`-on-`wasm32` patch, hunk by hunk, how far the fake
  `Http` carried the slice, and what F099's `fetch` adapter must satisfy
- the bundle in four numbers, Loro's share or why it could not be
  isolated, and the round trip beside U008's
- whether storage was OPFS or memory, and what that cost
- the list of what must move before F100's unit 2 builds the application
  API, and what stays as proposed

## Risks

| Risk | What would show it | What then |
|---|---|---|
| `tsify-next` does not track the pinned `wasm-bindgen` | the step-2 probe fails to build or emits no `.d.ts` entry | take `ts-rs` and add the regeneration gate line; record the swap and its reason in the note |
| the `Account`-on-`wasm32` patch cascades past the four `cfg`s | the wasm32 build keeps naming new items after the lift | stop at the first ten hunks, record the cascade as the finding, and run the slice over the document and sync crates directly so the four steps still pass |
| `SystemClock` panics at run time rather than failing to build | a green build and a dead worker | `ManualClock` is used throughout; the panic is reproduced deliberately once and written down, because it is what F099 would hit |
| two SQLite files in one OPFS pool fight | `VfsNotInstalled`, a locked handle, or a second `open` that hangs | both devices in memory, stated in the note; persistence is the smaller half of the question |
| the bundle is large enough to change F099's plan | the measurement itself | that is the finding, not a failure; it goes to the gate with the `cargo tree` Loro count beside it |
| structured clone makes the round trip look free because the fake server never yields | an empty-message time indistinguishable from the keystroke | measure both, as U008 did, and say plainly which part of the number is the core's work |
| the spike's commits are taken for the deliverable | a returning commit with code in it | the gate's `git show --name-only` line; the result names the one commit meant to land, as U008's did |
| U008 is still in `review`, so its API proposal can move | a reviewer changes the proposed shapes under this task | the note is written against U008's note as it stands and says so; a later change to it is the gate's to reconcile |
