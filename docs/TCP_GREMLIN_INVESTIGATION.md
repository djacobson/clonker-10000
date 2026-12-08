# TCP Gremlin Investigation

## 1. Purpose

This document preserves the ongoing investigation into intermittent TCP socket abnormalities encountered during development of the Clonker 10000.

The investigation began during Chapters 18 and 19 and became a dedicated standalone experimental effort in Chapter 20.

Its objectives are to:

- Understand the underlying networking abnormalities.
- Distinguish application defects from platform defects.
- Reproduce the production failure independently of the Clonker firmware.
- Establish whether CircuitPython, its underlying networking implementation, or another component is responsible.
- Identify practical production mitigations.
- Eventually provide CircuitPython maintainers with a useful, reproducible defect report, if warranted.

This is a living investigation document. It is not a declaration that a particular platform defect has been conclusively identified.

## 2. Production Environment

The production Clonker environment at the beginning of this investigation:

| Component | Configuration |
|---|---|
| Microcontroller | Raspberry Pi Pico 2 W |
| Runtime | CircuitPython 10.3.1 |
| Python heap setting | CIRCUITPY_HEAP_START_SIZE = 196608 |
| Configuration schema | Version 5 |
| Dispatch architecture | Cooperative dispatcher and Dumb Queue |
| Roku transport | Persistent HTTP |
| Denon transport | Persistent TCP |
| LG transport | WebSocket and secure WebSocket |
| Diagnostics | Flight Recorder and Failure Fingerprinter |

The Clonker uses shared TCP, TLS, HTTP and WebSocket transport machinery, with device-specific behavior contained within adapters wherever practical.

The standalone experiments are intentionally independent of this production architecture.

## 3. The Original Gremlin

The most troublesome production manifestation occurs during communication with the Den LG television, which requires secure WebSocket communication.

Typical symptoms include:

- A Picture Cycle Custom Action begins successfully but stalls partway through its sequence.
- Quick Settings may appear without subsequent navigation commands taking effect.
- Subsequent commands may fail to make useful progress.
- Failures sometimes follow an idle period or unrelated device activity.
- Repeated operations may occasionally succeed without intervention.
- Restarting the Clonker or power cycling the television has sometimes restored normal behavior.

The Sunroom LG television, which uses an unsecured WebSocket connection, has generally exhibited better reliability.

The term **10 ms Gremlin** originated from observed socket operation timing during investigation of the production failure.

It is an informal name for an observed behavioral signature, not an established diagnosis.

### 3.1 Possible Config Server Relationship

The Clonker configuration HTTP server has also exhibited intermittent networking abnormalities, particularly during repeated browser reloads and configuration saves.

Some characteristics appear similar to the LG networking problem.

However, a common underlying cause has not been established.

### 3.2 Important Qualification

The Den LG television itself cannot yet be eliminated as a contributing factor.

Power cycling the television has occasionally restored reliable operation, and television menu sluggishness has also been observed.

Neither observation establishes where the underlying defect resides.

## 4. Chapter 18 — Transport Architecture

Chapter 18 substantially improved the Clonker networking architecture.

Major developments included:

- Shared cooperative TCP connection establishment.
- TCP-first TLS establishment.
- Shared TLS transport machinery.
- Refactored WebSocket connection handling.
- Migration of Roku and Denon adapters onto shared transport components.
- Preservation of the cooperative dispatcher architecture.

These changes improved responsiveness and architectural consistency.

They did not conclusively eliminate the Den LG networking abnormality.

The persistence of the problem motivated investigation below the device adapter and application layers.

## 5. Chapter 19 — TLS and TCP Investigation

### 5.1 Alternative TLS Experiment

TinyTLS was investigated as a possible alternative to CircuitPython's native TLS implementation.

The objective was to determine whether replacing the TLS implementation could avoid the observed networking abnormality.

The investigation subsequently shifted toward TCP behavior because abnormal socket timing could also be observed without TLS.

TinyTLS remains an experimental avenue rather than an adopted production dependency.

### 5.2 E9 Standalone TCP Experiments

The E9 experiments investigated TCP behavior independently of:

- The Clonker dispatcher.
- Device adapters.
- LG televisions.
- WebSocket framing.
- TLS.
- Production Custom Actions.

A standalone Pico client communicated with a receiver running on a Lenovo computer.

These experiments reproduced abnormal native socket operation delays under sustained TCP activity.

This became informally known as the **Baby Gremlin**.

The Baby Gremlin is important because it demonstrates that abnormal socket timing can occur without the production LG or TLS implementation.

However, it has not been established that the Baby Gremlin and the full production Gremlin have the same underlying cause.

### 5.3 TCP Observation and Throttling

Shared TCP observation and throttling machinery was introduced into the production firmware.

Relevant components include:

- `clonker/net/tcp_proxy.py`
- `TCPSendThrottle`

A fixed 5 ms send throttle produced substantial improvements in some production tests.

The throttle was applied selectively rather than universally.

Production consumers included LG secure WebSocket communication and configuration HTTP server communication.

Denon persistent TCP volume control and Roku persistent HTTP volume control were not intentionally subjected to this throttle.

An adaptive throttle concept was also discussed but was not adopted as the default production behavior.

### 5.4 Throttling Conclusions

Throttling improved reliability but did not conclusively eliminate the production failure.

It should be regarded as a mitigation, not a demonstrated correction of the underlying defect.

## 6. Chapter 20 — Standalone Investigation

Chapter 20 established a dedicated effort to reproduce and understand the networking abnormality independently of production firmware.

The primary objective is reproducibility.

Portability testing and alternative runtime comparisons should follow once a sufficiently well-characterized reproducer exists.

### 6.1 Experimental Environment

| Component | Configuration |
|---|---|
| Client | Raspberry Pi Pico 2 W |
| Client runtime | CircuitPython 10.3.1 |
| Receiver | Lenovo Windows computer |
| Receiver implementation | Desktop Python |
| Network | Local private network |
| TCP port | 9876 |

The standalone environment does not require a television, AVR, Roku, TLS implementation or Clonker production firmware.

The production heap configuration and standalone test configuration must be distinguished when comparing results.

### 6.2 Experimental Source Files

The evolving E10 test implementation is maintained in:

- `firmware/tests/e10a_tcp_pressure.py`
- `firmware/tests/host/e10a_tcp_receiver.py`

The filenames have remained stable while the experimental behavior has evolved.

Git history therefore forms an important part of the experimental record.

Each significant experiment should ultimately be associated with the corresponding source revision.

## 7. E10 Experimental History

### 7.1 E10.1 — Multiple TCP Connections

The initial experiment investigated sustained activity across multiple simultaneous TCP connections.

An attempt to establish eight connections encountered an out-of-sockets condition after seven successful connections.

The subsequent seven-connection experiment completed successfully.

Recorded results:

- Original connection bytes: 105,749.
- Reconnection bytes: 140.
- Receiver total: 105,889.
- Existing connections recovered normally.
- Fresh connections operated normally.
- Full Gremlin not reproduced.

This experiment demonstrated that sustained activity across several simultaneous connections does not necessarily produce persistent networking failure.

The exact reason for the available socket count was not established.

### 7.2 Receiver Backpressure

Subsequent experiments examined the behavior of one connection experiencing receiver-side backpressure while other connections remained active.

The initial small-payload experiment completed without significant abnormalities.

A later experiment using larger payloads produced substantial retry activity on the affected connection.

Recorded results:

- Total bytes transferred: 20,733,840.
- Affected connection retries: 11,740.
- Partial sends: 2.
- Terminal errors: 0.
- Existing connections recovered.
- Fresh connections operated normally.

This demonstrated that extensive ordinary TCP backpressure can occur without causing persistent networking failure.

Retry counts alone are therefore insufficient evidence of the Gremlin.

### 7.3 Receiver-Initiated Abnormal Termination

The receiver subsequently terminated the affected connection abnormally.

Recorded results:

- Affected connection terminal error: errno 9.
- Affected connection retries: 11,597.
- Partial sends: 2.
- Client-accepted bytes: 19,738,768.
- Receiver-delivered bytes: 19,662,080.
- Difference: 76,688 bytes.
- Surviving connections recovered.
- Fresh connections operated normally.

The difference between client-accepted and receiver-delivered bytes is consistent with outstanding data being discarded during abnormal connection termination.

A successful send operation does not necessarily establish that the remote application received the corresponding bytes.

The full Gremlin was not reproduced.

### 7.4 E10.4 — The Accomplice Talks Back

This experiment introduced bidirectional TCP communication.

Recorded results:

- Client-accepted and receiver-delivered bytes: 13,513,760.
- Transmit retries: 8,190.
- Partial sends: 82.
- Failed connections: 0.
- Existing connections recovered.
- Fresh connections operated normally.

The experiment demonstrated successful recovery from bidirectional communication pressure.

The full Gremlin was not reproduced.

### 7.5 E10.5 — The Accomplice Won't Shut Up

This experiment examined inbound communication pressure while the Pico temporarily stopped consuming data from one connection.

Recorded results:

| Measurement | Result |
|---|---:|
| Client outbound bytes | 14,860,288 |
| Receiver inbound bytes | 14,860,288 |
| Receiver outbound bytes | 1,802,240 |
| Client inbound bytes | 1,802,240 |
| Receiver send retries | 104 |
| Longest observed native TX stall | Approximately 47.6 ms |
| Initial free Python heap | 363,344 bytes |
| Final free Python heap | 362,384 bytes |

All existing connections recovered.

All 80 recovery checks and 80 reconnection checks succeeded.

The receiver experienced a temporary transmission plateau followed by successful resumption.

No transmitted bytes remained unaccounted for at the conclusion of the experiment.

This behavior is consistent with functioning TCP flow control.

The experiment did not establish exhaustion of any particular internal networking resource.

The full Gremlin was not reproduced.

### 7.6 E10.6 — The Accomplice Has Commitment Issues

This experiment examined repeated connection termination and replacement while other connections remained active.

The experiment produced a noteworthy abnormality:

The receiver reported terminating a connection, but the Pico did not detect the expected terminal socket condition within the experiment's observation period.

This shifted the investigation toward socket termination handling and recovery.

The observation did not establish whether the underlying cause involved packet delivery, TCP state management, runtime error reporting or another component.

### 7.7 E10.7 — The Accomplice Speed Dates

E10.7 continued the connection lifecycle investigation and added more detailed diagnostics.

The experiment distinguishes between:

- Behavior of the affected connection.
- Behavior of unaffected connections.
- Ability to establish fresh connections.
- Behavior before and after closing a suspect connection.
- Native operation timing.
- Terminal error reporting.

The objective is to determine whether the abnormality remains confined to an individual socket or affects the networking subsystem more broadly.

## 8. E10.7 Results

The following results constitute the five independent E10.7 experiments recorded during Chapter 20.

| Run | Receiver-side termination events | Receiver bytes | Outcome |
|---|---:|---:|---|
| 1 | 60 | 18,431,232 | Interrupted |
| 2 | 34 | 10,905,088 | Interrupted |
| 3 | 65 | 20,010,240 | Interrupted |
| 4 | 100 | 30,780,672 | Completed |
| 5 | 100 | 30,637,312 | Completed |
| **Total** | **359** | **110,764,544** | **2 of 5 completed** |

Seven receiver log uploads correspond to five independent experiments.

| Run | Receiver log filename(s) |
|---|---|
| 1 | `e10.7_receiver.log` |
| 2 | `e10.7_receiver(1).log` |
| 3 | `e10.7_receiver(2).log` |
| 4 | `e10.7_receiver(3).log`, `e10.7_receiver(4).log` |
| 5 | `e10.7_receiver(5).log`, `e10.7_receiver(6).log` |

The duplicate uploads resulted from difficulties transferring the original logs through ChatGPT. Duplicate copies must not be counted as independent experiments.

The original client and receiver records should be retained for independent verification before inclusion in a formal external defect report.

### 8.1 First Interrupted Run

The receiver reported terminating connection 63.

No subsequent normal replacement connection was observed.

The unaffected connections eventually stopped transferring data and were subsequently closed.

The available receiver evidence does not independently establish why the client stopped progressing or whether every intended client diagnostic was executed.

### 8.2 Second Interrupted Run

The receiver reported terminating connection 37.

The three unaffected connections continued transferring data.

Two fresh diagnostic connections were subsequently established.

Each delivered 768 bytes to the receiver before closing.

This is significant because it demonstrates that fresh TCP connections remained functional during at least one occurrence of the abnormality.

The evidence is more consistent with an individual connection abnormality than a complete networking subsystem failure during this particular run.

### 8.3 Third Interrupted Run

A similar interruption was reported around connection 68, corresponding to lifecycle event 65.

The original client and receiver records should be retained and reconciled to establish the exact diagnostic outcome.

### 8.4 Completed Runs

Runs 4 and 5 both completed the intended 100 receiver-side termination events.

Subsequent connections were accepted normally.

The fifth experiment reported:

| Measurement | Result |
|---|---:|
| Completed lifecycle cycles | 100 |
| Client-accepted bytes | 35,259,136 |
| Receiver-delivered bytes | 30,637,312 |
| Initial free Python heap | 353,680 bytes |
| Final free Python heap | 319,648 bytes |
| Net reduction in free Python heap | 34,032 bytes |
| Missed termination candidate | False |
| Full Gremlin candidate | False |

The difference between client-accepted and receiver-delivered bytes does not independently establish a defect, particularly when connections are deliberately terminated abnormally.

Likewise, the reduction in available Python heap does not independently establish a memory leak.

These completed experiments demonstrate that the workload does not invariably cause an interruption.

### 8.5 Interpretation

Across five independent experiments:

- Three experiments were interrupted.
- Two experiments completed the intended workload.
- A total of 359 receiver-side abnormal termination events were recorded.
- No confirmed instance of the full production Gremlin was established.

The available results indicate an intermittent connection lifecycle abnormality.

The observed interruption rate of three out of five experiments is descriptive of this small experimental sample, not an established probability of failure.

The results do not establish:

- A fixed resource exhaustion threshold.
- A deterministic failure count.
- A global networking subsystem failure.
- A confirmed CircuitPython implementation defect.
- A memory leak.
- Equivalence with the production 10 ms Gremlin.

The interrupted experiments remain valuable even if the abnormality ultimately proves unrelated to the production LG problem.

E10.7 has been preserved as an experimental baseline. Additional unchanged repetitions have been suspended in favor of potentially more informative future diagnostic work.

## 9. Current Findings

### 9.1 Observed

- Abnormal native socket timing can occur without TLS.
- Abnormal native socket timing can occur without the Clonker application.
- Ordinary TCP backpressure can produce substantial retry activity without persistent failure.
- Partial sends are not inherently evidence of a defect.
- Receiver-initiated abnormal termination has sometimes been followed by an unexpected client-side outcome.
- Unaffected connections can remain functional during an individual connection abnormality.
- Fresh connections can remain functional during an individual connection abnormality.
- The production send throttle improves some observed behavior but does not guarantee elimination of the Gremlin.

### 9.2 Not Established

- Whether the production Gremlin and Baby Gremlin share a cause.
- Whether the E10.7 abnormality shares a cause with either Gremlin.
- Whether the receiver's TCP reset reached the Pico during each interrupted experiment.
- Whether CircuitPython incorrectly reported or retained a socket state.
- Whether internal lwIP resources were exhausted.
- Whether a memory leak exists.
- Whether the CYW43 networking implementation contributed.
- Whether the Den LG television contributed.
- Whether CircuitPython 11 changes the observed behavior.

## 10. Candidate Areas of Investigation

The following are hypotheses, not conclusions:

- CircuitPython socket error reporting.
- Nonblocking socket state transitions.
- TCP connection termination handling.
- Networking resource allocation and reclamation.
- lwIP integration.
- CYW43 driver behavior.
- Wireless packet delivery.
- Production device behavior.
- Interactions between these components.

Python heap measurements alone cannot establish the availability of native networking resources.

Likewise, a receiver reporting an abortive close does not independently establish that the corresponding TCP reset was received and processed by the client.

## 11. Diagnostic Direction

The next investigation phase should emphasize observation and characterization rather than introducing additional experimental variables.

Useful diagnostic evidence includes:

- Original client console output.
- Original receiver logs.
- TCP packet captures from the local test environment.
- Socket error codes.
- Native operation timing.
- Connection identifiers.
- Existing connection health.
- Fresh connection health.
- Runtime and hardware versions.
- Exact source revisions.

Packet captures may help establish whether receiver-side termination corresponds to an observable TCP reset at the receiver's network interface.

A receiver-side packet capture alone cannot establish that the Pico received and correctly processed the reset.

Wireshark has been identified as a potentially valuable independent diagnostic tool. This experiment has been deferred rather than abandoned.

Review of the CircuitPython native socket implementation also remains a candidate for future investigation.

Client and receiver records should be correlated before assigning responsibility to any particular software layer.

The current E10.7 implementation is frozen as an experimental baseline. Further unchanged repetitions are not presently planned.

## 12. Future Platform Comparisons

Once the abnormality is sufficiently characterized, comparative testing may include:

- CircuitPython 11.
- A second Pico 2 W.
- Raspberry Pi Pico W.
- MicroPython on equivalent hardware.
- An alternative supported microcontroller platform.
- Linux-based Python networking.

These comparisons should use equivalent behavioral measurements wherever practical.

They should not precede establishment of a meaningful experimental baseline.

The purpose is to distinguish runtime-specific, hardware-specific and environmental behavior.

## 13. Production Platform Considerations

The Clonker remains a CircuitPython-based product.

Migration to another platform is a contingency, not an adopted development objective.

A possible future alternative is Raspberry Pi Zero 2 W running Raspberry Pi OS Lite.

Much of the existing Clonker architecture should remain applicable to such a platform, including:

- Fundamental Actions.
- Custom Actions.
- Configuration model.
- Device adapters.
- Dispatcher.
- Dumb Queue.
- Flight Recorder.
- Failure Fingerprinter.
- Hardware abstraction.
- Device-specific pacing behavior.

Platform-specific networking machinery could potentially be simplified using mature operating system facilities.

However, migration would introduce its own engineering costs, including power consumption, startup behavior, operating system maintenance and hardware integration.

The preferred outcome remains a reliable implementation on the existing microcontroller platform.

## 14. Potential CircuitPython Defect Report

If the investigation establishes a reproducible platform defect, a report should be prepared for the CircuitPython maintainers.

The report should contain:

- A concise description of expected and observed behavior.
- Exact hardware and runtime versions.
- A minimal standalone reproducer.
- Clear instructions for running the experiment locally.
- Representative diagnostic output.
- Relevant packet evidence, if available.
- Reproducibility information.
- Known limitations and environmental dependencies.

The report should avoid attributing the defect to a particular internal component without supporting evidence.

The Clonker production application should not be required to reproduce the reported behavior.

AI-assisted development and analysis do not diminish the importance of human review, accurate experimental evidence and responsible technical reporting.

## 15. Preservation of Experimental Evidence

GitHub is the authoritative project record.

ChatGPT conversations are useful working sessions but must not be the sole repository of engineering knowledge.

Preserve:

- Significant experimental source revisions.
- Representative successful and unsuccessful test results.
- Original diagnostic logs.
- Important architectural decisions.
- Confirmed findings.
- Rejected hypotheses where relevant.
- Outstanding questions.

A suggested location for retained experimental evidence is:

`firmware/tests/results/`

This directory is a proposed organizational convention, not an assertion that it already exists.

Large repetitive logs may be retained separately if appropriate, provided their relationship to the corresponding experiment remains documented.

Update this investigation document periodically, including before changing experimental direction or concluding a development chapter.

## 16. Current Status

As of December 8, 2026:

- Chapter 20 remains open.
- E10.7 has been frozen as the current experimental baseline.
- Five independent E10.7 experiments have been recorded.
- Three experiments were interrupted and two completed the intended workload.
- An intermittent TCP connection lifecycle abnormality has been observed.
- The full production Gremlin has not been conclusively reproduced in isolation.
- Root cause remains undetermined.
- Further unchanged E10.7 repetitions have been suspended.
- Wireshark packet capture has been deferred.
- CircuitPython native socket implementation review remains a possible future investigation.
- No production firmware changes are required as a result of these experiments.
- No production platform migration has been authorized.
- No external CircuitPython defect report has been submitted.

The primary investigative objective remains accurate characterization and reliable reproduction of the production Gremlin.

## 17. Investigation Principles

- Reproducibility first. Portability second.
- Observe before modifying.
- Distinguish mitigation from correction.
- Distinguish correlation from causation.
- Preserve successful experiments as well as unsuccessful ones.
- Do not mistake normal TCP backpressure for a defect.
- Do not confuse Python heap availability with native networking resource availability.
- Keep standalone experiments independent of production application complexity.
- Keep the product simple. Contain the complexity rather than allowing it to spread.
- Preserve engineering knowledge outside conversational tools.

The objective is not to prove that CircuitPython is defective.

The objective is to understand what is actually happening.

---

*Investigation ongoing — Chapter 20.*