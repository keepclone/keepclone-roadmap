# Turn R8 on for mobile/'s release build

# Abstract

`mobile/`'s release build ships unshrunk, and the one keep rule that
makes shrinking survive the TLS path has been drafted but never run.

# Context

`F106` stands the tree up with `isMinifyEnabled` off and writes no
`proguard-rules.pro`, deliberately: the baseline is the goal there, and
turning R8 on was filed separately — this task.

What makes it more than a flag:

```yaml
rule:  -keep, includedescriptorclasses class org.rustls.platformverifier.**
why:   the verifier's Kotlin class is reached only from JNI, so R8 sees
       no caller and removes it
cost:  a missing rule is a TLS handshake failure at runtime, not a build
       error — the release build is green and the app cannot reach a
       server
state: U007 drafted the rule and never tested it
```

`ADR-0042` is what makes the failure mode expensive: the core keeps its
own TLS and a person reaches a private server through a CA in the
phone's user trust store, which is exactly the path that goes through
the platform verifier.

## Open questions

- Whether that one rule is enough, or whether `reqwest`/`rustls` pull in
  anything else reached only from JNI or by reflection.
- Whether resource shrinking is turned on in the same pass or left off.

# Goal

`mobile/`'s release build runs with R8 on, and a TLS request through the
core still reaches a server after shrinking.

# Acceptance Criteria

- A release build with `isMinifyEnabled` on succeeds and installs.
- A TLS request through the core succeeds on an emulator against a
  server whose certificate chains to a CA in the **user** trust store
  (`ADR-0042` r4) — the case that exercises the platform verifier.
- `mobile/android/app/proguard-rules.pro` carries the keep rule, with a
  comment saying why R8 cannot see the caller.
- The APK size before and after is recorded where the build chain is
  documented, not only in the task.

# Evidence

- `F106`'s `10-description.md`, "Settled at preparation, 2026-09-21" —
  "R8 stays off", and why
- `U007`'s result — the drafted rule, untested
- `ADR-0042` — the core's own TLS and the user-CA route

## Found by F106

Flutter's Gradle plugin turns R8 on for a release build by default, and
F106 met the failure this task exists to prevent: with R8 on and no keep
rule, `classes.dex` carried no `org.rustls.platformverifier.*`,
`init_with_env` still answered 0, and every handshake failed. `mobile/`
therefore sets `isMinifyEnabled = false` and `isShrinkResources = false`
explicitly, with a trap on `mobile/doc/architecture/android-build.md`.
This task removes those two lines and adds the keep rule; the check that
catches a wrong rule is the user-CA request of ADR-0042 from a release
build, and F106's measurement probe is kept as a patch in F106's task
directory.
