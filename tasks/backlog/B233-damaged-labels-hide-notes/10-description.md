# Keep a damaged labels record from hiding every note on the phone

# Abstract

If the account's labels stored on a phone are damaged so they cannot be
read, the notes list shows "Your notes could not be read. Try again."
and never draws, no note opens, and every sync fails; Try again never
cures it. The person loses access to every note on that phone until its
data is cleared, which also loses whatever had not synced yet.

# Context

Found while preparing `B186` (its plan's "Open to veto", row 10): the
labels and device-names records fail the way the settings record does,
and B186 leaves them out of its scope.

Read at cac8f57f, not run. Every reader decodes the stored document
with `MapRecord::from_local(...)?`, so bytes that will not decode are an
error, never an empty record:

```yaml
the labels record:
  core/crates/keepclone-core/src/account/labels.rs:325 labels_view,
    through map_or_empty and the engine's read_map:
    application.rs:411, 826   every view's projection resolves label
                              names: the list cannot be read
    application/editor.rs:289 a note does not open in the editor
    application/labels.rs     the drawer's labels ("Your labels could
                              not be read")
  core/crates/keepclone-sync/src/account_records.rs:231 keep_labels,
    pass step 6: every pass is refused
the devices record:
  core/crates/keepclone-core/src/account/labels.rs:268 device_names,
    for the devices screen only (account/devices.rs:80); the pass
    decodes it only to merge a record the settings do not point at
    (account_records.rs merge_into)
the shell:
  mobile/lib/notes/list/notes_list_screen.dart:990-997
    "Your notes could not be read. Try again."
```

So a damaged labels record hides every note, stops the editor and stops
sync; a damaged devices record breaks the devices screen and, rarely, a
pass.

**Why it does not heal.** As for B186: a pulled row that cannot be
applied is held (ADR-0024), so the stored document is one this device
wrote or merged, and every pull and every write merges into it.

**Depends on B186** because the fix is expected to reuse its shape:
reads answer as for an absent record, nothing writes over the damaged
bytes, and the next pass that reaches the server replaces the document
with every row the account holds, through the existing fetch. If B186's
shape changes at review, this task's changes with it.

**Placement.** Filed with no milestone, as the findings rule asks. The
filer proposes v2.1, beside B186: the phone stays stuck for good, with
every note out of reach, which is that milestone's "nothing stuck for
good".

## Open questions

- **What the list shows meanwhile.** An absent labels record means no
  label chips, an empty drawer and an empty label view until the
  replacement arrives. Whether that is acceptable for an offline phone,
  or the notes' label ids should show some other way, is not settled.
- **Whether the devices record belongs here** or is left as it is: it
  breaks one screen, not the list.
- **How a labels record found through the settings' pointer is fetched
  again** when the settings record itself is the one owed a fetch
  (both damaged at once).

# Goal

A labels or devices record this device cannot decode costs the device
those labels or names until the next sync that reaches the server, never
its notes, its edits or its sync.

# Acceptance Criteria

- With the stored labels document unreadable, the list draws every
  note, a note opens in the editor and can be edited, and the next pass
  ends `Completed`.
- While it is unreadable, nothing on this device writes over it.
- The next pass that reaches the server replaces it with what the
  account holds, so the labels read again on this device.
- The devices record behaves the same, or the description says why it
  is left.
- `core/doc/architecture/sync.md` and
  `doc/architecture/account-records.md` say what an unreadable labels or
  devices record reads as and how it is replaced.

# Evidence

- The readers above, at cac8f57f
- `B186`'s `30-plan.md`, "Open to veto" row 10, and its Analysis
