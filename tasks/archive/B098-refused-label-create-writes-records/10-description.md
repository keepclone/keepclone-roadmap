# Write nothing when a new label's name is already taken

# Abstract

Cancelled at filing: the problem does not exist.

# Context

`B076`'s preparation noted that a refused `CreateLabel` "may still write
both records unchanged (unverified)":
`core/crates/keepclone-core/src/account/labels.rs:65-80` calls
`write_records` for the settings and labels records even when
`Labels::create` answers `None` (the name is taken).

Checked on 2026-09-23 at `cfd1ad4`: `write_records` goes through
`merge_edit` (`core/crates/keepclone-sync/src/engine.rs:940-980`), which
returns `Ok(false)` without saving the row when the edit's delta applies
nothing. A create that changed nothing therefore stores nothing and
makes nothing due to push.

# Goal

None; cancelled.

# Acceptance Criteria

None.

# Evidence

- `account/labels.rs:65-80`; `keepclone-sync/src/engine.rs:969-977`
