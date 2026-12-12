# The Clonker 10000
## Device Adapter Design & Engineering Guidelines

> Encapsulate the complexity, not multiply it.

Clonker Designed by David Jacobson

---

## 1. Purpose

This document establishes the architectural boundaries, engineering
principles and reliability expectations for Clonker device adapters.

It complements ARCHITECTURE.md, which describes the overall system,
and FIRMWARE_NETWORK.md, which records networking implementation
details, experiments and runtime findings.

This document was introduced during Chapter 16 as the LG webOS
adapter became the primary engineering reference for future complex
device adapters.

Chapter 17 extended these engineering guidelines through
the review, optimization and qualification of the Denon
persistent TCP and Roku HTTP/ECP adapters.

The chapter also refined the internal organization of the
LG webOS adapter through a dedicated pairing helper.

Together, these implementations demonstrate how common
engineering principles can support substantially different
protocols, with shared transport mechanisms where justified
and self-contained implementations where appropriate.

Chapter 18 extends these principles through
production cooperative TCP establishment,
incremental TLS and HTTP operations, explicit
continuation ownership, and the comparative
qualification of transport and control behavior.

The Chapter 18 material represents an interim
engineering checkpoint rather than final chapter
qualification.

## 2. Design Philosophy

A device adapter is a container for device-specific protocol
behavior, authentication, pairing, device timing, connection
policy and associated protocol helpers.

An adapter may implement its own transport mechanisms or
delegate reusable mechanisms to a shared transport component.

Adapters encapsulate proprietary device behavior behind a common
execution and lifecycle contract.

Increasing device protocol complexity should not require increasing
complexity elsewhere in the Clonker.

The fundamental architecture remains:

**One Monster. One Dumb Queue™.**

**Cooperative concurrency, not parallelism.**

An incomplete network operation should not
unnecessarily prevent independent eligible
application work from proceeding.

The adapter encapsulates continuation complexity
without introducing another application execution
engine.

Adapters must not introduce independent command execution queues,
Custom Action sequencing engines or physical control policies.

Keep implementations straightforward, measurable and maintainable.
Introduce shared abstractions only when demonstrated requirements
justify them.

## 3. Architectural Responsibilities

### 3.1 Dispatcher

`actions.py` owns shared command execution, sequencing, Custom
Actions, queue management and cancellation.

The dispatcher does not implement proprietary device protocols.

The dispatcher also retains application identity
for incomplete cooperative operations.

It provides subsequent servicing opportunities
without adopting protocol-specific transport state.

Independent eligible commands may complete before
an earlier pending operation.

Preserve necessary application dependencies rather
than imposing unconditional global completion order.

### 3.2 Device Adapter Router

`devices/device_adapters.py` acts as the device adapter router
and lifecycle coordinator.

Its responsibilities include:

- Resolving configured devices and commands.
- Selecting the appropriate device adapter.
- Coordinating adapter readiness and execution.
- Coordinating adapter polling and cancellation.
- Managing adapter lifecycle during configuration activation.
- Providing access to adapter-specific pairing capabilities.

The router should not absorb proprietary transport implementations
or device-specific protocol details.

### 3.3 Individual Device Adapters

Individual adapters own:

- Device-specific transport selection and application policy.
- Protocol encoding and response interpretation.
- Authentication and session establishment.
- Proprietary pairing operations and pairing helpers.
- Device-specific timing requirements.
- Direct or delegated ownership of socket and TLS resources.
- Connection reuse and expiration.
- Protocol-specific hold capabilities.
- Asynchronous response tracking, where required.
- Transport failure handling and recovery.
- Bounded, credential-safe diagnostics.

Outstanding response metadata is not an execution queue.

### 3.4 Physical Controls

Physical control behavior, button timing, hold recognition and
captured control ownership remain outside individual adapters.

Adapters implement the protocol capabilities necessary to support
those behaviors.

### 3.5 Configuration and Pairing

The configuration engine owns persistent device configuration
and credentials.

The CONFIG server and browser editor own generic pairing session
orchestration and user interaction.

Individual adapters own the proprietary pairing protocol.

Pairing must not implicitly save or activate a configuration.

### 3.6 Shared Network Transports

Reusable network mechanisms may be implemented separately
from individual device adapters.

The Chapter 16 shared WebSocket module,
`clonker/net/websocket.py`, establishes this architectural
precedent.

Shared transports may own:

- Connection establishment.
- Transport-level resource acquisition and retirement.
- Protocol framing and bounded receive storage.
- Receive readiness and maintenance mechanisms.
- Transport-level protocol compliance.
- Generic diagnostic hooks.

Device adapters retain responsibility for:

- Proprietary command encoding and interpretation.
- Authentication and pairing protocols.
- Credential association.
- Device-specific certificate trust policy.
- Connection reuse and application-retention policy.
- Response correlation and failure propagation.

A shared transport must not depend on the physical controls,
active room selection, configuration editor or Dumb Queue.

A shared transport is not an additional device adapter.

The objective is to reuse mechanisms without centralizing
unrelated device policies.

Chapter 17 extended this approach through the shared HTTP
transport module, `clonker/net/http_transport.py`.

The module supports both temporary one-shot requests and
independently owned persistent connection instances.

These mechanisms share endpoint handling, request construction,
bounded deadlines, partial transmission handling and common
transport instrumentation.

Chapter 18 consolidates the one-shot and persistent
HTTP paths around a common cooperative transaction
engine.

Shared TCP establishment and incremental TLS
mechanisms provide additional reusable foundations
for multiple operational transports.

The transport components remain independent of
application scheduling and device-specific
control policies.

See Section 16 for the Chapter 18 continuation
and ownership principles.

Response-processing requirements differ according to the
connection lifetime.

A one-shot request may require only a validated response
status before retiring its connection.

A reusable persistent connection requires sufficient response
framing validation and consumption to establish that the
connection remains suitable for another request.

Do not reuse a connection when the response boundary or
connection state is uncertain.

Bound status-line, header and body processing according to
the supported protocol subset.

Reject unsupported framing rather than attempting to preserve
an ambiguously positioned persistent connection.

Persistent connection instances should own their transport
resources and metadata independently of the device-specific
application policy that selected them.

Outbound HTTP request machinery remains separate from the
inbound CONFIG management HTTP server.

## 4. Evolution of Device Complexity

The original Clonker device implementations benefited from relatively
straightforward local network protocols.

| Device | Transport | Characteristics |
|---|---|---|
| Roku | HTTP/ECP | Simple requests, native button holds |
| Denon | TCP | Text commands, persistent volume transport |
| Older LG webOS | WS/SSAP | Authenticated WebSocket communication |
| Newer LG webOS | WSS/SSAP | TLS, authentication, multiple connections |
| Future devices | Device dependent | Potentially encrypted and authenticated sessions |

The LG webOS adapter represents an important transition from
relatively simple network communication to complex network resource
management.

Its implementation exercises:

- TLS context creation and reuse.
- Certificate trust configuration.
- Authenticated persistent connections.
- Multiple concurrent sockets.
- WebSocket framing.
- Asynchronous response correlation.
- Temporary pairing sessions.
- Device-specific timing and deadlines.
- Recovery from partially established connections.

Future device adapters may require similar capabilities or additional
cryptographic and authentication mechanisms.

The LG adapter is therefore the primary candidate for establishing
validated complex-adapter engineering patterns.

This does not imply that every future adapter should inherit LG-specific
protocol behavior or implementation complexity.

## 5. Resource Ownership

Every acquired network resource must have an identifiable owner.

This includes raw sockets, encrypted socket wrappers, SSL contexts,
protocol sessions, receive buffers and temporary pairing resources.

Resource acquisition must account for partial initialization.

A connection that fails during establishment must be recoverable
without requiring successful completion of its initialization sequence.

Ownership transfers should be explicit.

Retiring an application reference does not necessarily establish
that all underlying native networking resources have been released.

Resource cleanup should not depend exclusively on eventual garbage
collection when explicit retirement is available.

### Layered Connection Ownership

A transport connection may contain several independently
significant resources.

For example, a secure WebSocket connection can involve:

- An underlying raw TCP socket.
- A TLS socket wrapper.
- A receive-readiness poller and registration.
- Receive buffers and connection metadata.
- An SSL context with a separately defined ownership policy.

Do not assume that retiring an outer wrapper necessarily
retires every underlying resource.

Retain the references required to explicitly retire each
independently owned resource.

During connection establishment, retain local ownership until
the connection is sufficiently initialized for publication.

If establishment fails, retire the resources acquired so far.

Established connections and partially initialized connections
should reuse the same retirement mechanisms where practical.

Detach obsolete application references before retiring their
resources.

Independently attempt each applicable cleanup operation.

The Chapter 16 shared WebSocket implementation follows this
pattern by explicitly retiring readiness registrations, socket
wrappers and distinct underlying raw sockets.

SSL context reuse remains an adapter policy rather than a
universal transport ownership rule.

## 6. Defensive Engineering

The following principles apply to all device adapters.

### 6.1 Cleanup Before Diagnostics

Diagnostics must never prevent resource cleanup.

Essential failure evidence may be captured before cleanup when
practical, but diagnostic failures must not bypass cleanup attempts.

Avoid unnecessary string construction, container creation and
other allocations during low-memory recovery.

### 6.2 Independent Resource Retirement

Failure to retire one resource must not prevent attempts to retire
other resources.

This is particularly important for adapters maintaining multiple
connections or partially initialized transport objects.

### 6.3 Preserve the Primary Failure

A secondary cleanup or diagnostic exception should not obscure
the original transport failure.

Cleanup failures should be recorded separately when practical.

### 6.4 No Uncertain Replay

A command that may have reached a device must not be automatically
replayed simply because its response was lost or its connection failed.

Failures must propagate through the established dispatcher contract.

### 6.5 Bounded Recovery

Recovery should avoid unbounded retries, indefinite waiting and
uncontrolled allocation.

Do not introduce autonomous recovery queues inside adapters.

### 6.6 Connection Recovery Versus Command Replay

Distinguish retrying connection establishment from replaying
an application command with an uncertain delivery outcome.

A bounded replacement connection attempt may be appropriate
when the failure occurs before registration or application
command transmission.

Such recovery should require:

- An explicitly eligible failure stage and error condition.
- Retirement of resources acquired by the failed attempt.
- Sufficient time remaining within the original operation budget.
- A bounded number of replacement attempts.
- Preservation of useful failure diagnostics.

A replacement attempt must not silently renew the entire
operation deadline.

Successful replacement connection establishment does not
necessarily establish successful authentication, registration
or application command execution.

Chapter 17 introduced an experimental WSS connection recovery
policy following selected connection-stage failures.

Its effectiveness against intermittent production WSS failures
remains under investigation.

Increasing a native connection timeout may improve tolerance
of slow establishment, but may also increase the duration
for which cooperative application execution is blocked.

Treat timeout adjustments as measurable engineering tradeoffs,
not as substitutes for understanding failure behavior.

## 7. Memory Efficiency

CircuitPython adapters operate within a constrained memory environment.

Normal operation should minimize unnecessary allocation and copying,
particularly along frequently executed command and polling paths.

Prefer:

- Bounded receive buffers.
- Reusable storage where practical.
- Minimal temporary object creation.
- Connection reuse when appropriate.
- Existing configuration and adapter caches.
- Bounded response metadata.
- Explicit retirement of unused resources.
- Inexpensive disabled instrumentation.

Avoid speculative optimization that complicates ownership or reduces
protocol correctness.

Garbage collection strategies must be supported by measurement.
Explicit collections should not be removed solely because they
appear theoretically unnecessary.

The configured initial GC heap size is an environmental baseline,
not a substitute for correct resource ownership.

## 8. Timing and Cooperative Execution

Adapters participate in the Clonker's shared cooperative execution
environment.

Normal maintenance and response polling should perform bounded work
and return promptly.

Connection establishment and transport operations
should advance cooperatively where practical.

Individual native networking operations may
nevertheless retain blocking behavior.

Established-session transmission, registration,
and protocol initialization may also retain
synchronous execution boundaries.

An application deadline does not necessarily guarantee that a
native networking call will return within that deadline.

Distinguish intended application timing from observed runtime
behavior.

Document known blocking limitations and validate their practical
impact on physical control responsiveness.

### Independent Network Maintenance Cadence

The application scheduler's polling frequency need not determine
the frequency of every underlying network receive operation.

Physical controls and command admission may require much finer
timing than ordinary network receive maintenance.

Where supported by the runtime, consider readiness checks
before attempting nonblocking receives.

Avoid repeatedly generating exceptions merely to establish
that no incoming data is available.

Network maintenance intervals should be independently tunable
and supported by measurements of:

- Response latency.
- Actual receive attempts.
- Empty-receive exceptions.
- Maintenance overhead.
- Memory behavior.
- Protocol compliance.
- Failure detection and recovery.

The Chapter 16 WebSocket experiments supported a 20 ms
readiness-based receive-service interval for both WS and WSS.

That interval is a validated starting point for the current
transport, not a universal requirement for future protocols.

Chapter 17 reinforced this distinction through comparative
Denon TCP receive-maintenance experiments.

Five strategies were evaluated:

- Direct nonblocking receive attempts on every maintenance call.
- Readiness checks on every maintenance call.
- Readiness checks at cooperative 10 ms intervals.
- Readiness checks at cooperative 20 ms intervals.
- Readiness checks at cooperative 50 ms intervals.

The 50 ms strategy reduced measured idle maintenance overhead
by approximately 71% relative to direct receive attempts,
while eliminating empty-receive exceptions during testing.

Active receive attempts were reduced by approximately 98%.

The production Denon adapter therefore uses a 50 ms receive
maintenance interval independently of its existing 50 ms
command-pacing interval.

Their identical values are coincidental scheduling choices,
not a requirement that transmission and receive maintenance
operate in synchronization.

The Denon adapter does not correlate incoming status messages
with pending application requests. Its receive-maintenance
requirements consequently differ from those of LG webOS.

Select maintenance intervals according to actual protocol
requirements, application behavior and measured costs.

Do not copy timing constants from another adapter merely
because that adapter is successful.

Do not introduce outbound command delays merely to align
transmission with receive-maintenance intervals.

Readiness does not guarantee that every subsequent native
operation will be strictly nonblocking.

Preserve bounded receive and frame-processing work.

### Independent Maintenance Paths

An adapter may have several unrelated maintenance
responsibilities.

The Roku adapter independently services:

- Encoder-driven volume release.
- Physical-button release.
- Persistent HTTP connection retirement.

Failure in one maintenance path should not prevent other
independent maintenance paths from receiving their opportunity
to execute.

Preserve the primary exception while attempting the remaining
applicable maintenance operations.

Independent maintenance does not require independent command
queues or concurrent execution engines.

Avoid coupling connection retirement to the presence of
ordinary queued commands.

Persistent request/response HTTP connections also do not
necessarily require the continuous receive-readiness servicing
appropriate to asynchronous TCP or WebSocket protocols.

Select maintenance behavior according to the actual transport
and application requirements.

### Transport Liveness and Application Activity

Transport liveness and application activity are distinct concepts.

Protocol maintenance traffic should not unintentionally extend
application-driven resource retention policies.

Adapters may encounter background protocol traffic such as:

- WebSocket PING and PONG frames.
- Heartbeat messages.
- Unsolicited device notifications.
- Subscription events.
- Protocol-level acknowledgments.

Required protocol maintenance must continue while a connection
remains active, but does not necessarily represent application use.

Connection retention policies should explicitly define which
activities renew resource lifetime.

Successful application commands, associated responses and
dependent connection activity may justify continued retention.

Protocol maintenance alone should not defeat an intended
application idle expiration policy.

Retention policies may differ by transport according to:

- Connection establishment cost.
- Authentication and TLS negotiation cost.
- Retained memory and native networking resources.
- Background polling overhead.
- Device-side connection lifetime.
- Observed reliability and recovery behavior.

Prefer simple, explicitly defined retention policies
supported by measurement rather than speculative
optimization.

Retention may be bounded by time, application activity,
room ownership, operating-mode transitions or other
device-specific requirements.

Persistent retention may also be appropriate when
supported by observed device behavior and reliability.

See Section 17 for demand-driven maintenance and
adapter-owned resource retirement principles.

The LG webOS WSS adapter illustrates this distinction:
automatic PONG responses maintain protocol compliance without
renewing the application idle window, while successful pointer
commands renew the lifetime of their dependent control connection.

Diagnostic counters should distinguish protocol maintenance
from application traffic without producing unnecessary event
history or interfering with protocol execution.

## 9. Authentication and Pairing

Credentials must remain under configuration ownership.

Adapters may retain credentials as required for active protocol
sessions, but must not independently persist them.

Temporary pairing sessions must have bounded lifetimes and explicit
cleanup paths.

Pairing helpers should integrate with the generic Clonker Assisted
Paste Utility™ architecture where appropriate.

Credentials and credential-bearing responses must not enter ordinary
logs or Flight Recorder diagnostics.

### Device-Specific Pairing Helpers

A complex adapter may delegate pairing implementation to a
focused device-specific helper.

Chapter 17 extracted the LG pairing implementation into
`clonker/devices/lg_webos_pairing.py`.

The existing LG adapter retains its public pairing interface
and provides the helper with the connection establishment,
registration, certificate policy and retirement mechanisms
already used by the integration.

The helper owns temporary pairing state, cooperative approval
processing, bounded device response text, credential extraction
and explicit credential handoff.

This separation does not introduce another transport
implementation, command executor or independent periodic
scheduler.

Avoid duplicating connection machinery merely to separate
pairing implementation from ordinary runtime control.

Avoid circular module dependencies and unnecessary coupling
between the management interface and proprietary pairing
implementation.

The standard and extended LG registration manifests remain
within the adapter because registration message construction
is shared by runtime and pairing operations.

A definition used by both runtime and pairing should not be
relocated merely because it was originally named for pairing.

Source-code separation may improve maintainability without
necessarily reducing total runtime memory consumption.

Measure memory effects rather than assuming that smaller
individual modules imply a smaller application footprint.

## 10. Holds and Repetition

Prefer native device hold and release capabilities when available
and experimentally verified.

When native capabilities are unavailable, application-managed
repetition must integrate with the existing physical control and
dispatcher architecture.

Preserve captured device ownership throughout a hold.

Avoid accumulating repeat backlogs or introducing adapter-local
execution queues.

### Uncertain Keydown and Bounded Release Recovery

Native held-key protocols introduce remote state that can
outlive the command that established it.

A failed keydown transaction does not necessarily establish
that the remote device failed to receive the keydown.

Retain sufficient local ownership information before attempting
a potentially state-changing keydown transmission.

This information may include the endpoint, key identity,
hold start time and release-recovery state.

If the keydown outcome becomes uncertain, retain the information
necessary to attempt an appropriate keyup.

Do not automatically replay the uncertain keydown.

Release recovery is a narrowly scoped protocol cleanup
operation, not a general exception to the prohibition against
uncertain command replay.

Bound the number and timing of release attempts.

Do not allow unresolved release state to create an indefinitely
growing command backlog or monopolize cooperative execution.

After exhausting the permitted recovery attempts, retire local
hold state without claiming that the remote key was released.

The Roku adapter maintains independent encoder-driven and
physical-button hold state, with independently serviced
release-maintenance paths.

Transport eligibility and physical hold eligibility are separate
capabilities.

An ordinary keypress may benefit from a persistent connection
without acquiring native hold behavior.

## 11. Diagnostics

Diagnostics should support investigation without materially changing
the behavior being investigated.

Useful diagnostic categories include:

- Connection acquisition and retirement.
- Transport setup stages.
- Numeric network error codes.
- Operation duration.
- Memory before and after failure recovery.
- Outstanding response counts.
- Connection reuse and expiration.
- Cleanup failures.

Diagnostic storage must remain bounded.

Ordinary transport snapshots must not contain credentials.

Disabled diagnostic instrumentation should avoid unnecessary work
and allocation where practical.

### Diagnostic Ownership and Interpretation

Shared transports may expose generic diagnostic callbacks and
bounded counters without depending on device-specific logging.

Device adapters may supplement those observations with
application-specific context.

Useful distinctions include:

- Attempted receive operations versus successful receives.
- Readiness checks versus empty-receive exceptions.
- Application commands versus protocol-maintenance traffic.
- Connection establishment failures versus runtime failures.
- Explicit retirement versus idle expiration.
- Wrapper closure versus underlying raw-socket retirement.
- New connections versus reused connections.
- Successful HTTP transactions versus accepted physical dispatches.
- Local hold extensions versus actual network transmissions.
- Attempted connection recovery versus successful recovery.
- Successful transport establishment versus successful application execution.
- Transient free-heap samples versus comparable post-collection checkpoints.

Record retirement reasons and transport identity where useful.

Prefer bounded latest-event fields and cumulative counters
over unrestricted diagnostic history.

Diagnostic callbacks must not become prerequisites for
successful resource acquisition, retirement or recovery.

Do not allocate new diagnostic callback objects during
critical cleanup when an existing callback can be reused.

## 12. Adapter Qualification

New adapters and significant transport changes should be evaluated
against normal operation and controlled failure conditions.

Qualification should consider:

- Successful connection establishment.
- Repeated connection reuse and retirement.
- Connection refusal and timeout.
- Partial initialization failure.
- Authentication rejection.
- TLS negotiation and certificate failures, where applicable.
- Interrupted or incomplete protocol responses.
- Device and room switching.
- Wi-Fi interruption and recovery.
- Memory endurance.
- Physical control responsiveness.
- Pairing cancellation and timeout.
- Existing adapter and dispatcher regression behavior.

Distinguish source-supported engineering conclusions from hypotheses
and experimentally validated behavior.

The Clonker Test Kitchen Sink™ provides a home for focused,
independent experiments before production integration.

### Controlled Failure and Recovery Qualification

The Clonker Transport Failure & Recovery Laboratory establishes
a repeatable approach to qualifying complex transport behavior.

Prefer three complementary levels of testing:

1. Controlled software-level failure injection.
2. Actual native network and protocol failures.
3. Comparative resource ownership and recovery experiments.

Software-level fault injection can verify cleanup ordering,
exception preservation and partial-initialization behavior.

Native fault injection exercises the actual CircuitPython
networking implementation and its underlying libraries.

Comparative experiments can distinguish the consequences of
different resource-retirement strategies.

Successful failure handling alone is insufficient.

A useful recovery experiment should also establish that the
next valid connection or command succeeds.

Where practical, record:

- The intended failure condition.
- The observed setup or execution stage.
- The primary exception and numeric error code.
- Cleanup outcomes.
- Python heap before and after recovery.
- Available socket allocation capacity.
- Subsequent successful connection establishment.
- Repeated-run behavior without rebooting.

Use bounded resource probes and provide explicit safety cleanup
for experiments that deliberately retain resources.

Resource probes can themselves affect runtime behavior, including
garbage collection. Document those measurement limitations.

Keep laboratory credentials and generated private keys separate
from production configuration and public source control.

Passing a controlled experiment establishes behavior within its
tested scope, not exhaustive production reliability.

### Proportionate Qualification of Existing Adapters

An already-operational adapter provides a valuable behavioral
and performance baseline.

Chapter 17 established a practical approach to reviewing and
optimizing such an adapter:

1. Inspect the current implementation and its architectural
   boundaries.
2. Establish representative production measurements.
3. Review resource ownership and failure paths.
4. Compare candidate optimizations through focused experiments.
5. Apply only changes supported by the findings.
6. Qualify normal operation and controlled failure recovery.
7. Document the results and remaining uncertainties.

The Denon TCP investigation compared five receive-maintenance
strategies before modifying production code.

Two battery-powered production regression sessions subsequently
confirmed successful normal operation and coexistence with
existing adapters.

A focused 12-case connection lifecycle qualification verified
receiver replacement, connection reuse, command pacing,
controlled send and receive failures, resource retirement,
and successful reconnection.

The qualification deliberately avoided modifying the everyday
configuration or introducing production-only test hooks.

Test complexity should be proportionate to protocol complexity,
the scope of the changes, and the consequences of failure.

A simple persistent TCP adapter does not necessarily require
the extensive TLS and WebSocket failure laboratory appropriate
for a more complex authenticated transport.

Conversely, successful controlled failure injection does not
establish exhaustive native network failure coverage.

Avoid pursuing isolated memory discrepancies indefinitely
without evidence of progressive resource loss or operational
consequences. Record unresolved observations and revisit them
when additional evidence warrants investigation.

The Roku investigation extended this approach to an existing
adapter with two outbound HTTP request paths and stateful
native key holds.

Qualification separated several distinct concerns:

- HTTP transport efficiency.
- Held-key state and release recovery.
- HTTP framing and resource retirement.
- Live equipment connection reuse and replacement.
- Typed adapter selection and execution.
- Integrated battery-powered operation.

The HTTP efficiency laboratory completed 80 successful
transactions. Subsequent controlled qualification passed
18 hold-recovery checks, 37 HTTP transport-recovery checks,
and 18 live HTTP connection-recovery checks.

Expanding persistent command eligibility was treated as a
separate change after the underlying transport refactor.

The expanded typed-adapter regression passed all 162 assertions
with zero failures and no net change in free heap.

An initial battery-powered qualification recorded 58 successful
persistent HTTP transactions with no transport failures or
connection cleanup errors.

Separating transport refactoring from command eligibility
changes reduces the number of simultaneous variables during
regression testing.

Physical control responsiveness must also be evaluated through
actual equipment operation. Successful protocol transactions
alone cannot establish satisfactory tactile behavior.

### Coexistence and Environmental Qualification

Successful isolated adapter tests do not necessarily establish
reliability when multiple transports coexist in the complete
application.

Chapter 17 investigated intermittent production WSS failures
following Roku HTTP activity.

Controlled coexistence experiments exercised generic HTTP,
persistent taps, explicit keydown/keyup requests, actual Roku
hold helpers, and subsequent cold WSS connection establishment.

All 18 WSS probes and 168 HTTP transactions completed
successfully, including experiments with reduced available
Python heap.

These results did not reproduce the intermittent integrated
production failure or establish its cause.

A standalone laboratory differs from the complete application
in scheduler activity, allocation history, native resource
usage and other environmental conditions.

Reducing available Python heap through a temporary allocation
does not necessarily reproduce the effects of a different
initial heap configuration or production allocation history.

Treat observed correlations as investigative leads rather than
established causal relationships.

When isolated tests pass but integrated failures remain,
preserve both findings and document the unresolved difference.

**Inspect. Measure. Understand. Optimize. Qualify.**

## 13. CircuitPython Runtime Considerations

Complex adapters must account for the behavior of the underlying
CircuitPython networking implementation.

Relevant layers may include:

- CircuitPython socketpool.
- CircuitPython SSL bindings.
- mbedTLS and associated cryptographic services.
- lwIP.
- Wi-Fi hardware and firmware.
- Garbage collection and native resource allocation.

Runtime-specific defensive workarounds should be supported by source
analysis, controlled experiments or both.

Record detailed findings and version-specific limitations in
FIRMWARE_NETWORK.md.

Do not assume that Python-level memory recovery establishes complete
native networking resource recovery.

### Native TLS Resource Retirement

Chapter 16 identified and experimentally reproduced a native
TLS handshake cleanup omission in CircuitPython 10.3.1.

The failed handshake path can mark an SSL wrapper closed without
explicitly retiring its underlying raw socket.

Subsequent wrapper closure can therefore report success while
the underlying native socket remains allocated.

Comparative hardware experiments demonstrated that:

- Wrapper-only closure can retain native socket resources
  while references to the underlying socket remain alive.
- Explicit wrapper and raw-socket closure preserves available
  socket capacity under the tested failure conditions.
- Reference release followed by garbage collection can recover
  those resources under controlled conditions.

The production shared WebSocket transport explicitly retains
and retires both socket layers.

This is a validated defensive workaround for a specific native
runtime behavior, not evidence of a universal or permanent
CircuitPython memory leak.

When qualifying a new runtime version, review the continued
applicability of version-specific workarounds.

Do not remove defensive resource ownership merely because a
new runtime release appears to address a related defect.

Require source evidence and appropriate regression testing.

## 14. Generalization and Future Development

The LG webOS adapter establishes validated engineering patterns
for future complex adapters.

Chapter 16 demonstrated that reusable transport mechanisms can
be extracted without introducing a general-purpose networking
framework or changing the shared execution architecture.

Separate findings into:

- Universal adapter engineering principles.
- Reusable transport mechanisms.
- CircuitPython-specific runtime considerations.
- Device-specific protocol requirements.
- Device-specific application and retention policies.

Extract reusable implementation code when multiple operational
paths demonstrate a genuine shared requirement.

Those paths may exist within a single device adapter, as
demonstrated by LG control, pointer navigation, pairing and
credential verification.

The shared WebSocket transport is an available engineering
component, not a mandatory foundation for every future adapter.

Future adapters should reuse it where their actual protocol
requirements justify doing so.

Chapter 17 demonstrated a complementary approach through the
Denon TCP adapter.

The Denon adapter benefited directly from engineering principles
established during the LG webOS work:

- Explicit resource ownership.
- Independent resource retirement.
- Cleanup before diagnostics.
- Readiness-based receive maintenance.
- Independent transmission and maintenance scheduling.
- Bounded receive processing.
- Avoidance of uncertain command replay.
- Experimentally supported optimization.

These principles transferred successfully without requiring
the Denon adapter to share the WebSocket implementation or
introduce a new shared TCP module.

The Denon adapter now provides a reference implementation
for simpler persistent TCP command transports, complementing
the LG webOS reference for more complex authenticated and
asynchronous protocols.

Chapter 17 subsequently reviewed and optimized the Roku ECP
adapter, establishing a complementary reference for HTTP-based
device protocols.

Unlike the Denon TCP investigation, the Roku investigation
identified substantial reusable mechanisms already implemented
across two operational HTTP request paths.

The shared `clonker/net/http_transport.py` module now provides
bounded one-shot requests and persistent connection instances.

The Roku adapter retains its device-specific responsibilities:

- ECP command recognition.
- Transport selection policy.
- Persistent connection retention policy.
- Encoder-driven volume holds.
- Physical-button keydown and keyup behavior.
- Bounded release recovery.

The shared HTTP transport owns request transmission, response
processing, connection resources and transport-level diagnostics.

The three operational reference adapters consequently demonstrate
different but complementary engineering approaches:

| Reference adapter | Engineering pattern |
|---|---|
| Denon TCP | Lightweight persistent command transport using shared cooperative TCP establishment |
| Roku ECP | Shared HTTP transport with device-specific command and hold policies |
| LG webOS | Shared WS/WSS transport with authenticated sessions, asynchronous responses and dedicated pairing implementation |

Future adapters should select the mechanisms appropriate to their
actual protocol requirements rather than inherit the implementation
of an arbitrarily selected reference adapter.

The Chapter 17 LG pairing extraction also demonstrates that
device-specific complexity can be separated into a focused helper
without becoming a shared transport abstraction.

A reusable mechanism and a well-encapsulated device-specific helper
are both legitimate architectural outcomes.

Distinguish reuse of engineering principles from reuse of
implementation code.

Architectural consistency does not require identical internal
implementations, connection-retention policies, maintenance
intervals or failure-recovery mechanisms.

Do not force existing or future adapters into shared transport
abstractions merely for architectural symmetry.

Do not generalize merely in anticipation of future complexity.

**Reuse demonstrated mechanisms. Preserve independent policies.**

**Reuse the lessons even when sharing the code is unnecessary.**

---

## 15. Chapter 17 — Advanced Adapter Engineering Principles

Chapter 17 extends the reference adapter architecture
with adaptive human-interface behavior, bounded native
failure evidence, runtime session recovery and experimental
cooperative connection establishment.

These developments reinforce the distinction between
shared transport mechanisms and independent adapter policy.

### 15.1 Human gesture adaptation

The Roku and Denon adapters demonstrate two different
approaches to adaptive rotary volume control.

Both respond to observed encoder detent timing.

Their respective control mechanisms remain fundamentally
different:

| Adapter | Adaptive behavior |
|---|---|
| Roku ECP | Adjust native key-hold duration |
| Denon TCP | Adjust individual command transmission pacing |

Roku delegates repetition to the equipment.

Denon retains one explicit volume command per accepted
encoder detent.

Neither implementation requires the shared dispatcher
to understand the device-specific adaptation algorithm.

The shared execution architecture conveys the original
event observation timestamp.

The adapter interprets that observation according to
its own protocol and behavioral requirements.

This avoids deriving human gesture timing from
potentially delayed transport execution.

Do not confuse the following timing domains:

- Physical event observation.
- Queue admission.
- Transport execution.
- Command transmission eligibility.
- Equipment-native repetition.
- Gesture inactivity and reset.

Each serves a different engineering purpose.

### 15.2 Fast to Adapt. Fast to Forget.

Adaptive control should respond promptly to intentional
acceleration without compromising precise individual
detent behavior.

The Chapter 17 nonlinear algorithms establish the
Attack Zone concept.

Rapid rotation progressively changes the adapter's
behavior within explicitly bounded limits.

Slow rotation preserves conservative behavior.

Gesture history should be discarded when it no longer
represents the current user interaction.

Relevant reset conditions may include:

- Direction reversal.
- Gesture inactivity.
- Physical or inferred release.
- Connection retirement.
- Invalid observation timing.

Retain only the observation history necessary to
implement the intended behavior.

Avoid introducing unnecessary gesture histories,
unbounded sampling buffers or synthetic momentum.

Do not impose identical adaptive algorithms on
different equipment protocols.

A physical button hold has an explicit release event.

A rotary encoder gesture generally requires inferred
termination.

These are different interaction models and should
remain independently engineered.

**Fast to Adapt. Fast to Forget.**

**Designed for human gestures, not laboratory rotation.**

### 15.3 Native Failure Fingerprinter™

Transient native transport failures may contain valuable
diagnostic evidence that is subsequently overwritten
by ordinary runtime logging.

Chapter 17 introduces a shared bounded evidence mechanism:

`clonker/net/failure_diagnostics.py`

The mechanism preserves selected native failure
information independently of the rolling logger history.

Its engineering responsibilities include:

- Bounded failure record retention.
- Native exception identification.
- Transport and connection role identification.
- Failure-stage classification.
- Best-effort environmental observations.
- Recovery attempt association.
- Flight Recorder snapshot integration.

The mechanism does not own transport resources.

It does not decide whether an operation should
be retried.

It does not retain native exception or socket objects.

It does not introduce periodic maintenance work.

Failure evidence should be captured before resource
retirement when practical.

However, diagnostic capture must never become a
prerequisite for resource retirement.

Preserve the primary transport exception even when
diagnostic capture itself fails.

Do not assume that every native numeric error has
a corresponding public symbolic constant.

Preserve unknown numeric values.

Supplement native error mappings only with
appropriately qualified evidence.

A native error number must be interpreted in the
context of the operation and implementation that
produced it.

### 15.4 Recovery evidence versus recovery policy

Shared failure diagnostics may record the outcome
of a device-specific recovery mechanism.

The decision to recover remains the responsibility
of the applicable transport or adapter policy.

The LG runtime session recovery mechanism illustrates
this distinction.

A failed pointer connection may require reconstruction
of both the control and pointer sessions.

This is a device-specific dependency.

The shared WebSocket transport does not need to
understand LG registration, pointer discovery or
application command semantics.

The failure evidence store associates recovery
outcomes with the applicable initial failure sequence.

It does not perform the recovery.

A successful recovery must not erase evidence of
the original failure.

A failed diagnostic update must not invalidate
an otherwise successful recovery.

### 15.5 Recovery before application transmission

Connection establishment, authentication, protocol
negotiation and application command delivery are
distinct operational stages.

A connection may be replaced before application
command delivery without necessarily replaying
an application command.

However, once delivery becomes uncertain,
automatic replay may produce unintended equipment
behavior.

Recovery eligibility must therefore depend on the
actual operation stage and delivery state.

Do not infer recovery safety merely from the
exception type.

Preserve the original operation deadline across
replacement attempts.

Do not repeatedly renew the available operation
budget through internal retries.

A bounded recovery mechanism must remain bounded
even when several dependent connections require
reconstruction.

### 15.6 Avoid unnecessary idle work

The cooperative execution loop should perform
useful work without repeatedly allocating objects
or evaluating inactive subsystem state.

Chapter 17 identified opportunities to avoid:

- Constructing queue diagnostic snapshots solely
  to determine whether work is pending.
- Evaluating disabled sleep-management behavior.
- Reading high-resolution timestamps for inactive
  hold collections.
- Constructing temporary collections when no
  pending releases exist.

Prefer inexpensive inactive-state guards.

Keep detailed diagnostic snapshots available
for their intended observational purposes.

Do not remove useful instrumentation merely
because an inexpensive operational query is
more appropriate in a frequently executed path.

Optimize demonstrated unnecessary work rather
than indiscriminately replacing ordinary Python
language constructs.

### 15.7 Distinguish connection establishment stages

The Chapter 17 native connection laboratories
demonstrated the value of separating:

1. Raw socket allocation.
2. TCP connection initiation.
3. TCP establishment observation.
4. TLS resource allocation and wrapping.
5. TLS negotiation.
6. Application protocol negotiation.
7. Device authentication.
8. Application command delivery.

A single native API call may conceal several
of these stages.

This can complicate failure classification,
resource ownership and operation timing.

Where supported and experimentally qualified,
separating establishment stages may improve
diagnostic precision and application responsiveness.

Do not assume that a native connection exception
identifies the exact internal stage without
supporting evidence.

### 15.8 Readiness is not connection confirmation

Readiness polling is useful for established
transport receive maintenance.

It does not necessarily establish the connection
state of a newly allocated or connecting socket.

On the tested CircuitPython 10.3.1 Raspberry Pi
Pico 2 W implementation, a fresh socket reported
writable status before connection initiation.

The native connection laboratory instead
demonstrated an observable progression through:

- EINPROGRESS.
- EALREADY.
- A calibrated connected-state guard.

The connected-state guard was observed as
numeric error 127.

The public errno interface did not expose
a corresponding EISCONN constant.

These observations are implementation-specific.

They must not be treated as universal socket
behavior or an unconditional portable API contract.

Requalify native connection-state interpretation
when changing runtime versions or platforms.

### 15.9 Experimental cooperative establishment

Chapter 17 demonstrated functional feasibility
of cooperative raw TCP establishment followed
by TLS wrapping and implicit negotiation during
encrypted I/O.

The experimental technique permits application
service opportunities while observing pending
TCP establishment.

It also permits TLS resource allocation to be
deferred until TCP establishment is confirmed.

Potential reusable mechanisms include:

- Pending raw socket ownership.
- Connection initiation.
- Connection-state observation.
- Monotonic establishment deadlines.
- Cancellation.
- Independent retirement.
- Failure evidence capture.
- Transfer of established socket ownership.

Chapter 18 subsequently incorporated these
mechanisms into the shared TCPConnector used
by LG WebSocket establishment, Denon TCP,
and outbound HTTP.

The production integration is described
in Section 16.

Do not introduce a generalized asynchronous
networking framework merely because cooperative
TCP establishment is experimentally possible.

### 15.10 Nonblocking does not guarantee cooperative

The cooperative transport laboratory successfully
completed encrypted WebSocket upgrades using
nonblocking SSL I/O.

Nevertheless, individual native operations
exceeded the experimental service timing target.

A nonblocking socket configuration does not
guarantee that every higher-level native
operation returns promptly.

A Python deadline cannot necessarily interrupt
a native call that is already blocked.

Measure both:

- Total operation completion time.
- Longest individual native call and resulting
  application service gap.

A functionally successful operation may still
fail its responsiveness objective.

Functional qualification and cooperative timing
qualification must remain independent.

**Nonblocking SSL does not necessarily mean
cooperative SSL.**

### 15.11 Pending operations and the Dumb Queue

Chapter 18 integrates cooperative transport
continuation into the shared execution architecture.

An incomplete operation remains associated with
its initiating queue task.

The adapter or transport owns the state necessary
to continue that operation.

Independent eligible commands may proceed while
another operation remains incomplete.

Global completion order need not correspond to
application admission order.

Preserve necessary dependencies, including:

- Ordered Custom Action steps.
- Ownership of incomplete transport operations.
- Applicable protocol command ordering.
- Required release before an opposing held key.
- Applicable toggle history dependencies.

Do not introduce elaborate ordering mechanisms
to preserve an order that the application does
not actually require.

The current per-pass device-type blocking policy
is a conservative implementation choice, not a
permanent architectural requirement.

Its necessity and scope remain under review.

The implementation must distinguish:

- Accepted user intent.
- Pending transport establishment.
- Application command transmission.
- Applicable response processing.
- Application completion.
- Terminal failure.
- Cancellation and resource retirement.

A pending result is not a transport failure.

Revisiting an incomplete operation is not
application command replay.

Previously transmitted commands must not be
automatically repeated or rolled back.

Do not introduce independent device command
queues merely to support incomplete operations.

**One Monster. One Dumb Queue.**

### 15.12 Production integration boundary

Chapter 17 established the experimental foundation
for cooperative TCP establishment and TCP-first
TLS negotiation.

Chapter 18 incorporates those mechanisms into
the production transport architecture.

The original intermittent WSS establishment
failure remains unresolved.

Fully bounded native TLS execution remains
unqualified.

Focused laboratory and integrated qualification
support the current implementation, but do not
establish exhaustive operational reliability.

The detailed experimental evidence is retained in:

- [Transport Failure & Recovery Laboratory](../firmware/tests/TRANSPORT_FAILURE_LAB.md)
- [Firmware, Network & Clock](FIRMWARE_NETWORK.md)
- [Development History](DEVELOPMENT_HISTORY.md)

## 16. Chapter 18 — Cooperative Transport Engineering

### 16.1 Cooperative concurrency, not parallelism

The Clonker retains one interpreter, one scheduler,
one dispatcher and one application action queue.

Cooperative transport continuation permits
incomplete operations to advance incrementally
during successive servicing opportunities.

It does not require threads, a generalized
asynchronous networking framework, a second
dispatcher, or a separate command queue.

An adapter may retain sufficient local state
to continue an incomplete operation.

This state represents transport or protocol
progress, not additional queued application intent.

An unrelated command must not accidentally
adopt or advance another operation.

Prefer explicit ownership over generalized
orchestration machinery.

### 16.2 Shared establishment and transport mechanisms

Chapter 18 introduces reusable lower-level
transport components.

| Component | Responsibility |
|---|---|
| TCPConnector | Incomplete TCP establishment, deadline enforcement, ownership transfer and retirement |
| TLSStream | Incremental encrypted I/O, readiness, operation progress and resource retirement |
| WebSocketConnector | Cooperative WebSocket establishment and connection transfer |
| WebSocketConnection | Established WebSocket framing and protocol maintenance |
| HTTPTransaction | Incremental HTTP establishment, transmission and response processing |
| PersistentConnection | Ownership of an idle reusable HTTP socket or an active transaction |

These components live under:

    clonker/net/

They are reusable mechanisms rather than
independent device execution engines.

An adapter does not need to use every shared
transport component.

Denon TCP requires neither HTTP nor TLS.

Roku ECP uses the shared HTTP implementation.

LG webOS uses shared WebSocket infrastructure,
with TLS where required.

Wake-on-LAN remains a small independent UDP
transmission mechanism.

Do not force unrelated protocols through a
common abstraction merely for architectural
symmetry.

### 16.3 Establishment is a distinct responsibility

Separate incomplete connection establishment
from established session behavior.

TCPConnector provides a reusable mechanism
for establishing and transferring a confirmed
raw TCP socket.

The adapter retains responsibility for deciding:

- When a connection is required.
- Which endpoint is appropriate.
- Whether an existing connection remains reusable.
- Which protocol initialization follows establishment.
- Whether a qualified recovery attempt is appropriate.
- When an established session should be retired.

Do not embed device-specific reuse, authentication,
recovery or retention policies in TCPConnector.

Do not treat raw socket writability alone as
proof of successful establishment.

Native connection-state interpretation remains
platform-sensitive and requires qualification
when the runtime changes.

### 16.4 Explicit incomplete-operation ownership

A cooperative operation must retain a clear owner.

Possible owners include:

- An existing application queue task.
- An adapter-owned maintenance release.
- A temporary pairing session.
- A standalone administrative or laboratory operation.

The current Roku adapter retains one outstanding
HTTP request slot.

The initiating queue task or dedicated maintenance
identity determines who may advance it.

The LG adapter similarly retains ownership of
incomplete runtime session establishment.

The dispatcher retains application task identity
without duplicating transport state.

Explicit ownership is a necessary dependency.

It should not be confused with a requirement to
enforce global completion order.

### 16.5 Cancellation and independent retirement

An incomplete operation may be cancelled before
establishment, during transmission, or while
awaiting a response.

Cancellation must retire the applicable resources.

A pending operation must not survive accidentally
and become associated with unrelated later work.

Distinguish incomplete operation retirement from
established connection retirement.

Cancellation of a pending Denon connection does
not necessarily require closing an unrelated
healthy established session.

Roku held-key cleanup may remain necessary after
the initiating command has been cancelled.

Maintenance-owned cleanup can continue without
creating another application command queue.

Explicit shutdown may require a bounded,
best-effort synchronous compatibility path.

Do not claim that defensive cleanup establishes
remote equipment state.

### 16.6 Cooperative and synchronous callers

Reusable transport mechanisms may support both
incremental execution and synchronous compatibility
drivers.

Prefer one underlying operation implementation.

The synchronous driver repeatedly advances the
same operation rather than maintaining a second
transport implementation.

Timing policies may legitimately differ between
the two execution environments.

Chapter 18 HTTP transactions demonstrate this
distinction:

| Policy | Interim value |
|---|---:|
| Cooperative HTTP retry delay | 0 ms |
| Synchronous HTTP retry delay | 2 ms |
| TCP establishment retry delay | 10 ms |

The cooperative caller already receives paced
scheduler opportunities.

Removing additional transport-imposed retry
waiting does not remove that scheduler pacing.

The synchronous driver must retain appropriate
waiting behavior rather than generate an
unrestricted native-call loop.

Capture operation-specific timing policy rather
than repeatedly modifying global settings during
ordinary application execution.

These values are qualified starting points for
the current implementation, not universal
requirements for other protocols.

### 16.7 Measure latency before optimizing it

Elapsed transport duration and interpreter
occupancy are different measurements.

A cooperative HTTP request may require
approximately 40 ms to complete while individual
native calls occupy the interpreter for much
shorter intervals.

The comparative Chapter 18 HTTP laboratory
demonstrated:

| Measurement | Observed result |
|---|---:|
| Raw blocking mean transaction | 35.66 ms |
| Fastest cooperative mean transaction | 37.26 ms |
| Raw blocking longest native call | 36.87 ms |
| Fastest cooperative longest native call | 0.98 ms |

These measurements used one tested Roku endpoint,
warm persistent connections, and a standalone
workload.

The cooperative implementation approached the
observed raw transaction duration while
substantially reducing native blocking intervals.

The dominant first-response-byte latency also
existed in the raw blocking reference.

Further application optimization therefore
could not reasonably be expected to eliminate
that entire delay.

When investigating transport performance,
distinguish:

- Connection establishment duration.
- Request transmission duration.
- First-response-byte latency.
- Response reception and parsing.
- Artificial retry delays.
- Individual native operation duration.
- Complete operation duration.
- Application queue waiting.
- Physical service gaps.

A completing dispatcher pass is not a measurement
of the entire elapsed lifetime of an incomplete
cooperative operation.

Measure an appropriate raw reference before
attributing observed latency to shared transport
abstractions.

### 16.8 Native execution is still a boundary

The shared TLS implementation advances encrypted
operations incrementally where the underlying
runtime permits.

It cannot preempt a native TLS call.

Standalone qualification observed individual
native TLS operations exceeding one second.

Integrated testing also reproduced approximately
ten-second WSS establishment failure behavior.

Do not describe these results as fully bounded
or universally nonblocking TLS.

Preserve explicit deadlines and resource
retirement even when a native call can overrun
the intended deadline.

Retain sufficient diagnostic evidence to
distinguish a prolonged native call from
repeated cooperative servicing attempts.

Functional success and responsiveness
qualification remain separate requirements.

### 16.9 Separate transport efficiency from control behavior

The Chapter 18 Roku volume experiments demonstrate
why transport optimization and equipment-specific
control algorithms should remain independent.

Individual keypress mode preserves one network
command per admitted encoder detent.

The fixed and adaptive hold strategies reduce
network demand through local same-direction
hold extensions.

All three strategies use the same shared
cooperative HTTP implementation.

Improving transport throughput does not guarantee
that individual network commands can keep pace
with rapid physical gestures.

A serial connection can accumulate pending
commands even when its implementation is
operating efficiently.

Stopping skid may originate from different causes:

- Native equipment hold behavior.
- Delayed hold release.
- Previously admitted individual commands.
- Transport completion latency.
- Delayed physical input observation.

Identify the actual mechanism before modifying
the control algorithm.

Do not modify the shared dispatcher to implement
a proprietary equipment braking policy.

**Standardize the plumbing. Personalize the behavior.**

### 16.10 Reference adapter selection

The operational adapters demonstrate complementary
engineering patterns.

| Adapter | Reference characteristics |
|---|---|
| Denon TCP | Cooperative establishment, persistent native TCP, adaptive transmission pacing and independent receive maintenance |
| Roku ECP | Cooperative HTTP transactions, persistent reuse, explicit command ownership, held-key recovery and experimental gesture adaptation |
| LG webOS | Cooperative multi-stage establishment, authenticated sessions, TLS, separate control and pointer connections, response correlation and pairing |
| Wake-on-LAN | Minimal temporary UDP transmission without unnecessary persistent state |

Select the simplest reference pattern appropriate
to the requirements of a future adapter.

Do not copy LG session complexity into a
protocol that requires only simple HTTP.

Do not introduce persistent connections for a
stateless datagram protocol.

Do not duplicate a shared transport mechanism
when its qualified behavior already satisfies
the requirements.

### 16.11 Verify deployment before interpreting results

An experiment must establish that the intended
implementation is actually executing.

The Chapter 18 deployment investigation
demonstrated the value of:

- Direct runtime constant inspection.
- Authoritative repository comparison.
- Deployed filesystem inspection.
- File-level integrity fingerprints.
- Clear distinction between repository updates
  and successful hardware deployment.

The actual deployment error involved placing
main.py in the firmware root rather than under
clonker/.

The incident did not establish a Windows caching
defect or a CircuitPython filesystem synchronization
defect.

Verify the deployment before drawing conclusions
about an experimental code change.

### 16.12 Interim qualification boundary

The current shared transport architecture has
completed substantial focused qualification.

Remaining investigations include:

- Fixed and adaptive Roku hold behavior.
- Cooperative physical hold and release recovery.
- Synchronous HTTP compatibility paths.
- Dispatcher ordering restrictions.
- Extended physical polling gaps.
- Intermittent LG WSS establishment failures.
- Mixed-adapter battery-powered regression.
- CONFIG and Test Remote regression.


Chapter 18 was subsequently closed. Later transport
qualification and native networking investigations are
recorded in DEVELOPMENT_HISTORY.md and
TCP_GREMLIN_INVESTIGATION.md.

---

## 17. Chapter 22 — Demand-Driven Resource Management

### 17.1 Doing nothing should cost almost nothing

An adapter's maintenance entry point should be
inexpensive when no useful work requires attention.

Distinguish three fundamental runtime conditions:

- No resources requiring maintenance.
- Resources retained, but no maintenance currently due.
- Resources or outstanding operations requiring service.

The first two conditions should normally permit
an inexpensive early return.

A maintenance entry point should not automatically
imply a native networking operation, readiness check,
clock read, diagnostic update or subordinate function
call.

The absence of application commands does not necessarily
mean that no maintenance is required.

Established connections may still require protocol
maintenance, response processing, release recovery
or resource retirement.

Idle fast paths must preserve those responsibilities.

### 17.2 No-resource fast paths

When an adapter owns no resources requiring maintenance,
return before performing unnecessary work.

The Denon adapter provides a simple reference:

```python
if _socket is None:
    return 0
```

This avoids clock reads, receive readiness checks,
diagnostic updates and native socket operations.

The Roku adapter illustrates a more complex case.

Its maintenance responsibilities include:

- Encoder-driven volume holds.
- Explicit physical button holds.
- Retained persistent HTTP connections.

An adapter-level fast path may bypass maintenance
only when none of these responsibilities requires
attention.

The absence of a retained HTTP socket does not
imply that no HTTP transaction is active.

Active HTTP transactions remain owner-driven through
the existing dispatcher and cooperative transport
mechanisms.

### 17.3 No-work-due fast paths

An established resource does not necessarily require
maintenance during every application loop.

Prefer existing deadlines and resource state over
additional scheduling machinery.

The Denon adapter illustrates this principle by
returning before receive maintenance when its
existing receive-service deadline has not arrived.

The LG WSS adapter illustrates a more complex case
involving:

- Connection establishment.
- Application transmission.
- Outstanding application responses.
- Independent control and pointer receive deadlines.
- Buffered WebSocket data.
- Transport-specific retirement policy.

The LG idle fast path evaluates these conditions
before bypassing ordinary runtime maintenance.

Buffered protocol data and outstanding application
work must not be overlooked merely because a scheduled
receive deadline has not arrived.

Do not introduce a generic idle scheduler solely
to consolidate adapter-specific eligibility checks.

Standardize the principle rather than forcing
identical implementations.

### 17.4 Demand-driven receive pacing

Receive-service frequency should reflect actual
application and protocol requirements.

An adapter awaiting an application response may
require more frequent receive service than an
established but otherwise idle connection.

The LG WSS adapter illustrates this distinction:

- Active control-channel response processing: 20 ms.
- Idle control-channel receive service: 500 ms.
- Pointer-channel receive service: 500 ms.

These are qualified LG implementation parameters,
not universal adapter timing requirements.

Required WebSocket protocol maintenance continues
while the connection remains established.

Increasing an idle receive interval can increase
protocol-response and connection-failure detection
latency.

Evaluate those consequences before retaining
a revised pacing policy.

Do not assume that a native socket readiness check
fully describes the availability of decrypted or
buffered TLS application data.

### 17.5 Adapter-owned resource retirement

The adapter remains responsible for determining
when its application-specific resources should
be retained or retired.

The dispatcher and application coordinator may
communicate relevant application intent, including:

- Selected room.
- Operating mode.
- Operating-mode transitions.
- Outstanding application work.

Communicating this information does not transfer
resource ownership to the dispatcher.

The adapter interprets application intent according
to its own transport and device requirements.

The shared transport remains responsible for its
transport mechanisms and owned resources.

The adapter remains responsible for its
application-specific retention policy.

Avoid centralizing device-specific retention rules
in the dispatcher or introducing a second resource
management state machine without demonstrated need.

### 17.6 Transition-driven retirement

Resource retirement may be associated with an
application transition rather than a continuously
enforced operating condition.

Chapter 22 introduced LG WSS retirement upon:

- Departure from the connection's owning room
  during RUN mode.
- Entry into CONFIG mode.

Outstanding application work defers retirement.

CONFIG-entry retirement is transition-driven.

It must not continuously prevent Test Remote
from establishing and using connections while
the application remains in CONFIG mode.

A deferred CONFIG-entry retirement request may
be retained until outstanding work permits
resource cleanup.

Room-departure retirement and CONFIG-entry
retirement remain independent of receive pacing
and runtime idle fast paths.

Connection establishment remains demand-driven.

Returning to a room does not automatically require
preemptive connection establishment.

### 17.7 Selective retention rather than uniform policy

Different adapters may justify different
resource-retention policies.

The qualified Chapter 22 implementation retains:

- Denon persistent TCP connections.
- Roku bounded persistent HTTP reuse.
- LG ordinary WS idle-retirement behavior.
- LG WSS retention while the owning room remains
  selected, subject to applicable retirement policy.

LG WSS resources are additionally eligible for
retirement on room departure and CONFIG entry.

These differences reflect transport behavior,
connection establishment costs, retained resources
and observed reliability.

Do not require every adapter to retire resources
on every room or operating-mode transition.

Equally, do not retain expensive resources solely
because another adapter benefits from persistence.

Required protocol traffic must be serviced while
a connection remains established.

When a connection is no longer useful, clean
retirement may eliminate unnecessary protocol
traffic more appropriately than suppressing
required protocol responses.

### 17.8 Expose resource state without exposing ownership

An adapter may require limited information about
resources owned by a shared transport.

Expose the smallest useful public interface.

The shared persistent HTTP transport provides:

```python
def has_idle_socket(self):
    return self._socket is not None
```

This allows Roku to determine whether retained
HTTP resources require idle maintenance without
directly inspecting private transport state.

The predicate does not establish connection
health, socket readiness or successful device
communication.

It reports only retained idle-socket availability.

Do not duplicate transport resource state inside
an adapter merely to avoid an inexpensive
ownership query.

### 17.9 Preserve independent maintenance responsibilities

A fast path must not change the behavior of
maintenance that actually requires execution.

The Roku adapter independently services:

- Volume hold maintenance.
- Physical button hold maintenance.
- Persistent HTTP resource maintenance.

A failure in one responsibility must not
unintentionally prevent the others from
receiving required service.

Preserve existing exception handling,
release recovery, maximum-hold safeguards,
resource cleanup and failure propagation.

An idle optimization should not become an
implicit redesign of application behavior.

### 17.10 Demand-driven application processing

Protocol processing and application processing
are distinct responsibilities.

An adapter may receive messages that do not
require application-level interpretation.

The LG adapter processes required WebSocket
protocol frames independently of application
JSON parsing.

Runtime control-channel JSON parsing may be
bypassed when no application response is
outstanding and the message is not otherwise
required by the application's behavior.

This principle must not be applied blindly
to adapters that depend on unsolicited
device notifications or subscription events.

Authentication, registration, discovery,
pairing and required application response
processing retain their necessary parsing.

Avoid allocating application objects for
messages that the application has no reason
to interpret.

### 17.11 Diagnostics must justify their runtime cost

Diagnostics are valuable when they provide
actionable evidence.

However, an idle fast path should not acquire
unnecessary overhead merely to count how
often it avoids unnecessary overhead.

The LG idle fast path includes a diagnostic
bypass counter to support qualification of
its more complex eligibility conditions.

The simpler Roku and Denon idle fast paths
do not require an equivalent per-invocation
counter.

Choose diagnostic instrumentation according
to the evidence required.

Preserve bounded diagnostic storage and avoid
unnecessary runtime allocation.

Do not introduce instrumentation symmetry
solely for architectural appearance.

### 17.12 Qualify optimization independently of native defects

An application optimization may be valuable
without resolving an underlying native
networking defect.

Chapter 22 demonstrated that:

- Clean WSS retirement can eliminate unnecessary
  retained-session maintenance.
- Revised receive pacing can reduce scheduled
  idle receive-service frequency.
- Idle fast paths can reduce unnecessary
  adapter maintenance execution.
- The native WSS Gremlin can still occur.

These findings are compatible.

Retain independently qualified improvements
for their demonstrated engineering benefits.

Do not interpret a successful functional
test as proof that an intermittent native
defect has been eliminated.

Do not interpret recurrence of a previously
documented native defect as automatic evidence
that an unrelated optimization is defective.

Evaluate the actual failure fingerprint,
resource ownership and application behavior.

### 17.13 Reference adapter patterns

Chapter 22 establishes complementary
reference implementations.

| Adapter | Reference characteristics |
|---|---|
| Denon | Persistent TCP, scheduled receive readiness, inexpensive no-resource and no-work-due fast paths |
| Roku | Owner-driven HTTP transactions, bounded connection reuse, independent hold maintenance, adapter-level idle bypass |
| LG webOS | Authenticated cooperative WS/WSS, dependent resources, demand-driven receive processing, selective transition-driven retirement |

Future adapters should select the patterns
appropriate to their actual protocol and
application requirements.

The reference adapter is not a mandatory
class hierarchy or a universal implementation.

It is a collection of qualified engineering
principles demonstrated by working adapters.

**Standardize the plumbing. Personalize the behavior.**

**One Monster. One Dumb Queue.**

**Doing nothing should cost almost nothing.**

**Inspect. Measure. Understand. Optimize. Qualify.**

**Cooperative concurrency, not parallelism.**

**Standardize the plumbing. Personalize the behavior.**

**One Monster. One Dumb Queue.**

---

**Less sleek. More CLONK.**
