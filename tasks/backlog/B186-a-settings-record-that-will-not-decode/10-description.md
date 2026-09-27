# Keep a settings record that will not decode from stopping every sync pass and every edit

# Abstract

Every sealed edit reads the account's snapshot cadence from the stored
settings record, and a settings document that will not decode fails
that read rather than falling back to the host's cadence; one spoiled
settings row then refuses every sync pass, and by the same read every
edit, with nothing on the device able to replace the row.

# Context

Found in `F126`'s execution, 2026-09-27 (its `50-result.md`, Findings,
4: "A settings record that will not decode refuses every sync pass
(seen while testing: the seal's cadence read fails first). Not the
sweep's; the device cannot sync until the record is replaced"). F126's
own test spoils the settings file through a second connection
(`account::notes` unit tests, "a settings record that will not read
sweeps nothing"); its sweep reads the window through `map()` and
sweeps nothing, but the pass had already been refused before it.

Read at eb105d44:

```yaml
the read:
  core/crates/keepclone-sync/src/engine.rs:1257-1276 cadence_millis
    no settings row, an empty one or a tombstone -> the host's cadence
    otherwise MapRecord::from_local(peer, &record.document)? - a
    document that will not decode is an error, not the default
its callers:
  core/crates/keepclone-sync/src/checked.rs:65,117 Writing::records -
    every checked write of records (a note's text, its meta, a label)
  core/crates/keepclone-sync/src/engine.rs:770, 801 - the writes that
    add or take off a picture
  the pass's seal (F126's observation; the seal's call site not read)
the account's own reads of the same record:
  core/crates/keepclone-core/src/account.rs:224, 246 and account/
  labels.rs, keys.rs - Settings::over(self.settings_record()?), which
  fail the same way for the screens that read a setting
```

**Why it does not heal.** A pulled row that cannot be applied is held
in the quarantine (ADR-0024) and never reaches the stored document, so
the stored document is one this device wrote or merged; a pull merges
into it, which needs it decoded first. Nothing replaces a row the
device cannot read, and the device cannot push a new one either.

**Against Keep.** A Keep install whose settings will not read still
opens and syncs notes; a setting falls back to its default.

## Open questions

- **How a stored settings document stops decoding** outside a test: a
  disk or file fault, a write cut short, a build that wrote a shape an
  older one cannot read after a downgrade. The answer decides whether
  this is a rare fault to survive or a path to close upstream.
- **What the fall-back is.** The default: the cadence read falls back
  to the host's cadence when the settings document will not decode, as
  it does for an absent row, and says so in the log; the settings
  screens show defaults. The alternative is a repair: the record is
  treated as quarantined and the next pull's row replaces it whole.
- **What the person sees today.** Which `Status` and sync-screen words
  a pass refused by this reads as (B142's and B133's cures are the
  editor's, not the pass's) is not read; if it reads as a transient
  failure with a Sync now remedy, the remedy never works.

# Goal

A settings record this device cannot decode costs the device its
settings, never its sync or its edits.

# Acceptance Criteria

- A test through the Application with the settings document spoiled
  (F126's way): a note edit is accepted, sealed on the host's cadence,
  and pushed by the next pass, which ends `Completed`.
- What the settings reads answer in that state is stated and pinned
  by a test (defaults, or the repair decided above).
- The page that describes the cadence (`core/doc/architecture/`) says
  what an unreadable settings record falls back to, and why.
- The `cd core` gates in `CLAUDE.md` are clean.

# Evidence

- `F126`'s `50-result.md`, Findings, 4, 2026-09-27; its round-2 log
  (the sweep's own read of a window that will not read sweeps nothing)
- `core/crates/keepclone-sync/src/engine.rs:1257-1276` and
  `checked.rs:65,117` at eb105d44
- `ADR-0024` — a pulled row that cannot be applied is held, so the
  stored document is never a pulled one that failed
