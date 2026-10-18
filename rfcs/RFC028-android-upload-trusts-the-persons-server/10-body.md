# How the Android upload job reaches a server with a user-installed CA or plain http

# Background

RFC011 d moves picture upload bytes into an Android job the shell owns,
with the core ordering and reading every answer. F155's plan (prepared
2026-10-18) builds that port as messages: `UploadsOrdered` out,
`UploadAnswered` back. The plan's Signal section holds the measurement:
on API 36 a user-installed CA is refused by Android's `HttpURLConnection`
and accepted by the core's client; plain http likewise.

# Discussion

The criterion that decides it: how many trust rules the phone may hold.
If one, h2 (the core's client, over JNI) or h3 (the core's sender for
those people, no background upload for them). If two that must agree,
h1, with the ADR saying so and a test that the declaration follows the
confirmed address.

The lead recommends h1: it keeps d's shape (plain platform code in the
job), and the second rule is a declaration, not code. The cost that
matters is the ADR-0042 revision, which only the maintainer can authorise.

Corrections from the engineering review, which the options above do not
carry: the cleartext allowance cannot follow an address typed after
install; the config is built into the APK, so under h1 it covers the
whole app, and the "follows the address" test in h1's costs cannot be
written. That the platform refuses plain http is the documented default,
not measured here. ADR-0044's redirect rule binds only the core's
client; under h1 the job must refuse redirects itself. h2's cost
"outlives the app's process" contradicts F155's row V6 (the job runs in
the app's process). h3 does not say how the app would tell which servers
use a user-installed CA. An argument the RFC omits and the review adds:
on iOS the system itself sends a background upload, so a second trust
rule on the phone comes either way; h1 keeps the consent and address
rules in the core and has Android's config mirror what the core trusts.

# Reviews

### engineering (agent) 2026-10-18

What was checked, and against what:

```yaml
verified:
  - the core ignores the network security config: ADR-0042 r4 and the
    trap in mobile/doc/architecture/android-build.md (U007, API 36)
  - Android refuses a user-installed CA by default: same measurement
    (HttpURLConnection, API 36); documented default for targetSdk 24+
  - the core reaches plain http with nothing declared: ADR-0042,
    release build on API 36 (F106)
  - the app targets flutter.targetSdkVersion, so the platform's
    cleartext default (refused for targetSdk 28+) applies
  - the JNI already exists: core/bindings/flutter/src/android.rs holds
    one hand-written export (initRustlsVerifier), called once from
    MainActivity
  - the job runs in the app's process: F155 plan V6 (in-memory queue,
    nothing restarts after a kill)
not verified:
  - that HttpURLConnection refuses plain http on this app: no
    measurement is named; it rests on the documented platform default
    (the RFC's "plain http likewise" reads as measured)
  - that a config with system and user anchors makes the platform
    accept exactly what the core accepts: the plan checks it on a
    device only
```

1. **Slices, records and contracts each option changes.**
   - h1: ADR-0042 revised (the core keeps its TLS; the Android job's
     platform requests read a declared config). The trap "verifier
     ignores network_security_config" and the manifest comment that
     says a declaration "would be a claim the core does not honour"
     are rewritten. The trap's fact stays true for the core; only its
     conclusion changes. ADR-0044 is touched too, and the RFC does not
     say so: its redirect rule (no `https://` to `http://`, r4, r5)
     binds the core's client only, and the job's sender carries the
     device token. Once the config allows cleartext, nothing on the
     platform side stops that redirect, so the job must refuse every
     redirect itself. F155's plan does not name it. No wire contract
     changes in any option.
   - h2: no record changes. One more JNI export in `android.rs`, a
     tokio runtime outside the actor, a cancel path across JNI.
   - h3: no record changes; the core's sender stays as a second upload
     path on Android, chosen by the base URL's scheme and by a CA the
     core cannot detect ahead of time (a user CA is only visible as
     a handshake the platform would refuse). That selection rule is
     not specified and is harder than the option says.
2. **Platform-independent rule in the core (h1).** Yes, if the config
   is written as a mirror, not a filter. The rules that are the same
   everywhere stay in the core: whether `http://` may carry a
   credential (ADR-0044) and which address an order goes to. The
   config only lets the platform stack reach what the core already
   chose. This is also what iOS forces: a background `URLSession` is
   run by the OS, so the core's client cannot send there, and iOS
   needs its own declaration (ATS) whatever Android does. So two
   trust rules on the phone are not avoidable across platforms. h2
   saves them on Android only. The RFC omits this, and it is the
   strongest argument for h1.
3. **Where the complexity sits (h1).** In one scope: one XML file,
   one manifest attribute, the sender class. No new dependency, no
   large file, no second name. One overclaim: "allow cleartext for
   the server the person confirmed", and "the config has to follow the
   server address the person entered (ADR-0008 keeps it)". A network
   security config is a resource compiled into the APK. A
   `domain-config` lists hosts at build time, and no public API
   changes it at runtime. The address is typed after install, so the
   allowance cannot follow it. The buildable form is app-wide:
   `cleartextTrafficPermitted="true"` on `base-config`. That is
   acceptable because the core stays the gate (ADR-0044) and the app
   has no other platform HTTP. ADR-0008 does not bear on it. The
   Discussion's "a test that the declaration follows the confirmed
   address" cannot be written.
   h2's costs are also overstated. The job runs in the app's process,
   which already loaded the library and initialised the verifier
   (plan V6), so "outlives the app's process" does not happen. The
   real cost is the plan's: a second JNI export with a cancel path and
   a runtime outside the actor. That is code the repo already has a
   pattern for.
4. **Which test fails if h1 is built wrong.**
   - A missing or wrong anchor list, or a missing cleartext allowance:
     only a device check against a private CA and an `http://` server
     shows it. A host test can parse the XML and assert both anchors
     and the cleartext flag. That is cheap but checks the text only,
     not what the platform does with it.
   - A sender that follows a redirect: a JVM test against a local
     server can catch it, but the JVM's `HttpURLConnection` is not
     Android's, so a device check should confirm it.
   - Under h2, the sender is the core's `reqwest` client, already
     tested on the host; only the JNI wrapper is device-only. h2 wins
     this question, and that is h1's main engineering cost.
   - Drift between the two trust rules. The core accepts only what
     rustls accepts (TLS 1.2 and 1.3, modern suites); the platform
     accepts at least that. A server the core refuses never gets an
     order, because the join fails first. So drift can only run one
     way: the platform refuses what the core accepts. The device
     check covers it. A later narrowing (pinning, system roots only)
     would reach the platform and not the core. That needs one line
     in the rewritten trap.
5. **What to document, and the way back.** The ADR-0042 revision says
   why: the OS sends the background upload, so its stack must reach
   the same servers, and the config mirrors the core, never narrows
   it. The trap keeps the measured fact, and drops its conclusion
   that a config is a false claim. The manifest comment changes the
   same way. ADR-0044 or `doc/security.md` gets one line: the job
   refuses redirects. Going back is small: delete the XML and the
   manifest attribute, restore the trap text, and swap the sender for
   h2's JNI call. The port (`UploadsOrdered`, `UploadAnswered`) is the
   same under both, so nothing in the core is undone.

Verdict: accept h1. The deciding point is question 2: the background
sender is the OS's own on iOS, so a second trust rule is unavoidable on
the phones. h1 keeps the rules that are the same everywhere in the core
and gives the shell only a mirror. Before F155 is executed: the RFC's
per-address cleartext must read "app-wide", and the job must refuse
redirects (ADR-0044).
