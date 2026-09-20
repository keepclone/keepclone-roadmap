# Plan

> **This task is executed in an isolated git worktree that does not sit
> beside the store.** `.cairn/roady.yml` says `store: ../roadmap`, which
> resolves from a checkout beside the store and from none that is not.
> So every read runs as `roady task path F107 --roadmap
> {keepclone}/roadmap`, and the status-writing commands
> (`task start`, `task review`, `task accept`) are run by the lead from
> the checkout that does sit beside it. Do not try them from the
> worktree and do not add an override that does not exist.
>
> **Disk is what limits this machine, not CPU.** Build one
> `core/target`, never a second, and report `du -sh core/target` in
> `50-result.md`.

---

# Analysis

## What the facade has today

```yaml
core/crates/keepclone-core/src/account.rs (591):
  Account<H = NativeHttp, C = SystemClock>: engine, clock, server,
  open_notes. open_with(storage, keyring_json, server, http, clock) is
  how a test hands in a fake server and a clock it sets. bootstrap,
  sync_pass, flush_on_exit, status, settings_get/settings_set,
  close_record, delete_record, close. Native only: the engine sends
  through reqwest
core/crates/keepclone-core/src/account/notes.rs (345):
  create_note (mints a rank above every note), notes() -> every note
  whole in id order, note(), open_note/close_note/edit_note over a
  document Session, note_anchor/note_resolve, refresh_open_notes after
  a pass, NoteOperation (27 variants, Range<usize> on six)
core/crates/keepclone-core/src/account/labels.rs (285):
  labels() -> BTreeMap<id, LabelEntry>, resolve_label(id) -> the end of
  the alias chain, create/rename/trash/restore/purge, device names,
  fork notices
core/crates/keepclone-core/src/lib.rs (88):
  the whole surface, with mod account and its re-exports behind
  cfg(not(wasm32))
```

`Account`'s fields are private to the `account` module, so a sibling
module cannot reach the engine. **Every write the list needs goes
through a public method on `Account`**, which is where the note commands
belong anyway — `account/notes.rs` is the facade's notes file.

## What the document crate gives, and the one thing it does not

`keepclone_document::Note` is `{ title, meta: BTreeMap<MetaKey,
MetaValue>, labels: BTreeSet<String>, attachments: Vec<AttachmentRef>,
lines: Vec<Line>, updated_at: Option<i64> }`; `Line` is `{ text:
RichText, heading, checked, key, parent, rank }` and `RichText` is spans
of `{ text, marks }`. `MetaKey` covers `Pinned, Archived, Colour, Rank,
TrashedAt, CreatedAt, ShowCheckboxes, ForkedFrom, CopyCause`.
`editor::{set_meta, add_label, remove_label}` apply to a `Document`
without a `Session`, which is how `purge_label` already edits closed
notes.

**There is no way to clear a meta register.** `Document::set_meta` only
inserts; nothing removes. `ADR-0013` says restoring "clears the stamp",
and `SetColour(None)` is the same shape. So this task adds
`Document::remove_meta`, its Loro implementation (`meta_map().delete`,
beside the existing `remove_label`'s `sets::remove`) and
`editor::clear_meta`. That is a change in the `document` slice and it is
in scope — named in Boundaries, and nothing else there moves.

**Nothing in the document crate derives serde.** The application API
therefore declares its own plain types with `Serialize, Deserialize`
and converts at the boundary; `serde` is already a dependency of
`keepclone-core` for both targets, so no manifest changes.

## What the spikes settled, and where they were wrong

`U008`'s `api.rs` and `U010`'s `messages.rs` are on the branches
`doc/U008-bridge-proof-one-slice-through-the-core` and
`doc/U010-worker-twin-of-the-bridge-proof`; read them with `git show
<branch>:core/spike/…`. They are the reference shape and they are
throwaway — nothing is copied wholesale.

```yaml
take as written:
  one Command enum, serde(tag = "type", rename_all = "camelCase") with
  rename_all_fields; one Reply with Refused { failure }; one CoreEvent;
  Origin::Local { command_id } | Origin::Remote; u32 offsets; the
  envelope id as the reply address (the binding's, not this task's)
correct:
  preview: String            -> the runs a card is measured from
  label_count: u32           -> the label names, measured by width
  no attachments on the card -> the grid plan's inputs
  sort_key's third element is always empty, so the id tiebreak the
    comment claims is never applied — in both spikes
  moved_range diffs ids only, so an edit that changes a card's preview
    without moving it raises nothing and the list goes stale
```

`moved_range` itself is right and is kept, generalised over the element
type:

```rust
/// The first index that differs and the last, or `None` when the view
/// answers what it last answered.
fn moved_range<T: PartialEq>(before: &[T], after: &[T]) -> Option<(u32, u32)>
```

It is a positional scan, so an insertion at the head reports the whole
tail as moved. That is accepted and `U010` pinned it; it is the shape of
the claim, not a defect to fix here.

## The list this replaces, read as the specification

From `frontend/lib/notes/presentation/notes_list/` and
`frontend/lib/notes/data/note_repository.dart`:

```yaml
every order is prefixed by pinned first ("pinning overrides the
ordering, it does not participate in it"), then:
  manual        rank asc, id asc          direction is not offered
  last edited   updated_at axis, id asc
  date created  created_at axis, id asc
  title         untitled bucket last, folded title axis,
                updated_at desc, id asc
  trash         updated_at desc, id asc   no pinned section
the axis is the only term a direction flips; the bucketing term, the
  updated_at tail and the closing id never flip
filters: archived == <bool> AND trashed_at IS NULL; the label view is
  archived == false and is filtered in memory, because a note carries
  raw label ids that may be merge aliases
the pinned section: the screen draws "Pinned" and "Others" as two
  sections over one order, and the card itself says nothing about being
  pinned
the title fold: frontend/lib/core/util/name_order.dart — lower-case,
  ß -> ss, then accents stripped to their base letter (DIN 5007-1), with
  the original as the tie-break so the order is total
the card's height (note_card_metrics.dart), what it reads:
  title (unbounded lines), preview lines/runs/heading/indent,
  shows_checkboxes, ticked_count, truncated, label names (chips are
  measured by name width, ≤3 entries then "and N more"), each
  attachment's is_image/width/height, and whether anything is not a
  picture. It does not read colour, pinned, updated_at or the id
the preview's bounds: list card 10 lines / 3 lines per item / extras
  shown; trash card 3 lines / 1 line per item / no extras
the trash's time: one banner, "Notes in Trash are deleted after N days",
  and deliberately no per-note countdown. The window is the account's
  (7 days by default, 7/14/30 offered); the purge cutoff is
  trashed_at < now - window
```

---

# Implementation Strategy

## Where it lives, and what it owns

A module on `keepclone-core` beside `account/`, not a crate. Both
bindings depend on `keepclone-core` alone and the `application` slice
already owns that crate, so a crate of its own would add a slice
directory, an edge and a manifest to buy nothing. `cairn arch check`
reads the registry's edges, not `.rs` files, so no edge changes;
`core/doc/slices/application/application.md` gains the module in its
file map.

`src/api.rs` is taken — it is the account and auth HTTP endpoints — so
the module is `src/application.rs` with `src/application/` beside it,
and the type a binding owns is `Application`.

```rust
pub struct Application<H: Http, C: Clock + Clone + 'static> {
    account: Account<H, C>,
    views: BTreeMap<String, View>,
    next_view: u64,
}

impl<H: Http, C: Clock + Clone + 'static> Application<H, C> {
    pub fn new(account: Account<H, C>) -> Self;
    /// One command, its answer, and every event it raised. Events are
    /// posted before the answer by whoever owns the sink.
    pub async fn dispatch(
        &mut self,
        command_id: u32,
        command: Command,
    ) -> (Reply, Vec<CoreEvent>);
    /// The account back, for a shell that is closing the database.
    pub fn into_account(self) -> Account<H, C>;
}
```

**`dispatch` is `async` and returns the events with the reply.** It is
async because `SyncPass` is, and `Origin::Remote` can only be raised by
the owner that runs the pass; the `Http` port carries no `Send` bound,
so a `!Send` future satisfies it (U010 confirmed this against a browser
future). No executor is linked in: the tests drive it with the
hand-rolled `block_on` the facade's tests already use, `F110`'s actor
thread `block_on`s it on a current-thread tokio runtime, and a worker
`spawn_local`s it.

**What this task does not own.** The thread, the mailbox, the reply
channel, the `StreamSink` and the tokio runtime are `F110`'s on the
phone and `F099`'s in the browser; `U010` showed each of the four is
answered by the worker itself. This task owns the single owner of the
`Account`, the command vocabulary, the projection and the events —
everything testable with `cargo test` and nothing that needs a thread.
`Command::Start` therefore does the half that is the core's: it drops
every open view, because the shell that restarted knows none of their
ids. Re-subscribing the sink is the binding's half.

## Two halves, one of them free of `cfg`

```text
src/application/messages.rs   plain serde data. No cfg, no dependency on
                              keepclone-document, so it compiles for
                              wasm32 and the wasm clippy line covers it
src/application.rs            Application, dispatch — cfg'd native like
src/application/*.rs          Account is, until F099 lands a browser
                              Clock and a fetch adapter
```

This is what makes the wasm criterion mean something rather than pass
vacuously. The conversions (`Note` → `Card`, `Heading` → the API's
`Heading`) live in the native half.

## The vocabulary

```rust
// every sum type: #[serde(tag = "type", rename_all = "camelCase")]
//                 #[serde(rename_all_fields = "camelCase")]
// Failure and the sorts' fields likewise; structs rename_all camelCase.

pub enum Command {
    Start,
    OpenView { sort: ViewSort, filter: ViewFilter },
    CloseView { view_id: String },
    ViewCount { view_id: String },
    ViewWindow { view_id: String, offset: u32, count: u32 },
    CreateNote,
    SetPinned { note_id: String, pinned: bool },
    SetArchived { note_id: String, archived: bool },
    SetColour { note_id: String, colour: Option<String> },
    AddLabel { note_id: String, label_id: String },
    RemoveLabel { note_id: String, label_id: String },
    Trash { note_id: String },
    Restore { note_id: String },
    DeleteForever { note_id: String },
    MoveNote {
        note_id: String,
        previous_note_id: Option<String>,
        next_note_id: Option<String>,
    },
    SyncPass,
    TrashWindow,
}

pub enum Reply {
    Started,
    ViewOpened { view_id: String },
    ViewClosed,
    Counted { count: u32, pinned_count: u32 },
    Window { cards: Vec<Card> },
    NoteCreated { note_id: String },
    Done,
    PassFinished { outcome: PassOutcome },
    TrashWindow { days: u32 },
    Refused { failure: Failure },
}

pub enum Failure {
    NoSuchView { view_id: String },
    NoSuchNote { note_id: String },
    Offline,
    ServerUnavailable { status: u16 },
    UpgradeRequired { min_api_version: u32 },
    SignedOut,
    AccountFull,
    /// A record this device stored would not read or write. Not a state
    /// a shell branches on — a defect, and a message is what a bug
    /// report needs.
    Internal { message: String },
}

pub enum CoreEvent {
    ViewChanged { view_id: String, from: u32, to: u32, origin: Origin },
    NoteChanged { note_id: String, origin: Origin },
    StatusChanged,
}

pub enum Origin { Local { command_id: u32 }, Remote }

pub enum ViewSort {
    Manual,
    LastEdited { oldest_first: bool },
    DateCreated { oldest_first: bool },
    Title { z_to_a: bool },
}

pub enum ViewFilter { Notes, Archive, Label { label_id: String }, Trash }

pub enum PassOutcome {
    Completed, Unreachable, ServerUnavailable { status: u16 },
    UpgradeRequired, SignedOut,
}
```

Why each shape:

```yaml
SetPinned/SetArchived carry the value rather than toggling: two screens
  open on one note must not disagree about what a toggle meant
SetColour(None) clears the register, which is the palette's "Default";
  ADR-0033 keeps whatever hex is there verbatim and this writes none
MoveNote names its neighbours by id, never a rank: the shell never
  holds a rank, and the core computes rank_between(prev, next) from what
  those two notes carry (ADR-0015)
ViewSort carries its own direction, one variant per thing the sheet
  offers, so "manual, descending" — which the Dart list silently ignored
  — cannot be sent at all
Reply::Done answers every command that returns nothing: the envelope id
  already names which command it answered, and a reply per mutating
  command is ten variants carrying nothing
Failure names the states a list can actually meet and stops; the held
  rows, the quarantine and the notices are F109's and arrive as
  variants, which an internally tagged enum takes additively
```

## The card

```rust
pub struct Card {
    pub id: String,
    pub title: String,
    pub preview: CardPreview,
    pub pinned: bool,
    pub colour: Option<String>,
    pub labels: Vec<String>,
    pub shows_checkboxes: bool,
    pub attachments: Vec<CardAttachment>,
}

pub struct CardPreview {
    pub lines: Vec<PreviewLine>,
    pub ticked_count: u32,
    pub truncated: bool,
}

pub struct PreviewLine {
    pub runs: Vec<PreviewRun>,
    pub heading: Heading,
    pub indented: bool,
}

pub struct PreviewRun {
    pub text: String,
    pub bold: bool,
    pub italic: bool,
    pub underline: bool,
}

pub struct CardAttachment {
    pub hash: String,
    pub mime: String,
    pub is_image: bool,
    pub width: Option<u32>,
    pub height: Option<u32>,
}

pub enum Heading { None, One, Two }
```

Every field, and the reason it is there:

```yaml
id             what a tap opens, and what an event names
title          laid out unbounded — a long title makes a tall card, so
               the shell cannot be handed a cut one. Empty is empty; the
               "Untitled note" placeholder is the shell's wording
preview.lines  the checklist plan measures row by row, at a width the
               indent changes, so runs and lines both have to cross
runs           bold/italic/underline change a run's measured width
heading        a heading row is measured at its own size
indented       one indent step off the row's width
ticked_count   adds a "+N checked items" row
truncated      adds an ellipsis row
pinned         the list draws Pinned and Others as two sections
colour         the card's surface (ADR-0033); a hex, verbatim, and an
               unreadable value renders uncoloured in the shell
labels         chips are measured by the name's width, not counted; the
               names are already resolved through the alias chain and
               ordered by the same fold the title sort uses
shows_checkboxes  picks the checklist plan over the one-row text plan
attachments    is_image/width/height are the grid plan's only inputs;
               hash and mime are what fetches and decodes the bytes.
               is_image is the core's answer and not a prefix test a
               shell re-invents — the core owns what counts as a
               drawable picture
```

**What the card does not carry**, and why: the body; `updated_at`, which
nothing on the card draws; anything about the trash's remaining time;
and the marker slot, which composes three account-level facts (a held
row, a copy mark, an account at its limit) that are `F109`'s and are
joined in the shell.

The preview is built at the card, from `Note.lines`, under bounds that
follow the filter — 10 lines and 3 per item everywhere, 3 and 1 and no
extras in the trash — mirroring `NoteCardGeometry.previewBounds` and
`TrashedNoteCard.previewBounds`.

## The projection

```rust
struct View { sort: ViewSort, filter: ViewFilter, cards: Vec<Card> }
```

The view holds the cards it last answered. `ViewCount` is their length
and how many of the leading ones are pinned; `ViewWindow` clones a
range; a reprojection rebuilds them and `moved_range` diffs the two
slices by equality.

**Holding cards rather than ids is the fix for the spikes' stale list.**
Diffing ids answers nothing when another device edits a note the manual
sort does not move, and the shell then draws a preview that is gone.
The cost is a `Vec<Card>` per open view and a rebuild per pass; both are
acceptable for a baseline and neither is acceptable for ten thousand
notes — see Risks.

`pinned_count` exists because a windowed shell cannot find where the
pinned run ends by scanning: which notes are in the Pinned section is
rule state and the core answers it. It is 0 for the trash view, which
has no pinned section.

## Reprojection, coalescing and origin

One private method rebuilds every open view and answers the events:

```text
reproject(origin) -> Vec<CoreEvent>
  for each open view, in id order:
    cards = build(sort, filter)
    if let Some((from, to)) = moved_range(&view.cards, &cards)
        push ViewChanged { view_id, from, to, origin }
    view.cards = cards
```

That is the whole of the back-pressure answer: **one event per open view
per command or pass, never one per record.** A local command passes
`Origin::Local { command_id }`; `SyncPass` passes `Origin::Remote`.

`Command::Start` empties `views` and answers `Reply::Started`; it never
refuses, and a second one raises no event because there is nothing left
to reproject.

## The note commands, open note or not

`edit_note` needs an open session. The list acts on notes that are not
open, and `purge_label` already shows the shape: apply through the open
session when there is one, so undo and anchors stay consistent, and to
the stored document through `editor::` otherwise. Three new public
methods on `Account` carry it, in `account/notes.rs`:

```rust
/// Sets or clears one of the note's registers, through the open
/// session when the note is open and on the stored note otherwise.
pub fn set_note_meta(&mut self, note_id: &str, key: MetaKey,
                     value: Option<MetaValue>) -> Result<(), AccountError>;
pub fn set_note_label(&mut self, note_id: &str, label_id: &str,
                      carried: bool) -> Result<(), AccountError>;
/// Writes a rank between the two notes named, so the note lands
/// between them in the manual order (ADR-0015).
pub fn move_note(&mut self, note_id: &str, previous: Option<&str>,
                 next: Option<&str>) -> Result<(), AccountError>;
```

`DeleteForever` is `Account::delete_record`, which already exists.

**`CreateNote` must not leave the note open, and this is not a detail.**
`Account::create_note` opens a session, because Keep opens the editor on
a new note — and a note that is open is pushed by no pass, which is the
defect `F108` fixes. 2a has no editor and no `CloseNote`, so a note it
created and left open would never reach the second device and the
`origin` test would fail for a reason that has nothing to do with this
task. So `CreateNote` creates and closes, and `F108`'s `OpenNote` is
what an editor calls. Do not fix the seal-on-pass defect here.

The second device in a test types the way `U010`'s fixture did, straight
through its own `Account`: pass, open, edit, **close**, pass. The close
is load-bearing for the same reason.

## The trash window

The window is a setting on the account's settings record, as
`doc/architecture/deletion.md` says; `Account::settings_get` reads it.
The core answers `Reply::TrashWindow { days }`, falling back to the
seven days the shipped default is when the record carries none, and the
`Trash` filter admits a note whose `trashed_at` is inside it. Purging
what has fallen out is not this task's — nothing here deletes on a
timer; the filter simply stops showing it.

## The fold

`name_order.dart`'s rule, ported: lower-case, `ß` → `ss`, accents
stripped to the base letter, and the original as the tie-break so the
order stays total. **No new dependency**: an explicit table of the
Latin-1 Supplement and Latin Extended-A letters, as this repository
already writes its colour pairs as a table rather than a formula, and
because `F106` is editing `core/Cargo.toml` and `Cargo.lock` on another
branch in the same days. The examples in `name_order.dart`'s doc comment
(`Apfel, Ärzte, Öl, Ost, Stramm, Strasse, Straße, Übel, Uhr, Zoo`) are
the test. It is used by the title sort and by the order the card's
labels are handed over in.

## The two-device fixture

`tests/account_sync.rs` already drives two accounts over one
`FakeServer` and one `ManualClock`, with the engine's fake reached by
`#[path]`. The same rig, made reusable, goes in a new file:

```text
core/crates/keepclone-core/tests/support/two_devices.rs
```

It carries its own `ManualClock` and reaches the engine's fake by
`#[path = "../../../keepclone-sync/tests/support/fake_server.rs"]` — the
`fake_server.rs` file and not the `support/mod.rs` beside it, which both
spikes avoided because its `std::pin::pin!` is a macro the frb generator
cannot read. A test declares it with `#[path = "support/two_devices.rs"]
mod two_devices;`, so no existing test file changes and `F108` and
`F109` add one line each.

It hands out `Application`s rather than `Account`s: what a test of this
API needs is the second device typing and a pass on each side, which is
what the acceptance criterion about `origin` is.

---

# Files to Modify

```yaml
new, the API:
  core/crates/keepclone-core/src/application.rs
      Application, dispatch, reproject; native, like Account
  core/crates/keepclone-core/src/application/messages.rs
      the whole vocabulary. No cfg and no document dependency
  core/crates/keepclone-core/src/application/views.rs
      View, the four filters, the four sorts and their tie-breaks,
      moved_range
  core/crates/keepclone-core/src/application/cards.rs
      Note -> Card, the labels resolved and ordered, the attachments
  core/crates/keepclone-core/src/application/preview.rs
      the preview a card is measured from, and its two bound sets
  core/crates/keepclone-core/src/application/name_order.rs
      the fold, and the total order over it
  core/crates/keepclone-core/src/application/notes.rs
      the note commands mapped onto the facade
changed:
  core/crates/keepclone-core/src/lib.rs
      mod application; and the re-exports that are its surface
  core/crates/keepclone-core/src/account/notes.rs
      set_note_meta, set_note_label, move_note — a register or a label
      written through the open session or the stored note
  core/crates/keepclone-document/src/document.rs
      Document::remove_meta
  core/crates/keepclone-document/src/loro/document.rs
      its Loro implementation, beside remove_label
  core/crates/keepclone-document/src/editor/text.rs
  core/crates/keepclone-document/src/editor.rs
      editor::clear_meta and its export
tests:
  core/crates/keepclone-core/tests/application.rs                new
  core/crates/keepclone-core/tests/support/two_devices.rs        new
  core/crates/keepclone-document/tests/document.rs
      a register cleared reads as absent
docs:
  core/doc/architecture/application-api.md                       new
  core/doc/architecture.md                        its row in the index
  core/doc/slices/application/application.md      the module in the map
  core/doc/architecture/document.md               a register may be
                                                  cleared
  doc/adr/0013-deletion-via-tombstone-and-purge.md
  doc/adr/0015-ordering-via-rank-strings.md
      one path added to binds:, because the rule each states now governs
      core code too. No rationale, status or other field changes
```

---

# Task Checklist

Four phases. Each ends compiling, green and formatted, with a handoff
entry in `40-log.md` naming what is done and what the next phase starts
from — so a second executor can pick the task up without reading the
diff. **Do not start a phase before the one before it is green.**

## Phase 1 — the vocabulary and the session

- [x] `messages.rs`: every type above, internally tagged, `serde` derives
      only, no `cfg`, no `keepclone-document` import, no `usize`.
- [x] `Application`, `dispatch`, `into_account`; `Start` drops every open
      view; an unknown view id is `Failure::NoSuchView`.
- [x] `tests/support/two_devices.rs`, the fixture every phase's tests
      arrange through — one device here, the second one used in phase 4.
- [x] `OpenView` / `CloseView` / `ViewCount` / `ViewWindow` over the four
      filters, with `ViewSort::Manual` only, and a `Card` carrying
      everything but its preview.
- [x] The label filter resolves through the alias chain, so a note
      carrying an alias of the chosen label is in the view.
- [x] Claims to pin: a closed view answers nothing and closing it again
      is refused; a window past the end answers what there is rather
      than refusing; the four filters each admit exactly what they
      should and the trash admits nothing a live view shows.
- [x] `cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm`
      is clean, which is what says the vocabulary is not native-only.

## Phase 2 — the card a shell can size

- [x] `preview.rs`: the runs, the headings, the indent, the checklist's
      rows, `ticked_count`, `truncated`, and the two bound sets.
- [x] `name_order.rs`: the fold and the total order, with the doc
      comment's own example list as the test.
- [x] `cards.rs`: labels resolved, ordered and handed over as names;
      attachments as the grid plan's inputs; colour verbatim.
- [x] Claims to pin: every field `note_card_metrics.dart` reads is on
      the card and reachable without the body; a checklist card's rows
      match its lines one for one under the bounds; a trash card is
      built under the tighter bounds; a label that is trashed, purged or
      unknown contributes no chip; a note with no attachment carries an
      empty list rather than an absent field.

## Phase 3 — the sorts and the note commands

- [x] The remaining three sorts, each with the Dart list's tie-breaks,
      the untitled bucket last under `Title`, and the closing note id on
      all four.
- [x] `pinned_count` on `Counted`, 0 in the trash.
- [x] `Document::remove_meta`, its Loro half, `editor::clear_meta` and a
      document-crate test.
- [x] `Account::set_note_meta` / `set_note_label` / `move_note`, each
      applying through the open session when the note is open.
- [x] The eleven note commands, the trash filter over the retention
      window, and `TrashWindow`. `CreateNote` creates and closes.
- [x] Claims to pin: each sort's order is the one the Dart repository
      produces, tie-breaks included, and two notes sharing a timestamp
      order by id; a note with no rank sorts before one that has one;
      restoring clears the stamp rather than dating it, and the note is
      back in the live view; `MoveNote` between two neighbours lands
      between them and a second move of the same note does not need a
      rebalance to land; a trashed note past the window is in no view;
      `DeleteForever` leaves nothing behind for a later pass to pull.

## Phase 4 — the events, two devices, and the pages

- [x] `SyncPass`, `reproject`, `Origin`, and `NoteChanged` declared for
      `F108` to raise.
- [x] Claims to pin: a note created through `CreateNote` reaches the
      second device after a pass on each side, which is what says it was
      not left open; a view answers only the range that moved
      (`a_view_answers_only_the_range_that_moved`); a pull of N notes
      raises one event per open view and not one per record; an edit on
      another device that changes a card's preview without moving it is
      inside the range the event names; a local command's event carries
      the command id it was given and a pass's carries `Remote`; a
      command naming a view closed since the last `Start` is refused.
- [x] Clearing a register converges: one device restores a trashed note
      (clears `trashedAt`) while the other trashes it again (sets it),
      and after a pass on each side both hold the same one of the two,
      whole — the note is in the same view on both. The same for
      `SetColour(None)` against a colour set elsewhere. A note that is
      trashed on one device and live on the other is the failure this
      pins.
- [x] `core/doc/architecture/application-api.md`: the rule, the
      vocabulary, the card and what each field is for, the projection
      and how a range is computed, what `Start` drops, and a `trap:`
      block on the two things that surprise — that a card diff and not
      an id diff is what keeps a list fresh, and that an insertion at
      the head reports the whole tail.
- [x] The index row, the slice page's file map, the document page's
      line, and the two `binds:` additions.
- [x] The whole done gate, then `du -sh core/target` into
      `50-result.md`.

---

# Boundaries

- **`core/bindings/flutter/**` and `core/bindings/wasm/**` are not
  touched, and no generated file is regenerated.** `api.rs` and the
  committed generated halves are `F110`'s and that is serial on purpose;
  a change here would be the merge this project moved a whole unit to
  avoid. The wasm clippy line compiles the binding — it does not edit
  it.
- **`core/Cargo.toml`, `core/Cargo.lock`, `rust-toolchain.toml`,
  `NativeHttp` and `core/bindings/flutter` are `F106`'s** on a parallel
  branch. Add no dependency; `serde` is already there for both targets.
  Whichever task is accepted second rebases, and this one is written so
  that there is nothing to rebase.
- **`frontend/**` is read-only reference.** Not one file under it
  changes — not the sorts, not the metrics, not the trash screen.
  `F117` deletes the tree.
- **The editor session is `F108`'s and the per-keystroke write is
  `T024`'s.** Do not touch `NoteOperation`, `open_note`, `close_note`,
  `edit_note`, `note_anchor`, `note_resolve` or `refresh_open_notes`,
  and do not add `Command::Edit` or `Command::OpenNote`. The fact that
  an open note is pushed by no pass is `F108`'s defect: do not fix it,
  and do not write a test that depends on it staying broken.
- **Sync status, held rows, the quarantine, notices, settings, labels
  and devices as commands are `F109`'s.** Declare `StatusChanged`, raise
  it nowhere, and add no `Command::Status` — a reply shape guessed here
  is one `F109` has to unpick. `NoticeRaised` is not declared at all.
- **In `keepclone-document`, only the meta register's clearing moves**:
  one trait method, its Loro implementation, one `editor` function, its
  export and a test. No other operation, no model change, no change to
  how a line or a rank is written.
- **`Account`'s existing public methods keep their behaviour.**
  `notes()`, `note()`, `labels()`, `resolve_label()`, `sync_pass()`,
  `status()` and the enrolment path are read and called, never reshaped;
  `tests/account_sync.rs`, `tests/facade.rs`, `tests/attachments.rs` and
  the enrolment tests must still pass unedited.
- **`tests/support/mod.rs` is not edited.** The new fixture is a file
  beside it that nothing else declares, so the five test files that say
  `mod support;` compile exactly what they compile today.
- **No `usize` and no `Range` in `messages.rs`**, and nothing in it
  behind a `cfg`.
- **Nothing is committed in the store and no status is set here.** The
  lead runs `roady task ready F107` and the status commands from the
  checkout beside the store.
- One commit on the task branch, `Closes F107` in the footer, proposed
  and never pushed.

---

# Definition of done

Run from the worktree root unless the line says otherwise.

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo clippy --target wasm32-unknown-unknown \
    -p keepclone-wasm -- -D warnings
cd core && cargo test -p keepclone-core --test application
cairn arch check      # ten notices today and no more; no error
```

Mechanical lines, each narrow enough that only this task's change moves
it:

```sh
# the vocabulary is plain and target-free
grep -n "usize\|std::ops::Range\|cfg(" \
    core/crates/keepclone-core/src/application/messages.rs \
    | grep -v "^[0-9]*: *//"          # nothing: comments may say why

# the card is not the spikes' card
grep -n "label_count\|preview: String" \
    core/crates/keepclone-core/src/application/messages.rs   # nothing

# the bridge did not move
git diff --name-only main... -- core/bindings frontend       # nothing

# the manifests F106 owns did not move
git diff --name-only main... -- core/Cargo.toml core/Cargo.lock \
    core/rust-toolchain.toml                                 # nothing

# the API has a page, and the slice registry knows the module
grep -n "application-api" core/doc/architecture.md
grep -n "src/application" core/doc/slices/application/application.md
```

Then, in `50-result.md`: the output of `du -sh core/target`.

The live tests (`--ignored`) are not part of this gate: nothing here
changes the wire, and `F108` and `F109` are the units that run them.

---

# Risks

```yaml
a reprojection decodes every note:
  order_for reads every note whole through Account::notes(), and now
  builds a card for each. With a handful of notes that is what the
  spikes did and it measured fine; with ten thousand it is a pass that
  walks the account. It shows as a sync pass taking visibly longer as
  notes are added. Accepted for the baseline, named on the API's page,
  and a follow-up task is the right place for an index
the fold's coverage:
  the Dart side uses the `diacritic` package's table and this is a hand
  table. A letter outside it sorts by its own code point rather than by
  its base letter. It shows as a name in the wrong place in a sorted
  list; the doc comment's example list is the test that would catch the
  common European cases
clearing a meta register:
  removing a key from a Loro map is new ground for this document. Two
  devices, one clearing and one setting, must land on one of the two
  whole — it is a register, and last writer wins. A convergence test
  over restore-versus-trash is the thing that would show it
the wasm clippy line needs a target and a clang:
  `rustup target add wasm32-unknown-unknown` and a clang that can target
  wasm32 (doc/toolbox.md). If it cannot run here, say so in the log and
  in the result rather than dropping the line from the gate — the
  criterion is what keeps the vocabulary honest
moved_range over-reports:
  an insertion at the head names the whole tail. Accepted and pinned by
  U010; a shell redrawing a window it already has is cheap, and a
  narrower diff is an optimisation with a correctness risk
a list command on an open note is an undo step:
  a register written through the open session goes on that session's
  undo stack, so pinning from the list while an editor holds the note
  open puts the pin one Ctrl-Z away. That is what NoteOperation::SetMeta
  already does and what purge_label already does to labels, so it is
  consistent rather than new; it is named because a reviewer will ask,
  and because the alternative — writing the stored note under a live
  session — loses the write
the trash window's default:
  seven days is the shipped default and the setting may hold 7, 14 or
  30. A missing or unreadable setting must fall back rather than refuse:
  a note hidden by a bad read is a note the user thinks is gone
```
