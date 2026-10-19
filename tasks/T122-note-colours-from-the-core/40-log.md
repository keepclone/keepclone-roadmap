# Log — T122

## 2026-10-19, preparation under the v2.1 lead

- Today's control fill is not an 8-bit colour. Flutter 3.41's
  `Color.alphaBlend` returns unrounded doubles, and `_reads` measures
  that unrounded blend, while every fill goes through
  `HSLColor.toColor` and is rounded to 8 bits. So the core's port has
  to measure the unrounded blend to pick the same lightness, and the
  control it hands over is rounded; the plan's first risk.
- Measured, not assumed: a Rust port of the readable search, in the
  preparer's scratchpad and not kept, costs 0.88 µs per imported colour
  for both brightnesses (release, x86 host, 32 768 colours). That
  settled V2: the fills travel on every card and note, with no cache.
- `ColorScheme.fromSeed` sets the three deprecated roles too; the app
  reads none, the framework reads `background` in the snackbar and the
  stepper. That is why V4 rests on a parity check.
- T108 was done before this preparation; its rule (which ink a reader
  on a fill takes) is left in the shell under V8, with the guarantee
  written where the fill is.
- 2026-10-19 lead: read the veto table, Boundaries and Definition of done; no override. V1 to V3 carry RFC025 e's answer (the colour rules and the fixed theme values move into the core). V15: ADR-0038's 'platform glue … the theme' is read as the theme's tooling and mode, which stay in the shell, so ADR-0038 is not revised; the lead's reading, named for the maintainer at the accept. The P001 r3 and ADR-0033 path edits are RFC025's and the criterion's. V7's small visible change (a selection mixing two unreadable values ticks nothing instead of Default) is noted. Set ready; launches after T112 lands with its T1 to T6 re-checked, and changes the messages, so no other message change runs beside it.
- 2026-10-19 lead: launched in slot agent2 from 3fc379f0 after U023's message change landed. Override of V13, the lead's decision: the emulator is held by F157, so the before/after frames come from a throwaway widget test over the real screens (as T108 and B197 did), byte-identical before and after on every swatch and Default; the device frames through the sheet go in 50-result.md as a step for the next device batch. The board warns the plan predates T112's result: the executor re-checks T1 to T6 against 3fc379f0 first.
