# Clonker 10000 — Current Investigation

Last updated: December 15, 2026
Chapter 26 — Automated Gremlin reproduction checkpoint

## 1. Purpose

Living engineering checkpoint, not a history.
Read at the beginning of each development conversation.
Replace superseded material; preserve detailed evidence
in the dedicated investigation and history documents.

## 2. Production baseline

- Raspberry Pi Pico 2 W; CircuitPython 11.0.0 alpha.
- CircuitPython build dated December 8, 2026.
- Clonker Config v5.
- One dispatcher and one preallocated 16-slot Dumb Queue.
- Cooperative TCP, TLS, HTTP and WebSocket transports.
- Persistent Roku HTTP and Denon TCP.
- Existing volume pacing and braking policies.
- LG authenticated SSAP and pointer WS/WSS.
- Existing pairing, bounded recovery and adapter retention.
- Structured Flight Recorder and Native Failure Fingerprinter.
- Optimized OLED rendering with permanent workspaces.
- Roku + Denon recipe with LG Picture Cycle.
- FR capture ON, serial rendering OFF, INFO severity.
- USE_SUPERVISOR_RELOAD = True.

Private settings.toml:

    CIRCUITPY_HEAP_START_SIZE = 196608
    CIRCUITPY_PYSTACK_SIZE = 8192

Dedicated laboratory hardware: clonker-dev, Pico 2 W.

## 3. Architectural disposition

Chapter 25 structured diagnostics remain deployed.

Measured mixed diagnostic allocation reduction:
approximately 83.5 percent.

Chapter 26 preallocated Dumb Queue:
DQ1-DQ16 PASS; F11.1-PQ PASS.

Chapter 26 OLED optimization:
identical simulated display output; approximately
66 percent lower sampled heap drawdown and
27 percent lower benchmark elapsed time.

Both Chapter 26 improvements are deployed to production.

Retain all three independently qualified improvements.

Neither GH23A nor the classic TCP stall is eliminated.

Heap fragmentation and native contiguous allocation
availability have not been directly quantified.

## 4. Outstanding failure signatures

Keep these fingerprints distinct:

- GH22C: execution-context-sensitive native TLS EINVAL.
  Mitigated through increased PYSTACK.
- GH23A: pointer WSS tls_wrap MemoryError.
- Classic Gremlin: approximately ten-second native
  TCP send stall, with subsequent transmission failure.

The classic stall may return the complete requested
byte count before an exception is reported elsewhere.

Do not equate a Clonker-generated deadline exception
with a native send exception.

No common root cause has been established.

## 5. Chapter 26 laboratory breakthrough

F11 Denon isolation passed 140 operations:
84 Picture Cycles and 56 Denon commands.

The investigation then introduced the Full Application
Driver (FAD), executing the actual production scheduler
with virtual GPIO and I2C interfaces.

Production physical-control processing, OLED rendering,
configuration, dispatch, adapters and networking remain
active.

Files:

    firmware/tests/system/test_app_driver.py
    firmware/tests/system/app_driver_hardware.py

Progressive G0/G1A/G1B/G1C qualification established
the full-application testing environment.

G1C successfully advanced the physical Den TV
picture mode through virtual physical controls.

G1D reproduces a mixed production-derived workload.

## 6. Frozen G1D reference reproduction

Standard PuTTY REPL invocation:

    import tests.system.test_app_driver as fad
    fad.run("G1D", seconds=90)

Use a fresh interpreter for every run.
Record physical power cycle versus REPL reload.
Dismiss Den LG settings menus before each invocation.

G1D includes a 40-second initial idle period,
eight Roku DOWN taps, Custom Action encoder activity,
one Roku HOME tap, final Picture Cycle selection
and one Custom Action button press.

Expected: 76 GPIO transitions, ten accepted physical
dispatches, nine successful Roku requests.

No Denon command activity or room transitions.

Original five Den Custom Actions required, with
Picture Cycle at zero-based index 4.

Initial results:

| Run | Start | Failure |
| --- | --- | --- |
| 1 | REPL_RELOAD | Classic runtime TCP stall |
| 2 | REPL_RELOAD | Classic runtime TCP stall |
| 3 | STARTUP | GH23A |
| 4 | REPL_RELOAD | Classic runtime TCP stall |
| 5 | STARTUP | GH23A |
| 6 | REPL_RELOAD | Classic upgrade TCP stall |

All six Picture Cycles failed.

Classic runtime: step 4, ENTER, approximately
9997.7 ms native send, 59/59 bytes returned,
Clonker post-I/O deadline exception.

Classic upgrade: step 2, DOWN, 9997.804 ms
native send, 151/151 bytes returned,
native receive error, Clonker deadline False.

GH23A: pointer tls_wrap MemoryError, 48 ms,
92288 bytes free heap in both cold-start runs.

The original classic TCP stall is now reproducible
in an automated full-application laboratory.

This is not yet a minimum standalone platform reproducer.

## 7. Interpretation

All four REPL-reload runs reproduced classic TCP stalls.
Both physical power-cycle runs reproduced GH23A.

The correlation is observational and based on six runs.

Power cycling did not restore successful G1D operation,
despite often restoring normal production operation.

The precise native TCP stall location is not invariant.

GH23A as a precursor to the Gremlin is a hypothesis,
not an established causal relationship.

Python allocation history and retained native networking
state remain plausible explanatory variables.

Physical GPIO and physical I2C activity are not required
for the G1D failures. Production processing of virtual
hardware remains active.

## 8. Immediate next investigation

Freeze G1D. Do not change its workload or timing.

Introduce G2-series subtraction scenarios.

Remove one experimental component at a time while
preserving the reference timing where practical.

Candidate variables:

- Initial idle interval.
- Custom Action encoder activity.
- Roku navigation activity.
- Roku HOME activity.
- OLED rendering and bus activity.
- Nonessential scheduler services.

Retest unchanged G1D as a reproduction control.

Evaluate promising results under both physical
power-cycle and REPL-reload conditions.

Classify GH23A and classic TCP stalls separately.

Do not treat application FAIL alone as reproduction.

No production transport, reset or automatic recovery
policy changes are currently authorized.

## 9. Deferred investigations

- CP 11 native reset-path requalification.
- CYW43, lwIP, socket and mbedTLS resource ownership.
- Native allocator capacity and contiguous allocations.
- Native C stack and PYSTACK utilization.
- Diagnostic clock origins and sampled lowest_free.
- UTC synchronization and snapshot housekeeping.
- Preserve earlier GH22B, GH22C and GH23A v9 baselines.
- No platform migration currently authorized.

## 10. Development workflow

Authoritative repository:
https://github.com/djacobson/clonker-10000

Inspect current source before proposing edits.
Provide exact line numbers and descending-order edits
for small changes; complete replacements for large ones.
Syntax-check executable replacements.
User edits and pushes; verify each push.
Use PuTTY for laboratory REPL.
Update this checkpoint before changing chapters.

## 11. References

- DIAGNOSTIC_ARCHITECTURE.md
- DEVELOPMENT_HISTORY.md
- TCP_GREMLIN_INVESTIGATION.md
- PYTHON_EXECUTION_CONTEXT_INVESTIGATION.md
- CIRCUITPYTHON_PLATFORM_TUNING.md
- DEVELOPMENT.md
- FIRMWARE_NETWORK.md
- ../firmware/tests/TRANSPORT_FAILURE_LAB.md (Section 27)
- ../firmware/tests/test_adapter_isolation.py
- ../firmware/tests/system/test_app_driver.py

**Preserve the Monster. Isolate the Gremlin.**
