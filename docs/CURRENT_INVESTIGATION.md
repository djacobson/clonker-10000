# Clonker 10000 — Current Investigation

Last updated: December 16, 2026
Chapter 26 — Timing-sensitive TLS failure isolation checkpoint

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

## 7. G2 subtraction results — December 16, 2026

G1D remains the frozen mixed-workload reference.
Three additional G1D runs (7–9) reproduced GH23A,
including both REPL reload and physical power-cycle
conditions.

Cumulative G1D: nine runs, four classic TCP stalls,
five GH23A failures, zero successful Picture Cycles.
The earlier association between REPL reload and
classic TCP stalls is no longer consistent.

| Scenario | Removed activity | Result |
| --- | --- | --- |
| G2A | Ten exploratory Custom Action detents | 2 GH23A |
| G2B | Eight Roku DOWN taps | 1 GH23A |
| G2C | Remaining Roku HOME tap | 2 GH23A |
| G2D | Extended initial idle interval | 2 PASS |

G2C and G2D retain identical production modules,
four final Custom Action detents, one Picture Cycle
dispatch and a 90-second observation window.
Neither performs Roku or Denon commands or room
transitions.

G2C initial selection delay: 50010 ms.
G2D initial selection delay: 2000 ms.

G2C consistently establishes SSAP and transmits
Quick Settings successfully, then encounters pointer
tls_wrap MemoryError. G2D establishes both encrypted
connections and completes the Picture Cycle. Both
connections remain active during the observation
window, with successful WebSocket ping/pong activity.

### Controlled timing comparison

Using the same G2D-capable driver revision:

- G2D run 1: PASS.
- G2C run 2: GH23A.
- G2D run 2: PASS.

G2C run 2 and G2D run 2 reported identical initial
heap measurements:

    Initial free heap: 385872
    Before main:       151632
    Main baseline:     137408

G2C run 2 failed at approximately 60.718 seconds,
with 94688 bytes of free heap and a 48 ms TLS wrap
failure. G2D run 2 completed the Picture Cycle at
approximately 16.794 seconds.

Cumulative G1D/G2 results: 16 runs, 14 failures,
two successes.

## 8. Current interpretation

Roku activity, Denon activity, room transitions
and exploratory Custom Action selection activity
are not necessary to reproduce GH23A.

Physical GPIO and physical I2C activity are not
required. Production processing of virtual hardware
remains active.

Initial idle duration, or accumulated application
execution during that interval, is associated with
the observed GH23A failure condition.

Identical initial free heap does not establish
identical allocation layout or native resource
availability at TLS establishment.

Successful early communication has not yet been
shown to protect subsequent Picture Cycles.
The G2D observation window demonstrates continued
connection viability, not successful establishment
of a second pair of encrypted connections.

The classic TCP stall and GH23A remain distinct.
GH23A as a precursor to the Gremlin is a hypothesis,
not an established causal relationship. No common
root cause is established.

### TLS lifecycle hypothesis

Investigate potential differences in TLS resource
ownership and execution context between standalone
adapter tests and the full production application.

Distinguish persistent encrypted socket reuse,
SSL context reuse and negotiated TLS session
resumption. Native session-resumption behavior of
the current CircuitPython build remains unverified.

Investigate simultaneous SSAP and pointer TLS
resource requirements, native allocation behavior,
cleanup ordering and context ownership.

### Cooperative execution-boundary hypothesis

The production application may expose a latent
CircuitPython networking defect by returning to
the application scheduler between native network
operations.

Potential contributing variables include:

- Intervening Python allocation activity.
- Garbage collection timing.
- Other adapter maintenance.
- Python execution-stack context.
- Timing between native networking calls.
- Partially established connection resource lifetimes.

This hypothesis does not establish a defect in
either CircuitPython or Clonker.

Application-level blocking across multiple network
stages and native socket blocking mode are distinct
experimental variables.

## 9. Immediate next investigation

Preserve G1D, G2C and G2D as reference controls.

Audit actual execution boundaries across actions.py,
production main scheduler, LG adapter, WebSocket
implementation, net/tcp.py and net/tls.py.
Compare the full application execution path with
the standalone adapter-isolation driver.

Identify exact yield boundaries, socket ownership,
context ownership and existing blocking-mode controls
before implementing the next experiment.

### Proposed BL-series experiments

Use the failing G2C workload and retain its extended
initial idle interval.

Progressively evaluate application-level blocking
across these candidate operation groups:

- BL1: TCP establishment and TLS establishment.
- BL2: BL1 plus WebSocket upgrade.
- BL3: BL2 plus first WebSocket transmission.
- BL4: Complete SSAP-to-pointer establishment sequence.

These are provisional experimental definitions,
subject to the source audit.

Preserve bounded deadlines and existing failure
fingerprinting. Do not simultaneously change native
socket blocking mode unless explicitly required by
a separate test.

Prefer a narrowly scoped diagnostic toggle with
existing production behavior as the default.
Measure transaction latency, physical polling gaps,
queue latency and native failure fingerprints.

A successful blocking experiment may justify a
hybrid architecture with synchronous connection
establishment and cooperative runtime communication.
Do not adopt it without experimental qualification.

Retest unchanged reference workloads and evaluate
promising results under both physical power-cycle
and REPL-reload conditions. Classify GH23A and
classic TCP stalls separately. Application FAIL
alone does not establish reproduction.

### Additional planned experiments

G2E: early successful Picture Cycle, extended idle,
then a second Picture Cycle.

Subsequent variants may retire established connections
before the second cycle to distinguish retained
connection benefits from earlier communication.

Evaluate independent SSL contexts and deliberate
SSAP retirement before pointer establishment as
separate controlled experiments.

G2E remains planned but is temporarily secondary
to the execution-boundary investigation.

### Post-resolution requalification

After identifying the underlying failure mechanism,
requalify existing defensive networking settings.
Evaluate blocking/nonblocking modes, throttling,
readiness checks, explicit garbage collection,
connection retention and recovery policies.

Retain independently justified architectural
improvements. Prefer the simplest stable implementation
with the best measured responsiveness.

No production transport, reset or automatic recovery
policy changes are currently authorized.

## 10. Deferred investigations

- CP 11 native reset-path requalification.
- CYW43, lwIP, socket and mbedTLS resource ownership.
- Native allocator capacity and contiguous allocations.
- Native C stack and PYSTACK utilization.
- Diagnostic clock origins and sampled lowest_free.
- UTC synchronization and snapshot housekeeping.
- Preserve earlier GH22B, GH22C and GH23A v9 baselines.
- No platform migration currently authorized.

## 11. Development workflow

Authoritative repository:
https://github.com/djacobson/clonker-10000

Inspect current source before proposing edits.
Provide exact line numbers and descending-order edits
for small changes; complete replacements for large ones.
Syntax-check executable replacements.
User edits and pushes; verify each push.
Use PuTTY for laboratory REPL.
Update this checkpoint before changing chapters.

## 12. References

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
