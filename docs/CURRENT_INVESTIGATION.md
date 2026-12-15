# Clonker 10000 — Current Investigation

Last updated: December 15, 2026
Chapter 25 — Embedded Diagnostic Architecture closeout

## 1. Purpose

This is the living engineering checkpoint, not a history.
Read it at the beginning of each development conversation.
Replace superseded material; preserve history in dedicated
reference documents and DEVELOPMENT_HISTORY.md.
Full-document replacement is preferred. Target approximately
150 lines rather than continuously accumulating history.

## 2. Production baseline

- Raspberry Pi Pico 2 W; CircuitPython 11.0.0 alpha.
- Clonker Config v5; one dispatcher and one Dumb Queue.
- Cooperative TCP, TLS, HTTP and WebSocket transports.
- Persistent Roku HTTP and Denon TCP.
- Existing volume pacing and braking policies.
- LG authenticated SSAP and pointer WS/WSS.
- Existing pairing, bounded recovery and adapter retention.
- Structured Flight Recorder and Native Failure Fingerprinter.
- Roku + Denon recipe with LG Picture Cycle.
- FR capture ON, serial rendering OFF, INFO severity.
- USE_SUPERVISOR_RELOAD = True.

Private settings.toml:

```toml
CIRCUITPY_HEAP_START_SIZE = 196608
CIRCUITPY_PYSTACK_SIZE = 8192
```

Dedicated laboratory hardware: clonker-dev, Pico 2 W.

## 3. Chapter 25 disposition

Architectural objectives achieved. All 16 changed application files
have been deployed to production. Extended operational qualification
continues. See DIAGNOSTIC_ARCHITECTURE.md for detailed results.

- 115 permanent message IDs; 114 structured application call sites.
- Fixed positional parameters, static templates, deferred rendering.
- 64 preallocated events, eight parameters and 160 text bytes per event.
- Millisecond diagnostic timestamps; high-precision operational clocks retained.
- Permanent raw logging compatibility for existing laboratory scripts.
- Sole message reference: firmware/clonker/system/diagnostic_catalog.py.
- No separate generated message reference or generator.

D2B.1 and D3 passed on clonker-dev. Integer-only structured capture
showed no additional detectable transient allocation above baseline;
mixed capture reduced measured allocation by approximately 83.5 percent
relative to equivalent current raw logging. Fragmentation, native TLS
memory availability and total resident savings remain unmeasured.

### Comparative GH23A v9 qualification

| Architecture | Profile | FR | Serial | Pictures | Roku | Result |
| --- | --- | --- | --- | ---: | ---: | --- |
| Before | F8/F10/F8 | OFF | Mixed | 540 | 360 | PASS |
| After | F9 #1 | ON | OFF | 180 | 120 | PASS |
| After | F9 #2 | ON | OFF | 180 | 120 | PASS |
| After | F #1 | ON | ON | 180 | 120 | PASS |

All three post-migration runs completed without failures or recovery
attempts. Retirement free heap: 180768 / 180768 / 179488 bytes.
Earlier F and F9 runs reproduced GH23A; F also passed on occasion.
An additional F repeat was deferred in favor of production testing.

Production snapshot acceptance passed: 213 total events, 64 retained,
149 overwritten, zero dropped or truncated parameters. Chronological
rendering, persistence, retrieval and numerical fingerprints verified.

## 4. Outstanding failure investigations

Keep the three fingerprints distinct:

- Original Gremlin: approximately ten-second native TCP send
  ETIMEDOUT, observed in production, not reproduced in the lab.
- GH22C: immediate execution-context-sensitive native TLS EINVAL.
  PYSTACK comparison 2048 FAIL / 4096 PASS / 2048 FAIL.
  Production retains 8192 bytes for its demonstrated benefit.
- GH23A: pointer WSS tls_wrap MemoryError, sometimes naturally
  recoverable in the lab, still present in production after Chapter 25.

Latest confirmed production GH23A: 47 ms, 108064 bytes free heap,
Wi-Fi connected, RSSI -62 dBm, raw socket writable, poll flags 4,
9821 ms remaining. Quick Settings opened; pointer DOWN failed.
No classic Gremlin or Clonker deadline expiration recorded.

### Persistent production state

Operator reconfirmed on the new production code base:

- Repeated Den Picture Cycles abandon at the top of Quick Settings.
- Supervisor reload can fail to recover the condition.
- Physical DFRobot power cycling usually restores operation.
- Sunroom WS Picture Cycle remains consistently reliable.

Individual GH23A failures have been reproduced standalone, but not
this predictable persistent production state. Identical fingerprints
across successive post-reload attempts have not been established.
Production includes active Denon TCP traffic, unlike the recent
comparative workload; causality is unproven.

Earlier CP 10.3.1 native source investigation identified different
reset cleanup paths and incomplete CYW43 reset behavior. Operator
recalls microcontroller.reset() also failing to recover. Requalify
native reset paths against CP 11 before drawing new conclusions.
Python heap fragmentation alone is a less satisfactory explanation
for persistence across reload; retained native state remains a hypothesis.

No common root cause has been established. FR143 demonstrated successful
WSS reestablishment between characteristic original Gremlin failures.

## 5. Immediate priorities and deferred work

Continue normal production use with the deployed diagnostic architecture.
Capture FR evidence before reboot where practical. Record repeat and
post-reload outcomes, room activity, idle intervals and power-cycle recovery.
Preserve existing transport and recovery policies; no new automatic recovery
or reboot-method changes are authorized.

### Chapter 26 — Immediate laboratory direction

Resume the GH23A v9 adapter isolation investigation
using the completed Chapter 25 diagnostic architecture.

The immediate objective is to substitute active Denon
persistent TCP command traffic for Roku persistent HTTP
traffic in an otherwise comparable F-profile workload.

Preserve existing F and F9 profiles as experimental
controls. Provisionally designate the new profile F11.

Inspect the existing Denon command routing, connection
ownership, receive maintenance and retention policies
before implementing the new laboratory profile.

Proposed trial:

- Five Den WSS Picture Cycles.
- Four alternating Denon volume commands.
- One additional Den WSS Picture Cycle.
- Existing 1.25-second gap.
- Existing bounded follow-up policy.
- Flight Recorder ON, serial rendering OFF.

Progressively qualify the workload:

| Trials | Pictures | Denon commands | Total |
| --- | ---: | ---: | ---: |
| 1 | 6 | 4 | 10 |
| 3 | 18 | 12 | 30 |
| 10 | 60 | 40 | 100 |
| 30 | 180 | 120 | 300 |

Review each result before increasing the workload.

Account for the removal of cross-room transitions
when substituting Denon activity for Sunroom Roku.

Preserve actual production adapter behavior.
Do not introduce unrelated optimizations.

The Chapter 25 diagnostic architecture substantially
reduces measured transient allocation churn and
eliminates rolling retention of dynamically allocated
descriptive message strings.

These improvements are expected to reduce Python
heap fragmentation pressure, although fragmentation
and contiguous allocation availability have not
been directly quantified.

Retain this improved diagnostic architecture as
the experimental baseline.

Distinguish individual GH23A reproduction from
reproduction of the persistent production failure
state that survives supervisor reload.

No production firmware changes are authorized
by this initial laboratory investigation.

Deferred investigations:

- CP 11 native reset paths, CYW43, lwIP, sockets and mbedTLS resources.
- Native C stack, allocator capacity, fragmentation and PYSTACK utilization.
- Dispatcher and Dumb Queue allocation optimization.
- Diagnostic housekeeping: nonems, sampled lowest_free, clock-origin offset.
- UTC synchronization, tick rollover, snapshot rotation and extended stability.
- No platform migration currently authorized; Web Workflow investigation closed.
- Preserve GH22B, GH22C and GH23A v9 laboratory baselines.

## 6. Development workflow

Authoritative repository: https://github.com/djacobson/clonker-10000

Consult current source before proposing edits. Read the embedded
checkpoints in firmware/tests/test_adapter_isolation.py.
Provide exact line numbers and descending-order edits for small
changes; complete downloadable replacements for substantial changes.
Syntax-check executable replacements. User edits and pushes;
verify each push before proceeding. Use PuTTY for laboratory REPL.
Keep implementation checkpoints coherent and testable.
Update this document before changing chapters.

## 7. References

- DIAGNOSTIC_ARCHITECTURE.md
- DEVELOPMENT_HISTORY.md
- TCP_GREMLIN_INVESTIGATION.md
- PYTHON_EXECUTION_CONTEXT_INVESTIGATION.md
- CIRCUITPYTHON_PLATFORM_TUNING.md
- DEVELOPMENT.md
- FIRMWARE_NETWORK.md
- DEVICE_ADAPTER_DESIGN.md
- ../firmware/tests/TRANSPORT_FAILURE_LAB.md
- ../firmware/tests/test_adapter_isolation.py

**One Monster. One Dumb Queue. Record now. Render later.**
