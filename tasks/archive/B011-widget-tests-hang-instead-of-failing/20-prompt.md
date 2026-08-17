# Execution Prompt

Read `10-description.md` first.

Set the suite's per-test timeout somewhere that applies to every file, add a
supported way to read a watched query from a widget test, and add a helper
that closes a screen before its world is torn down. Document all three where
the next person looks: `frontend/doc/architecture.md`, under "a few things
that bit us" and in the Testing section. Run `fvm flutter analyze` and
`fvm flutter test`.
