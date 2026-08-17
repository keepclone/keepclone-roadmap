# Execution Prompt

Migrated from the legacy roadmap. Read `10-description.md` first: this
prompt assumes its context and evidence and does not repeat them.

---

Add a size cap to SnapshotDto.contentJson in backend sync/dto/SyncDtos.kt,
mirroring the @Size on StoreKeyMaterialRequest.materialJson and the
reasoning in its comment. Use 1 MiB unless you can argue a better number -
ADR-0011 reasons about ~43 KB for a note at Keep's ~20k character limit, so
this refuses nothing legitimate. Return a clear 400, test just-under and
just-over, and document the ceiling in backend/doc/architecture.md and
ADR-0012. Run `./gradlew test`.
