# Python Execution Context Investigation

**Investigation:** GH-22C  
**Chapter:** 22  
**Started:** December 13, 2026  
**Status:** Open — reproducible laboratory failure; root cause unconfirmed

## 1. Objective

Investigate whether the Python execution context surrounding otherwise equivalent network operations influences native networking behavior on CircuitPython. Determine whether this finding can help explain the production Clonker TCP Gremlin without assuming that the two failures share a root cause.

## 2. Experimental foundation

Testing uses the dedicated `clonker-dev` Pico 2 W running CircuitPython 11.0.0, the GH-22B production dispatcher lifecycle lab (`test_lg_dispatcher_lifecycle.py`), and its subsystem isolation wrapper (`test_lg_subsystem_isolation.py`). The workload is the Den LG WSS Picture Cycle: one SSAP launcher request followed by six pointer commands. WSS receive pacing is enabled and idle retirement is disabled in the captured runs.

The experiments vary the surrounding Python execution context while retaining the same underlying Picture Cycle workload. Successful controls and failing variants have been observed without requiring a change to the production networking implementation.

## 3. Observed execution-context behavior

Representative REPL experiments use wrapper mode B and assign `wrapper.lab.service = wrapper.service` before invoking `wrapper.lab.run('P')`.

| Execution context | Observed outcome |
| --- | --- |
| `exec` containing an ordinary `if True: pass` block before the lab invocation | PASS |
| `exec` containing the lab invocation followed by a `try: pass` / `except Exception: raise` block | FAIL — EINVAL |
| `exec` defining an unused function containing a `try` / `except` block, then invoking the lab outside that function | PASS |
| Additional context variants | Both PASS and repeatable EINVAL failures observed |
| Direct lab invocation after clearing the previous test error latch | PASS in the same interpreter session |

These are representative observations, not a complete command-by-command experiment ledger. In particular, the failing `exec` example places the exception-handling block after the lab invocation; the observation therefore does not establish that an actively executing exception handler is necessary to produce the failure. Compilation, frame layout, allocation, timing and other context-dependent effects remain possible explanations.

## 4. Laboratory failure fingerprint

The failing runs exhibit a consistent sequence:

- The WSS control connection opens successfully.
- The SSAP launcher request is transmitted and acknowledged.
- The first pointer action initiates pointer discovery over the existing control connection.
- A native TLS write fails with `OSError(22)` (`EINVAL`).
- The adapter records `runtime_send`, with role `control`; setup diagnostics identify `pointer_discovery_send`, with setup role `pointer`.
- No pointer connection opens and no pointer command is transmitted in the failing cycle.
- The dispatcher reports an LG transmission failure and the Dumb Queue cancels the failed sequence.

Representative failure measurements:

| Diagnostic | Observation |
| --- | --- |
| TLS operation | `write`, stage `native_io` |
| Native error | 22 / EINVAL |
| TLS write duration | Approximately 1.6 ms |
| Remaining operation deadline | Approximately 9,974 ms |
| Clonker deadline expired | False |
| Raw socket writable | True |
| Raw poll flags | 4 or 5 |
| Raw socket error / hangup | False / False |
| TCP proxy send errors / stalls | 0 / 0 |
| Wi-Fi connected | True |

The TCP proxy reports no corresponding send error or long stall in these captures. This does not prove that the TCP or lower networking layers are uninvolved; it establishes only that the observed failure is surfaced by the native TLS write and is not accompanied by the recorded TCP send-stall signature.

## 5. Same-interpreter recovery

A particularly useful experiment demonstrated PASS -> FAIL -> PASS without restarting the Python interpreter.

The test harness initially refused a subsequent run because its previous-error guard was still set, reporting `RuntimeError: Start with a fresh interpreter session`. Clearing the test error latch and invoking the lab directly allowed the next cycle to complete:

```python
wrapper.lab.actions._last_error = None
wrapper.lab.run('P')
```

The successful recovery run recorded:

- One new control connection and one new pointer connection.
- One SSAP request transmitted and acknowledged.
- Six pointer commands transmitted.
- Zero new failures.
- Transport and sequence results both PASS.
- Execution time approximately 4.279 seconds.

Cumulative adapter counters retained three control opens, two pointer opens, three SSAP acknowledgments, twelve pointer sends and one failure. The previous native failure fingerprint remained visible in the diagnostic history.

This distinguishes a retained historical failure from a new failure. Clearing the latch permits another laboratory run; it is not a demonstrated repair of native TLS state. The successful retry establishes that the laboratory EINVAL condition does not necessarily persist until an interpreter restart or hardware power cycle. The interval between failure and recovery was not controlled, and the lab retires its connections at completion.

## 6. Relationship to the production TCP Gremlin

| Characteristic | GH-22C laboratory EINVAL | Production TCP Gremlin |
| --- | --- | --- |
| Observed error | EINVAL (22) | Commonly ETIMEDOUT (116) |
| Timing | Immediate native TLS write failure | Characteristic native TCP send stall near 10 seconds |
| Recorded TCP send stall | Absent in captured failures | Present in characteristic captures |
| Recovery | Successful later run in same interpreter demonstrated | Persistent episodes have required a Clonker power cycle in observed tests |
| Python execution context | Outcome associated with context variants | Possible influence; not established |

Both investigations concern native networking failures encountered during otherwise legitimate Clonker operations. They must remain distinct until evidence establishes a causal connection. GH-22C is not a confirmed reproduction of the original production Gremlin.

## 7. Findings and open questions

### Established observations

- Changing the surrounding Python execution context is associated with materially different outcomes for the same logical network workload.
- The laboratory EINVAL fingerprint has been reproduced repeatedly at pointer discovery.
- Successful controls complete the entire Picture Cycle, generally in approximately 4.2–4.4 seconds in the captured runs.
- The laboratory failure can be followed by a successful run without an interpreter restart.
- Neither a Clonker deadline expiration nor a recorded long TCP send stall explains the captured EINVAL failures.

### Hypotheses — not established causes

- Python frame or exception-handling metadata may influence native execution indirectly.
- Differences in allocation layout, garbage collection, object lifetime or native memory pressure may contribute.
- Timing or scheduling differences may expose a latent TLS or lower-layer networking defect.
- The production Gremlin may be another manifestation of context-sensitive native networking behavior, or an independent defect.

Total free Python heap is not a measurement of native allocator health, fragmentation or C stack availability. The current evidence does not establish a memory corruption, stack overflow, garbage collection defect or specific CircuitPython implementation bug.

## 8. Next investigation opportunities

1. Preserve exact passing and failing commands and repeat paired trials with consistent reset, idle and TV state conditions.
2. Reduce the execution-context difference while preserving the same network workload; distinguish compiled-but-unexecuted exception blocks from active exception contexts and ordinary function calls.
3. Record allocation and timing differences without unnecessarily perturbing the workload.
4. Trace the CircuitPython native TLS write error mapping and its underlying return paths to identify the source of EINVAL.
5. Determine whether an independent minimal TLS workload can exhibit the same context-sensitive behavior.
6. Only after the laboratory fingerprint is understood, evaluate whether the same mechanism can explain the production TCP send-stall fingerprint.

Keep disruptive investigations on `clonker-dev`. The subsequent
PYSTACK configuration adjustment is documented below. No
additional production architectural changes are justified
by these results alone.

## 9. Python execution stack investigation

Subsequent experiments reproduced the context-dependent native TLS
EINVAL failure using ordinary nested Python functions. Dynamic
execution through exec() is therefore not a necessary condition
for the failure.

Investigation of the CircuitPython 11.0.0 source identified PYSTACK
as a separately allocated interpreter memory resource used for
Python execution frames and associated exception-handling state.

PYSTACK is distinct from both the garbage-collected Python heap
and the native C stack.

### PYSTACK configuration experiment

| PYSTACK capacity | Observed result |
| --- | --- |
| 2048 bytes (default) | FAIL |
| 4096 bytes | PASS |
| 2048 bytes (restored) | FAIL |

The reversal experiment provides evidence that PYSTACK capacity
influences the GH-22C failure under the tested execution context.

It does not independently establish the exact native error path
or prove that every observed EINVAL originates from PYSTACK
exhaustion.

The production configuration subsequently adopted:

```toml
CIRCUITPY_HEAP_START_SIZE = 196608
CIRCUITPY_PYSTACK_SIZE = 8192
```

The enlarged PYSTACK is a platform configuration adjustment,
not a change to the Clonker dispatcher or transport architecture.

## 10. CircuitPython implementation investigation

The investigation examined the following CircuitPython 11.0.0
source locations:

| Source | Area of investigation |
| --- | --- |
| main.c | Interpreter memory allocation and settings.toml overrides |
| py/circuitpy_mpconfig.h | Default PYSTACK configuration |
| py/objfun.c | Python execution-frame allocation |
| py/pystack.c | PYSTACK allocation and exhaustion |
| shared-module/ssl/SSLSocket.c | Native SSL callback exception translation |
| ports/raspberrypi/mpconfigport.h | Native stack configuration |
| ports/raspberrypi/supervisor/port.c | Native memory layout |

The default PYSTACK capacity is 2048 bytes. Stock firmware
supports overriding this capacity through CIRCUITPY_PYSTACK_SIZE
in settings.toml.

A plausible explanation for the observed native TLS EINVAL
is an interpreter allocation exception occurring during a
native SSL callback and subsequently being translated into
a native error.

This remains a candidate causal mechanism. Direct observation
of the originating exception and its complete translation path
is still required to establish the mechanism conclusively.

The stock Pico 2 W firmware does not expose the investigated
micropython.pystack_use(), micropython.stack_use() or
micropython.mem_info() instrumentation APIs.

Free Python heap measurements must not be interpreted as
measurements of available PYSTACK or native stack capacity.

Platform configuration capabilities and verification status
are maintained separately in CIRCUITPYTHON_PLATFORM_TUNING.md.

## 11. Chapter 22 checkpoint

GH-22C established a reproducible relationship between Python
execution context, PYSTACK capacity and an immediate native
TLS EINVAL failure.

Increasing PYSTACK capacity mitigated the reproduced laboratory
failure. Production now uses an 8192-byte PYSTACK allocation.

The original production TCP Gremlin subsequently recurred with
the enlarged PYSTACK configuration. Increasing PYSTACK must
therefore not be represented as a resolution of the original
TCP Gremlin.

The two investigations remain distinct:

- GH-22C: execution-context-sensitive native TLS EINVAL.
- Original TCP Gremlin: persistent native TCP send stalls
  and timeout failures.

Chapter 23 continues investigation of interpreter and native
platform resource limits using the dedicated clonker-dev
Pico 2 W.

The GH-22B dispatcher lifecycle and GH-22C subsystem isolation
laboratories are retained as experimental baselines.

No additional production architectural changes are required
by the current GH-22C findings.

## 12. Related documentation

- `TCP_GREMLIN_INVESTIGATION.md` — original production TCP stall investigation.
- `TRANSPORT_FAILURE_LAB.md` — standalone transport failure laboratory.
- `DEVELOPMENT_HISTORY.md` — Chapter 22 development history.

Chapter 22 concluded with the GH-22C laboratory failure
mitigated through increased PYSTACK capacity. Its exact causal
mechanism remains under investigation. The original production
TCP Gremlin remains unresolved. Both investigations continue
in Chapter 23.
