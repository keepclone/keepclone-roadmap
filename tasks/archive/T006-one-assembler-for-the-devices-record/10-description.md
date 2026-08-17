# One assembler for the devices record

# Deprecated

Absorbed by `T015` on 2026-08-10. The duplication is not deduplicated — it
stops existing. Under
[ADR-0023](../../../adr/0023-records-route-to-their-domain.md) the domain
assembles its own record, so `SnapshotQueue._assembleDevices` is deleted
along with the other four assemblers rather than pointed at
`DeviceNameRepository`.

Note the direction this task asked for: "the repository is injected rather
than reached for" would have had `SnapshotQueue` importing a feature
repository, which is the arrow that decision removes. The acceptance
criterion worth keeping — the pushed devices payload is unchanged — is
carried into `T015`.

# Abstract

The devices snapshot is built twice

# Context

SnapshotQueue._assembleDevices and DeviceNameRepository.snapshot are the
same eight lines - select deviceNames, map to DeviceNameEntry, wrap in
DevicesSnapshot. A column added to device_names has to be threaded through
both, and updating only one gives a merge that quietly drops a field. Labels
do not have this problem: _assembleLabels is the only assembler and
applyRemote merges from index().

# Goal

Delete _assembleDevices and call the repository.

# Acceptance Criteria

- Only DeviceNameRepository assembles the devices snapshot.
- The repository is injected rather than reached for.
- A test proves the pushed devices payload is unchanged.

# Evidence

- architecture-and-drift-review.md D1
- snapshot_queue.dart:191-202
- device_name_repository.dart:47-56
