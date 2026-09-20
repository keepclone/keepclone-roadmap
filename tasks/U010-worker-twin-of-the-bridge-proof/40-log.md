# Log

## The base the branch was cut from, and why it is not U008's tip alone

The plan says cut from `doc/U008-bridge-proof-one-slice-through-the-core`
so the message file is one `cp` away and `git diff` prices every change.
That branch sits at `7f86920`, whose base is `a2fbb59` — **before F103**.
The plan's own Analysis, though, reads the account against F103's code
(`SecureStore`, `SecretString`, `keepclone-sync` unconditional), and the
`Account`-on-`wasm32` question the task asks is a question about F103's
tree, not about the tree U008 left.

Taken: branch `doc/U010-worker-twin-of-the-bridge-proof` cut at `7f86920`,
then `git merge main` (`bc23632`) on top — one merge commit, no conflicts.
That keeps both properties: `core/spike/bridge/src/api.rs` is in the tree
to copy and diff against, and the facade under the patch is the one F099
will actually meet. Pricing `Account` against `a2fbb59` would have
measured a crate that no longer exists.

## The machine ran out of disk three times

`cargo test` in the baseline died part-way with `ENOSPC`, and it happened
twice more during the work — once mid-`Edit`, once in the middle of a
release build. The disk is the machine's single 913 GB root, 100 % full,
with six `core/target` directories across the checkouts and worktrees
holding 102 GB of it. Only this worktree's is mine, so what was freed was
this worktree's `target/debug/incremental`, `target/release` and
`target/wasm32-…/release/incremental` — repeatedly, as each rebuild put
them back. Nothing outside this worktree was touched.

One measurement was lost to it and is recorded as lost: Loro's share of
the shipped bundle was to come from rebuilding `keepclone-wasm` at
`a2fbb59` in a detached worktree, and there was no room for a second
target directory. What replaced it is better evidence, not a fallback —
see step 9. Recorded as friction.

## Baseline, clean tree, before the first edit

```text
cd core && cargo fmt --check                          clean (exit 0)
cd core && cargo clippy --all-targets -- -D warnings  clean (exit 0)
cd core && cargo test        545 passed, 0 failed, 26 ignored, 58 suites
cairn adr check                                       no findings
cairn arch check                                      10 findings (unused)
```

The ten `arch check` notices are the same `may_depend_on … no import goes
through any of its via` lines U008's baseline recorded.

Machine facts re-read rather than trusted:

```yaml
wasm-pack:     0.15.0
node:          v22.14.0
firefox:       153.0.4
chromium:      Google Chrome for Testing 153.0.8010.12, both the full
               build and the headless shell, under ~/.cache/ms-playwright
wasm-bindgen:  0.2.128 in core/Cargo.lock   # the plan did not name it
tsify-next:    0.5.6 is newest, and asks for wasm-bindgen ^0.2.100
typescript:    5.9.3, pinned in page/package.json — the one devDependency
```

## Step 2: the `tsify-next` probe, before anything else was written

One struct, one `#[tsify(into_wasm_abi, from_wasm_abi)]`, one
`wasm-pack build spike/worker --release --target web`. The `.d.ts` came
out naming it, with `rename_all = "camelCase"` honoured:

```typescript
export interface ProbeCard { id: string; labelCount: number; }
export function probe(): ProbeCard;
```

So `tsify-next` 0.5.6 tracks `wasm-bindgen` 0.2.128. **The `ts-rs`
fallback was not taken**, and per the plan it was take-it-here-or-not-at-
all.

## Steps 3–4: what the copies cost

```text
api.rs      337 lines  →  messages.rs  336 lines   +245 / −246
devices.rs  759 lines  →  slice.rs     741 lines   +358 / −376
actor.rs    271 lines  →  lib.rs       196 lines   rewritten, not copied
```

`slice.rs`'s diff is larger than the work in it: `Runtime` and `Instant`
gone, `sync_pass`/`type_over_there` become `async fn`, the `Dto` suffixes
dropped from every type name, the events carry an `origin`, `close_view`
added, `Devices::open` takes a database name, and `Operation::into_core`
loses thirty lines of `ok_or_else(missing("at"))` because the sum type
cannot be missing a field. The keyring is stashed in the `meta` table so
a second worker can read the first one's notes — flagged in the code and
in the note as the one thing a shipped browser must not copy.

The `Account` patch settled at **24 hunks, +27 / −19 over six files**.
Nineteen of the hunks are a `#[cfg(not(wasm))]` line being deleted. The
plan's Analysis named four things in the way and had the right three;
what it did not have are `api.rs`'s five gates, `enrolment.rs`'s two and
`storage.rs`'s two, all of them "native while the `Account` is" and so
native for no reason of their own.

## Steps 5–7: the browser

Written, then debugged against a real failure. The page's step 4 came
back `refused: {"kind":"account","message":"no note with this id on this
device"}`, which was not a spike bug: **a note that is open on a device is
pushed by no pass**. Reproduced natively in ten seconds once the slice
had tests, and kept as
`slice.rs::a_note_left_open_is_pushed_by_no_pass`. The page's sequence
now pushes before it opens anything, and the finding is a section of the
note.

Storage went in without a fight. `install_web_storage().await` once per
worker, `opfs-sahpool` for device *here* and `:memory:` for *there* —
the two-databases-in-one-pool fallback the plan allowed was not needed.
A `terminate()` and a fresh worker on the same database read the note
back, title, body, merged remote text and all, with a 500 ms wait for the
old worker to let go of its sync access handles.

## Step 8: the rename experiment, verbatim

`label_count` → `labels_on_it` in `messages.rs`, `wasm-pack build`, then
`npx tsc --noEmit`:

```text
main.ts(139,16): error TS2551: Property 'labelCount' does not exist on
                 type 'Card'. Did you mean 'labelsOnIt'?
main.ts(141,38): error TS2551: Property 'labelCount' does not exist on
                 type 'Card'. Did you mean 'labelsOnIt'?
```

Reverted in the same sitting.

## Step 9: the measurement that was replaced, and why it is better

Loro's share was to be the difference between two builds of
`keepclone-wasm`, this commit and `a2fbb59`. The disk had no room for the
second target directory. Instead the wasm **name section** was parsed and
every function body attributed to the crate that wrote it, which is a
direct reading rather than a subtraction — and it answers F103's open
question outright: `keepclone_wasm.wasm` holds **zero** Loro symbols. The
plan's fallback ("say the delta could not be isolated") was not needed;
the delta is isolated, just not the way the plan expected.

The round-trip numbers were taken on a machine running other agents'
builds. Ranges across five runs are in the note for that reason; the
medians are stable enough for the verdicts, which turn on factors of 30,
not on 20 %.

## Deviations from the plan, all deliberate

```yaml
runner:      written as the plan says — check/run.mjs in node, both
             browsers, headers parsed from frontend/nginx.conf. A python
             runner was written first and deleted; it proved the page
             before the runner existed, and the plan's shape shipped
tests:       the plan does not ask for Rust tests in the spike. Five were
             added anyway (+1 ignored timing): the browser's turnaround
             is 90 s a build, and the open-note finding took ten seconds
             to isolate natively after an hour through the page
keystroke:   measured twice, with a view open and with none, in both the
             browser and natively. Not in the plan; it is what separates
             the projection loop from the core's own write, and the
             answer differs between the two targets
Loro share:  see step 9
```

## Done gate

```text
cd core && cargo fmt --check                            clean
cd core && cargo clippy --all-targets -- -D warnings    clean
cd core && cargo test      550 passed, 0 failed, 27 ignored, 60 suites
cd core && cargo clippy --target wasm32-unknown-unknown \
    -p keepclone-worker-spike -- -D warnings            clean
cd core && wasm-pack build spike/worker --release --target web    ok
cd core/spike/worker/page && npx tsc --noEmit           no errors
node core/spike/worker/check/run.mjs --browser firefox   exit 0
node core/spike/worker/check/run.mjs --browser chromium  exit 0
cairn adr check                                         no findings
cairn arch check                                        10 findings
```

`cargo test` is the baseline's 545 plus the spike's five, and the ignored
count is 26 plus the spike's one by-hand timing. No test that passed
before fails now. `arch check` is the baseline's count, and the new trap
on `bindings.md` is registered — `cairn context
core/bindings/wasm/src/lib.rs` prints it.

Clippy needed one `#[allow]`, on `CoreEvent`: `enum_variant_names` fires
on the shared `Changed` suffix, which is the vocabulary the page reads
off the wire and `CoreEventKind`'s names in `api.rs` unaltered. Renaming
them to satisfy the lint would have broken the comparison the file exists
to make.

## The branch, and what is committed

Nothing is committed. `50-result.md` carries the proposed message for the
returning commit; the spike, the `Account` patch and the whole worktree
are left uncommitted for the maintainer, as `instructions.md` has it —
the agent proposes, never commits.
