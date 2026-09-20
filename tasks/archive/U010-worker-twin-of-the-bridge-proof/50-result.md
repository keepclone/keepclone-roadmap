# Result

# Commit

Nothing is committed. The branch
`doc/U010-worker-twin-of-the-bridge-proof` is cut from
`doc/U008-bridge-proof-one-slice-through-the-core` at `7f86920` with
`main` (`bc23632`) merged on top, and the working tree holds everything
below, uncommitted.

**The tree has to be split into two commits, and only the second lands.**

```text
# 1 — the spike and the patch. Stays on the branch, never lands.
   core/Cargo.toml                            one `members` line
   core/Cargo.lock
   core/spike/worker/**                       the whole spike
   core/crates/keepclone-core/**              the Account-on-wasm32 patch
   .gitignore                                 the spike's build output

# 2 — what returns. This is the commit message.
   doc/design-notes/2026-09-20-the-same-slice-through-a-worker.md
   doc/design-notes/00-RULES.md               its index row
   core/doc/architecture/bindings.md          the Loro trap
```

```text
doc(client): say what the same slice costs through a worker, measured

U008's slice was rebuilt behind a postMessage to test the half of the
application API that had never been run: whether one API really serves
both shells. Twelve of its message types cross unaltered, field for
field, and every difference between the two files is frb's shape being
dropped or the proposal's own additions. The page reads them off a .d.ts
the ordinary wasm-pack build writes, so a field renamed in Rust is a
TypeScript error with no generator step to forget.

The actor thread, its mpsc queue and its tokio runtime are answered by
the worker, twenty lines of mailbox and the envelope's id, with no
executor linked into the wasm build. The crossing costs the same order
as the bridge's default call. What is not cheap is the keystroke: the
same edit
costs 0.33 ms native and 10-30 ms in the browser, and the whole-document
write per operation is now unit 2's first problem rather than a note in
its margin.

The wasm bundle carries no Loro until a caller reaches the account, and
3 MB of it the moment one does — true of the shipped binding, so it is a
trap on bindings.md rather than a paragraph here.

Closes U010
```

The footer is not on any commit as written; add `Closes U010` to the
second when it is taken.

# Summary

A second throwaway slice was built, twin to U008's, to answer six things
about the application API the bridge note proposed — above all whether
the shape it argues for crosses a `postMessage` at all, since the
proposal's whole claim is that **one API serves both shells**.

All six are answered with running code and measured numbers, and the
deliverable is one design note,
`doc/design-notes/2026-09-20-the-same-slice-through-a-worker.md`. The
slice runs headless in Firefox and Chromium, cross-origin isolated, on
SQLite over the OPFS sync-access-handle pool: a window of cards, a note
opened, an edit typed into it, and a second account's edit landing in
that open note with no reopen, plus the note surviving the worker being
killed.

Three things came back that nobody went looking for. One is a bug in the
facade, one corrects a claim F103 left open, and one moves a known cost
from a footnote to a blocker.

```yaml
1  a note that is open on a device is pushed by no pass. close_note is
   what seals the session, so while an editor holds a note open, nothing
   the user is typing reaches their other devices. Every shell keeps the
   editor open. Reproduced natively; still open how it is fixed
2  the wasm bundle carries no Loro. F103's result says it does and that
   nothing measured it; measured, keepclone_wasm.wasm has zero Loro
   symbols — the linker drops what no export reaches. It does arrive,
   3 MB of it, the moment a browser caller reaches the account
3  the keystroke costs 10-30 ms in the browser against 0.33 ms native,
   same code. It is the per-operation whole-document write U008 already
   found, thirty to ninety times worse in wasm. A web shell sending one
   command per keystroke drops frames
```

## The numbers

Medians of 5 runs, each 100 empty round trips or 40 keystrokes, after a
20-round-trip warm-up. The brackets are the spread of those medians over
four sittings on a machine also running other agents' builds — load,
mostly. The verdicts turn on factors of thirty, not on the spread.

```yaml
empty round trip, page → worker → page, ms:
  chromium (headless shell):        [0.059 – 0.224], typically 0.07
  firefox 153.0.4:                  [0.065 – 0.216], typically 0.17
  U008, frb asynchronous:            0.129
  U008, frb + the actor's channel:   0.158
  U008, frb #[frb(sync)]:            0.012

one keystroke, ms, release, 8-13 notes in the account:
  chromium, one view open:          [12.0 – 25.1]
  chromium, no view open:           [ 9.8 – 18.7]
  firefox,  one view open:          [17.8 – 42.6]
  firefox,  no view open:           [16.0 – 29.5]

the same code, no browser and no boundary:
  native release, one view open:    1.166
  native release, no view open:     0.329
  native debug,   one view open:   10.307
  native debug,   no view open:     3.216
  U008, release, inside Rust:       0.348   ← the same number as 0.329

bundle:                     module      gzip -9   brotli q11
  keepclone-wasm  raw      2731 KiB     888 KiB      667 KiB
  keepclone-wasm  wasm-opt 1733 KiB     722 KiB      551 KiB
  the spike       raw      7429 KiB    2198 KiB     1544 KiB
  the spike       wasm-opt 5049 KiB    1986 KiB     1389 KiB

code section by crate, from the wasm name section:
  the spike:  loro 2986 KiB (53.6%), sqlite 681, the spike itself 315,
              keepclone-sync 169, document 77, crypto 76
  the binding: sqlite ~1500 KiB, crypto 80, the binding itself 32,
              wasm-bindgen 31, loro 0
```

## The six answers, in one block

```yaml
1 does the vocabulary cross unchanged:
    yes. api.rs 337 lines → messages.rs 336; twelve types identical
    field for field, the Dto suffix the only edit. The 245/246-line diff
    is: 132 lines of frb free functions becoming one Command enum, the
    two readings of the event collapsing to one, the seven-field
    OperationDto becoming the enum the facade already has, the error
    becoming a variant of the reply, and close_view + origin added
2 typed access on the page:
    yes, and load-bearing. tsify-next 0.5.6 puts the .d.ts inside
    wasm-pack's output. A renamed field is TS2551 in the ordinary build
3 what replaces the actor:
    the worker is the thread; a thread_local VecDeque is the mpsc queue
    (the only part that had to be written — 20 lines, because onmessage
    does not serialise for you); the envelope id is the reply Sender;
    and the tokio runtime is gone with nothing in its place. Proven
    against a real sync_pass, push and pull, over the fake server
4 what the crossing costs:
    59-224 µs, against frb's 129 µs default and 158 µs with the channel
    — the same order, and cheaper on a quiet machine. #[frb(sync)]'s
    12 µs is still fastest and U008 was still right to refuse it
5 Account on wasm32:
    24 hunks, +27/−19 over six files; nineteen are a cfg line deleted.
    The Http port needs no Send bound and already fits a browser future.
    The one hazard is SystemClock: SystemTime::now() compiles for
    wasm32 and panics when called
6 does OPFS carry it:
    yes, both browsers, with the headers parsed out of nginx.conf. A
    note survived terminate() and a fresh worker on the same database
```

# Changes

```yaml
returning (3 files):
  doc/design-notes/2026-09-20-the-same-slice-through-a-worker.md   new
  doc/design-notes/00-RULES.md                     its index row
  core/doc/architecture/bindings.md                one trap: "The wasm
      bundle carries no Loro until a caller reaches the account"

branch only, never lands (the spike):
  core/Cargo.toml                    one members line for spike/worker
  core/Cargo.lock
  .gitignore                         pkg/, page/dist/, page/node_modules/
  core/spike/worker/Cargo.toml       tsify-next =0.5.6,
                                     serde-wasm-bindgen =0.6.5, tokio dev
  core/spike/worker/src/messages.rs  336  api.rs made to cross
  core/spike/worker/src/slice.rs     741  devices.rs without the runtime,
                                          + 5 tests and 1 ignored timing
  core/spike/worker/src/lib.rs       196  the surface and the mailbox
  core/spike/worker/page/worker.js    38
  core/spike/worker/page/main.ts     ~430 the only consumer of the .d.ts
  core/spike/worker/page/index.html
  core/spike/worker/page/tsconfig.json, package.json, package-lock.json
  core/spike/worker/check/run.mjs    ~230 the headless runner

branch only, never lands (the patch):
  core/crates/keepclone-core/Cargo.toml       keepclone-document
                                              unconditional
  core/crates/keepclone-core/src/lib.rs       3 cfgs off mod account and
                                              the re-exports
  core/crates/keepclone-core/src/account.rs   NativeHttp and SystemClock
                                              gated; Account's
                                              declaration forks on its
                                              two defaults
  core/crates/keepclone-core/src/api.rs       5 cfgs deleted
  core/crates/keepclone-core/src/enrolment.rs 2 cfgs deleted
  core/crates/keepclone-core/src/storage.rs   2 cfgs deleted
```

# Tests

```text
cd core && cargo fmt --check                            clean
cd core && cargo clippy --all-targets -- -D warnings    clean
cd core && cargo test      550 passed, 0 failed, 27 ignored, 60 suites
                           (baseline 545 / 0 / 26 / 58 — the spike's five
                            plus one ignored timing, nothing regressed)
cd core && cargo clippy --target wasm32-unknown-unknown \
    -p keepclone-worker-spike -- -D warnings            clean
cd core && wasm-pack build spike/worker --release --target web    ok
cd core/spike/worker/page && npx tsc --noEmit           no errors
node core/spike/worker/check/run.mjs --browser firefox   exit 0
node core/spike/worker/check/run.mjs --browser chromium  exit 0
cairn adr check                                         no findings
cairn arch check                     10 findings (unused) — the baseline
```

The runner's verdict is thirteen fields and all must be true: both
scopes cross-origin isolated, the OPFS VFS in use, the four slice steps,
a remote redraw of a note nobody reopened, both event origins seen, a
closed view refusing a second close, the row surviving a worker restart,
all three readings taken, and no failure reported.

The five Rust tests are in `slice.rs` and run with `cargo test`:

```text
a_remote_edit_lands_in_a_note_that_stays_open
a_note_left_open_is_pushed_by_no_pass          ← finding 1
a_remote_change_is_not_marked_as_this_page_s_own
a_view_answers_only_the_range_that_moved
a_closed_view_is_no_longer_a_view
the_keystroke_cost_inside_rust                 ← #[ignore], a reading
```

# Documentation

One design note, its index row, and one trap. No ADR was written or
revised; ADR-0038 r4, r5 and r7 all stand, and r5 in particular is
confirmed by use — the OPFS VFS in a dedicated worker, installed once
before the first open, carried the whole slice.

`doc/toolbox.md` gets no row: every command here runs against throwaway
paths, which is the reasoning U008 recorded and this task follows.

# For the maintainer: F099's amendment

The plan holds this as text rather than editing F099. Exact wording,
to append to F099's description:

> **A browser `Clock` is part of this task, alongside the `fetch`
> adapter.** `keepclone_sync::Clock` is a port the account takes by
> value, and the facade's `SystemClock` calls `SystemTime::now()`, which
> compiles for `wasm32-unknown-unknown` and panics when called. A
> browser build that takes the default is green and dead. F099 supplies
> `Date.now()` behind that port and hands it to `Account::open_with` by
> name.
>
> **Deleting `Account`'s default type parameters is part of it too.**
> `Account<H: Http = NativeHttp, C: Clock = SystemClock>` is the only
> reason the type declaration has to fork per target, and the defaults
> are what let a browser build reach `SystemClock` by accident. Deleting
> them makes every caller name its ports; it reaches the facade's own
> tests, which is why U010 could not do it.
>
> **Budget 3 MB of Loro.** The shipped wasm bundle carries none today —
> the linker drops what no export reaches — and gains 2986 KiB of code
> (1733 KiB → 5049 KiB after `wasm-opt`, 551 KiB → 1389 KiB brotli) the
> moment a browser caller reaches the account. The trap on
> `core/doc/architecture/bindings.md` has the measurement.

# Follow-up

```yaml
- an open note is pushed by no pass. The facade seals a session on
  close_note only, so nothing a user is currently typing reaches their
  other devices. Keep syncs an open note live. Whether the fix is a
  periodic seal, a seal per pass, or a flush on the facade is unit 2's;
  it wants a task of its own and this is the first sighting
- the per-operation whole-document write, 10-30 ms per keystroke in the
  browser. U008 filed it as unit 2's to look at; it is now the thing
  that decides whether a web shell is usable, and it should be scored
  as such rather than left in a margin
- F103's result says the wasm bundle carries Loro. It does not. Worth
  correcting in place if an archived result is ever corrected; the trap
  on bindings.md is where a reader will now land
- the 500 ms window where a terminated worker still holds its OPFS sync
  access handles. A real tab reload has it and nobody has looked at it
- U009's UTF-16-against-scalar-offsets question is untouched: the page
  measures in UTF-16, Rust in scalars, and the spike types ASCII only
- back-pressure on the event stream during a large pull, still open
  from the bridge note
```
