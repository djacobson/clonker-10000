# The Clonker 10000 — System Architecture

**Updated:** December 11, 2026  
**Platform:** Raspberry Pi Pico 2 W / CircuitPython 11.0.0  
**Repository:** [djacobson/clonker-10000](https://github.com/djacobson/clonker-10000)  
**Current baseline:** Chapter 22 — Demand-driven resource retirement and adapter maintenance  
**Configuration:** Clonker Config v5

> **Clonker controls intent, not reality. Controlled devices own their own state.**

---

## 1. Mission and Architectural Principles

The Clonker 10000 is a tactile, Wi-Fi-first home-theater remote.

Its purpose is to translate physical or browser input into configured equipment commands without becoming a general-purpose home-automation server.

The architecture favors predictable behavior, responsiveness, serviceability, and incremental development.

The basic execution model is:

1. Detect a physical or browser action.
2. Determine the target room.
3. Resolve the generic action identity.
4. Admit work to the shared Dumb Queue™.
5. Resolve the command from active validated configuration.
6. Select the appropriate device adapter and transport.
7. Execute the command.
8. Record the result without pretending to know equipment state.

**One queue. One poller. One shared execution path.**

**Cooperative concurrency, not parallelism.**

The single dispatcher advances eligible incomplete
operations without unnecessarily waiting for
their completion.

Independent commands may complete out of admission
order where no genuine dependency prevents it.

The Clonker still has one nervous system.

Shared transport mechanisms do not introduce
additional application execution engines.

Both physical controls and the browser Test Remote use the same action system.

The remote does not maintain authoritative equipment state. It sends commands and observes execution and transport results.

**Be resilient in our dumbness.**

For a standalone discussion of cooperative HTTP server design, bounded memory usage, and failure recovery, see [Cooperative HTTP Server](COOPERATIVE_HTTP_SERVER.md).

---

## 2. Architecture at a Glance

```text
                    THE CLONKER 10000

       BROWSER TEST REMOTE       PHYSICAL CONTROLS
                |                Buttons / Encoders
                |                   Room Selector
                |                         |
                |                     physical.py
                |                  Event -> Action
                |                    Selected Room
                |                         |
                +------------+------------+
                             |
                             v
                      ACTION DISPATCH
                         actions.py
                             |
                             v
                        DUMB QUEUE™
                  Fundamental / Custom
                     Physical Holds
                             |
                             v
                       actions.poll()
                       Eligible work
                             |
                             v
                    ACTIVE CONFIGURATION
                      device_config.py
                      Clonker Config v5
                             |
                             v
                     COMMAND RESOLUTION
                    Typed device record
                   Protocol-aware command
                             |
                             v
                 devices/device_adapters.py
                 Selection / Cache / Execute
                             |
       +----------+----------+----------+----------+
       |          |          |          |          |
       v          v          v          v          v
   Denon TCP   Roku ECP   Generic    LG webOS    Wake-on-LAN
   Persistent  Tap/Hold   HTTP       SSAP/Pointer UDP magic
   Port 23     Volume     GET/POST   Adapter      packet
       |          |          |          |          |
       |          +----+-----+          |          |
       |               |                |          |
       |               v                v          |
       |          Shared HTTP        Shared        |
       |           Transport         WS/WSS        |
       |         One-shot/Persistent Transport     |
       |               |                |          |
       +---------------+----------------+----------+
                       |
                       v
             CircuitPython Networking
                       |
                       v
                Network Equipment
```

### Chapter 18 shared transport infrastructure

The operational protocol paths now share
additional lower-level infrastructure:

```text
 Denon TCP       Roku ECP      Generic HTTP     LG webOS
     |               |              |              |
     |               +------+-------+              |
     |                      |                      |
     |               Shared HTTP             Shared WS/WSS
     |               Transaction              Connector
     |                      |                      |
     |                      |               TLSStream (WSS)
     |                      |                      |
     +----------------------+----------------------+
                            |
                       TCPConnector
                            |
                 CircuitPython Networking
```

This diagram describes shared establishment
and transport responsibilities, not a stack
through which every established operation
must repeatedly pass.

Ordinary WS does not require TLS.

Wake-on-LAN remains an independent temporary
UDP transmission path.

Inbound CONFIG management HTTP remains separate
from outbound equipment transport.

The shared modules do not constitute a global
connection manager or additional dispatcher.

### Chapter 19 optional transport instrumentation and pacing

Chapter 19 extends the shared transport
infrastructure with two independent facilities:

- TCPProxy — native TCP operation instrumentation.
- TCPSendThrottle — cooperative transmission admission.

Both facilities reside in:

    clonker/net/tcp.py

Neither facility is a mandatory layer through
which every network operation must pass.

TCPProxy optionally wraps an established
native TCP socket while preserving its
return values and exceptions.

It provides diagnostic visibility beneath
higher-level protocol implementations,
including native TLS.

TCPSendThrottle provides optional fixed
or adaptive transmission pacing.

```text
     Config HTTP Server          LG WSS
              |                    |
              |             +------+------+
              |             |             |
              |          Control       Pointer
              |             |             |
              |             +------+------+
              |                    |
       Independent             Shared
       TCPSendThrottle         TCPSendThrottle
              |                    |
         Native TCP            TLSStream
              |                    |
              |                 TCPProxy
              |                    |
              +---------+----------+
                        |
              CircuitPython Networking
```

The diagram illustrates throttle participation
and transport relationships rather than
mandatory protocol layering.

Current production operation uses fixed
50 ms transmission intervals for both
participating subsystems.

Roku, Denon and plain WebSocket operation
remain excluded from the new throttle.

Existing adapter-specific command pacing
and volume policies remain independent.

Transmission deferral is cooperative.

The throttle does not own sockets, buffer
commands, sleep, or introduce another queue
or scheduler.

TLSStream additionally supports optional
interval-based readiness when native stream
polling is unavailable.

The existing dispatcher and Dumb Queue
remain responsible for application execution
and command ownership.

Cooperative admission cannot preempt an
already-blocked native networking operation.

The Chapter 19 native TCP Gremlin investigation
remains active.

See FIRMWARE_NETWORK.md for implementation
details and DEVELOPMENT.md for experimental
qualification.

### Chapter 20 device-specific transport policies

Shared transport mechanisms do not require uniform device behavior.

Chapter 20 extends the existing shared transport architecture without introducing another dispatcher, queue, scheduler or global connection manager.

#### Optional blocking transmission

The shared TCP module provides an optional transmission helper that temporarily selects a positive socket timeout and restores nonblocking operation afterward.

The capability is propagated through the shared TLS and WebSocket implementations.

The adapter selects whether to use it.

Nonblocking transmission remains the default.

The helper is independent of TCPProxy instrumentation and TCPSendThrottle admission policy.

The LG WSS adapter currently selects a one-second blocking write timeout.

Cooperative connection establishment and nonblocking receive maintenance remain unchanged.

Denon retains its established transmission policy.

Roku and management HTTP retain their existing policies.

A positive socket timeout does not guarantee bounded native execution.

#### Connection retention

The LG adapter independently controls voluntary
WSS resource retirement.

Time-based WSS idle retirement remains disabled.

Healthy WSS connections may remain established
while their owning room remains selected.

Chapter 22 introduced selective WSS retirement
on room departure during RUN mode and upon
entering CONFIG mode.

Outstanding application work defers voluntary
retirement.

CONFIG retirement is transition-driven rather
than continuously enforced during CONFIG operation.

Test Remote remains permitted to establish
connections while CONFIG is active.

Subsequent connection establishment remains
demand-driven.

Legitimate transport failures, endpoint changes,
credential changes and explicit shutdown continue
to retire resources.

Ordinary WS retains its existing idle-retirement
policy.

Denon persistent TCP and Roku bounded persistent
HTTP reuse remain unchanged.

The shared transport layer owns resource
retirement mechanisms.

The device adapter determines when retirement
is appropriate.

Ordinary Custom Action delays do not independently
request connection retirement.

Independent transport failures may nevertheless
occur between Custom Action steps.

#### Transparent protocol specialization

The Denon adapter now translates eight recognized HTTP command paths into native TCP commands.

This expands use of an existing persistent transport rather than introducing another transport implementation.

Configuration continues to describe the intended command using its existing HTTP representation.

The adapter coordinator selects the appropriate execution path.

The Denon adapter owns the native command translation and transmission policy.

Unrecognized commands retain generic HTTP execution.

The configuration schema, recipes and shared dispatcher remain unchanged.

#### Application intent and resource ownership

A bounded generic resource retention lease was
previously considered as a possible mechanism for
communicating multi-step operation intent.

Chapter 22 adopted a simpler approach.

The main application communicates selected room,
operating-mode state, CONFIG-entry transition and
outstanding queued work through the existing
adapter coordinator.

The LG adapter evaluates these conditions together
with its own setup, transmission and pending-response
state.

Outstanding application work defers voluntary
resource retirement.

The queued-work guard is intentionally conservative
and may defer retirement for unrelated queued work.

The dispatcher communicates intent while the
adapter retains authority over its resources.

No generic retention lease or separate resource
management state machine has been implemented.

#### Investigation boundary

Chapter 20 connection retention and blocking transmission experiments have not eliminated the production WSS Gremlin.

Expanded Denon TCP command execution has passed functional regression testing independently of the Gremlin investigation.

Detailed experimental findings are maintained in [TCP Gremlin Investigation](TCP_GREMLIN_INVESTIGATION.md).

Implementation details are maintained in [Firmware, Network & Clock](FIRMWARE_NETWORK.md).

**Shared transport mechanisms, device-specific lifecycle policies.**

### 2.1 Configuration management

```text
                 CONFIGURATION EDITOR
                     Browser / JSON
                            |
                            v
                        net/web.py
                            |
                            v
                     device_config.py
                  Validate / Revision Check
                            |
                            v
                   Prepare Adapter Cache
                            |
                            v
                    Verified File Save
                     Backup Rotation
                            |
                            v
                   Retire Old Sessions
                   Publish Adapter Cache
                   Publish RAM Config
                            |
                            v
                 Reset Physical Gestures
                   Clear Pending Work
                 Reset Toggle Histories
```

The configuration editor obtains device-type metadata from the firmware registry.

It does not independently define the supported device architecture.

Integrated device pairing is a separate management operation preceding configuration persistence.

The pairing interface obtains temporary credentials through the appropriate device adapter and optionally transfers them to the browser editor. It does not bypass or modify the configuration save and activation pipeline shown above.

See Section 13.2.1 for the pairing architecture.

### 2.2 Cooperative maintenance

```text
                    main.py Scheduler
                            |
         +------------------+------------------+
         |                  |                  |
         v                  v                  v
    Physical Poll      Action Queue       Adapter Poll
         |                  |                  |
         v                  v                  v
    GPIO Events       Eligible Command    Session Maintenance
                                          Release Handling
                                          Receive Draining

         +------------------+------------------+
         |                  |                  |
         v                  v                  v
    Management HTTP     OLED Poll         Sleep Manager
    CONFIG only         Display State     Power Policy
```

Adapter maintenance continues independently of queue depth.

For example, a Roku volume key may require release and an LG SSAP request may require response processing after ordinary queued work has completed.

This maintenance is not a second action queue.

### 2.3 Architectural invariants

- Hardware drivers detect electrical events.
- Physical coordination translates events into generic actions.
- Configuration owns device identity, destinations, and command definitions.
- The device-type registry owns protocol compatibility and availability metadata.
- The dispatcher owns action admission, sequencing, eligibility, and cancellation.
- The adapter coordinator owns execution selection and adapter lifecycle coordination.
- Individual adapters own protocol-specific behavior.
- Shared transports own reusable networking mechanisms and their connection resources; device adapters retain device-specific protocol and application policy.
- Browser and physical inputs share the same dispatcher and queue.
- Active validated RAM configuration is authoritative.
- Changed configuration saves invalidate obsolete pending work.
- Physical releases retain the context of their original presses.
- External equipment owns actual power, volume, playback, and input state.
- Missing optional hardware must not disable the core application.
- Management HTTP is not required for ordinary physical remote operation.

**No duplicate command pipelines. No second queue. No manufacturer-specific networking logic in GPIO drivers.**

---

## 3. Firmware Component Ownership

| Component | Responsibility |
|---|---|
| `firmware/boot.py` | Boot-time filesystem ownership |
| `firmware/code.py` | CircuitPython application entry |
| `firmware/clonker/main.py` | Initialization, operating modes, cooperative scheduler |
| `firmware/clonker/device_config.py` | Config v5 validation, active RAM state, revisions, persistence |
| `firmware/clonker/actions.py` | Action dispatcher, Dumb Queue™, sequencing, cancellation |
| `firmware/clonker/devices/device_types.py` | Central device-type registry |
| `firmware/clonker/devices/device_adapters.py` | Adapter selection, cache, execution, lifecycle coordination |
| `firmware/clonker/devices/denon.py` | Persistent Denon TCP command transport and recognized command translation |
| `firmware/clonker/devices/roku.py` | Roku ECP command recognition, transport selection, ordinary taps, button holds, volume holds and release recovery |
| `firmware/clonker/devices/lg_webos.py` | LG SSAP and pointer behavior, authentication, registration messages, pairing interface, response tracking and session-retention policy |
| `firmware/clonker/devices/lg_webos_pairing.py` | Temporary LG pairing sessions, cooperative approval processing, credential extraction and explicit handoff |
| `firmware/clonker/net/websocket.py` | Shared WS/WSS establishment, framing, readiness-based receive maintenance, protocol handling, and resource retirement |
| `firmware/clonker/net/wake_on_lan.py` | Temporary UDP socket and Wake-on-LAN magic packet transmission |
| `firmware/clonker/net/http_transport.py` | Shared bounded outbound HTTP, one-shot requests, persistent connection instances, response processing and resource retirement |
| `firmware/clonker/net/web.py` | CONFIG-mode management HTTP |
| `firmware/clonker/net/web_diag.py` | Management HTTP connection diagnostics |
| `firmware/clonker/controls/pins.py` | GPIO assignments |
| `firmware/clonker/controls/buttons.py` | Debounced momentary button driver |
| `firmware/clonker/controls/selectors.py` | Physical room selector |
| `firmware/clonker/controls/encoders.py` | Reusable quadrature encoder driver |
| `firmware/clonker/controls/physical.py` | Physical coordination, action mapping, hold gestures |
| `firmware/clonker/controls/switches.py` | Operating-mode switch handling |
| `firmware/clonker/system/clock.py` | UTC reference and monotonic timing |
| `firmware/clonker/system/logger.py` | Serial diagnostics |
| `firmware/clonker/system/perf.py` | Shared performance instrumentation |
| `firmware/clonker/system/sleep_manager.py` | Software sleep and wake policy |
| `firmware/clonker/system/flight_recorder.py` | Diagnostic snapshots and registered transport providers |
| `firmware/clonker/display/oled.py` | Deferred OLED rendering, acknowledgment, idle behavior |
| `firmware/clonker/www/index.html` | Embedded configuration editor |
| `firmware/clonker/www/remote.html` | Embedded Test Remote |
| `firmware/clonker/legacy/` | Historical implementations |
| `firmware/tests/` | Standalone experiments and regression tests |
| `recipes/` | Hosted configuration recipe library |

Active configuration module filenames no longer contain schema-version suffixes.

The configuration schema version remains explicit in the JSON and configuration engine.

### 3.1 Separation of responsibilities

Reusable hardware drivers should know only what is necessary to interpret their inputs.

The encoder driver understands quadrature transitions, not receiver volume.

The button driver understands debounced press and release events, not equipment power.

The room selector understands physical position, not device protocols.

Physical coordination assigns application meaning to those events.

Configuration defines the intended command.

The dispatcher schedules it.

The adapter delivers it.

**Reusable hardware mechanisms; simple application-specific state.**

---

## 4. Operating Modes

The Clonker has two independent operating-mode dimensions.

### 4.1 SERVICE / DEVICE — GP17

| Electrical state | Mode | Filesystem writer |
|---|---|---|
| Open / HIGH | SERVICE | USB host |
| Grounded / LOW | DEVICE | Pico firmware |

GP17 is evaluated by `boot.py`.

Changing filesystem ownership requires a full power cycle.

A CircuitPython Ctrl+D soft reboot does not reproduce the boot-time ownership decision.

### 4.2 CONFIG / RUN — GP18

| Electrical state | Mode | Management HTTP |
|---|---|---|
| Open / HIGH | RUN | Disabled |
| Grounded / LOW | CONFIG | Enabled, port 9090 |

GP18 is evaluated while the application runs.

The mode can change without rebooting.

The Dumb Queue™ continues operating in both modes.

### 4.3 Valid combinations

| Filesystem mode | Application mode | Behavior |
|---|---|---|
| SERVICE | CONFIG | Browser inspection and action testing; persistent browser saves disabled |
| SERVICE | RUN | USB owns filesystem; management listener disabled |
| DEVICE | CONFIG | Browser management and persistent configuration saves enabled |
| DEVICE | RUN | Normal physical remote operation |

Neither switch is an equipment power command.

The physical Power Toggle is a configured fundamental action, not a Pico power switch.

See [Operating Modes](OPERATING_MODES.md) for operating procedures.

---

## 5. Configuration Architecture

The active configuration is **Clonker Config v5**, stored as JSON.

The deployed primary configuration is:

```text
/clonker/device_config.json
```

Each configured room contains:

- A stable room identifier.
- A display name.
- Three typed device records.
- Fourteen fundamental action definitions.
- An ordered collection of optional Custom Actions.

One to three rooms may be configured.

The physical selector recognizes all three room positions independently of configuration availability.

The running Pico's configuration may be newer than the configuration stored in the source repository.

Firmware deployment must not casually overwrite the user's active configuration.

### 5.1 Stable device slots

| Stable ID | Editor role label |
|---|---|
| `device-1` | TV |
| `device-2` | AVR |
| `device-3` | Streaming |

The role labels are organizational conveniences, not device-type restrictions.

Any configurable device type may occupy any of the three slots.

Actions explicitly identify their target device slot.

A room's physical volume encoder does not need to know whether volume is controlled by a Denon receiver, Roku, or LG television adapter.

### 5.2 Typed devices

Config v5 replaces the earlier endpoint-only device representation with explicit typed records.

Example:

```json
{
  "type": "roku",
  "endpoint": "192.168.50.28:8060"
}
```

The device type identifies the intended protocol family.

The endpoint identifies the destination.

Additional attributes may be defined by the device-type registry.

For example, an LG webOS device record includes a client key.

Device identity is no longer inferred solely from command-path signatures.

### 5.3 Central device-type registry

**Module:** `clonker/devices/device_types.py`

The registry defines:

- Stable type identifiers.
- Display labels.
- Runtime availability.
- Suggested default ports.
- Supported command kinds.
- Device-specific attributes.
- Pairing capability.

| Device type | Command kinds | Current status |
|---|---|---|
| `generic-http` | HTTP, Wake-on-LAN | Operational |
| `denon` | HTTP, Wake-on-LAN | Operational |
| `roku` | HTTP, Wake-on-LAN | Operational |
| `lg-webos` | SSAP, Pointer, Wake-on-LAN | Operational on tested equipment |
| `apple-tv` | None | Future |
| `fire-tv` | None | Future |

The registry is lightweight metadata.

It does not import operational adapters, establish connections, or execute commands.

Both firmware validation and browser presentation use this shared metadata.

Command compatibility and runtime availability are separate concepts.

A structurally valid LG device record may contain a blank or placeholder client key; authenticated execution requires a usable key.

### 5.4 Protocol-aware command objects

Every Config v5 command explicitly declares its protocol kind.

HTTP example:

```json
{
  "kind": "http",
  "method": "POST",
  "path": "/keypress/Home"
}
```

LG SSAP example:

```json
{
  "kind": "ssap",
  "uri": "ssap://audio/setMute",
  "payload": {
    "mute": true
  }
}
```

LG pointer example:

```json
{
  "kind": "pointer",
  "button": "HOME"
}
```

SSAP and pointer commands are operational on both the Sunroom LG G1 using WS and the Den LG C6H using WSS.

Wake-on-LAN example:

```json
{
  "kind": "wake-on-lan",
  "mac": "02:00:00:00:00:00",
  "broadcast": "192.168.50.255",
  "port": 9
}
```

Wake-on-LAN is available for either Power Toggle direction and Custom Action steps on all operational device types. It requires neither a device endpoint nor an authentication key. The example MAC is a synthetic placeholder.

The dispatcher handles command objects without requiring manufacturer-specific command syntax in physical controls.

### 5.5 Room availability and intentional no-ops

An unconfigured room and a configured room with blank endpoints are distinct conditions.

Neither causes actions to fall back to another room.

Blank fundamental commands and blank device endpoints are valid configuration.

The ordinary action path treats blank commands and missing required endpoints as intentional no-ops. Wake-on-LAN is endpoint-independent.

The physical hold path also checks for blank commands and endpoints before admitting specialized hold work.

Custom Action steps require nonblank commands.

### 5.6 Active RAM configuration

At startup, the configuration engine loads and validates the persisted JSON.

The validated configuration becomes the authoritative active RAM snapshot.

Runtime action execution does not reread or revalidate the entire configuration for every command.

The browser editor is a client of the configuration engine, not a separate source of truth.

### 5.7 Configuration activation

Configuration activation is distinct from configuration validation.

For a changed save:

1. Validate the proposed configuration.
2. Check revision and disk consistency.
3. Prepare the replacement adapter cache.
4. Complete verified persistence.
5. Retire existing adapter sessions.
6. Publish the replacement cache and validated configuration.
7. Reset physical configuration-dependent state.
8. Clear pending actions and reset toggle histories.

Session retirement is best-effort cleanup.

A cleanup warning does not invalidate an otherwise successfully persisted configuration.

Preparing a replacement cache does not publish it prematurely.

A rejected save preserves the active configuration and routing state.

An unchanged save preserves existing sessions, pending work, and toggle histories.

See [Configuration, Persistence & Recovery](CONFIGURATION.md) for exact schema, revision, persistence, and recovery rules.

---

## 6. Validation Boundaries and Memory Discipline

**Validate at trust boundaries, not repeatedly throughout the application.**

This is a fundamental architectural requirement for the memory-constrained CircuitPython platform.

Full configuration validation constructs normalized objects and can create substantial temporary allocation pressure.

Repeated validation of already trusted configuration is neither necessary nor free.

### 6.1 Appropriate validation boundaries

Full validation belongs at boundaries such as:

- Loading configuration from storage.
- Accepting a proposed configuration from the browser.
- Checking an existing primary file for unexpected changes.
- Importing or preparing configuration examples for deployment.

The runtime dispatcher and physical-control paths should consume already validated data.

### 6.2 Efficient runtime access

The configuration engine exposes lightweight accessors, including:

- `has_room()`
- `action_details()`
- `custom_action_details()`
- `custom_actions_for_room()`
- `resolve_device()`
- `resolve_endpoint()`
- `command_is_blank()`

Internal configuration references returned by these accessors must be treated as read-only.

Do not reconstruct an entire validated configuration merely to inspect a room, select a Custom Action, or resolve an equipment command.

Use an independent configuration copy only where the consumer actually requires one.

### 6.3 Serialization and persistence

The configuration engine distinguishes between:

- Validating untrusted configuration.
- Serializing already validated configuration.
- Comparing validated configuration objects.
- Verifying persisted bytes.

These are separate operations.

Exact byte verification of a file containing already validated serialized data does not require reconstructing the entire configuration again.

Temporary and installed file verification therefore uses bounded byte comparisons.

### 6.4 Explicit garbage collection

The production save pipeline includes intentional garbage collection boundaries:

1. At save entry.
2. After incoming validation and serialization, before loading the existing primary.

These boundaries reclaim temporary objects before subsequent allocation-intensive work.

They are production behavior, not temporary debugging instrumentation.

Do not remove them without regression testing.

### 6.5 Lessons from Chapters 8 and 12

Chapter 8 identified repeated configuration validation as the cause of substantial physical polling execution overhead.

Lightweight accessors eliminated unnecessary reconstruction of trusted configuration in those paths.

Chapter 12 identified similar allocation pressure during configuration persistence.

Reducing redundant validation, serialization, and file reconstruction, together with explicit garbage collection, substantially improved repeated-save reliability.

The observed behavior does not establish a memory leak in CircuitPython's JSON library or other system libraries.

The intermittent management socket-send stall remains a separate unresolved issue.

### 6.6 Configuration-time preparation

Chapter 21 extended the existing validation and
allocation discipline through configuration-time
preparation and caching.

The production implementation reduces unnecessary
runtime validation, full configuration copying,
revision calculation and CONFIG response serialization.

Prepared LG registration and SSAP payload components
are constructed through the existing configuration
lifecycle rather than repeatedly during ordinary
command execution.

Prepared adapter data is built before activation
and published with the corresponding validated
configuration state.

The active configuration remains the authoritative
source of device identity, credentials and command
intent.

Prepared data is a derived representation, not an
independent configuration authority.

Configuration changes must invalidate or replace
dependent prepared data through the established
activation process.

Runtime request identifiers and other genuinely
dynamic command components remain runtime data.

This approach moves avoidable allocation and
processing away from latency-sensitive execution
without introducing a second configuration schema
or configuration manager.

**Correctness does not require repeatedly proving that unchanged, already validated data is valid.**

---

## 7. Fundamental Actions and Custom Actions

### 7.1 Fundamental actions

Each configured room defines fourteen stable fundamental action IDs.

| Category | Actions |
|---|---|
| Volume | `volume-up`, `volume-down`, `mute-toggle` |
| Navigation | `nav-up`, `nav-down`, `nav-left`, `nav-right`, `select` |
| Shortcuts | `back`, `home` |
| Playback | `play-pause`, `skip-back`, `skip-forward` |
| Power | `power-toggle` |

The action vocabulary is independent of equipment protocols.

Each ordinary fundamental action identifies a target device and one protocol-aware command object.

### 7.2 Power and mute toggles

Power and mute toggles define independent ON and OFF command objects.

The dispatcher maintains volatile next-direction histories keyed by room and action.

Unknown history begins with the configured ON command.

History advances after successful execution. For LG SSAP and Wake-on-LAN, this means successful transmission, not confirmation of equipment state.

Immediate failures and intentional no-ops do not advance it. A subsequent asynchronous LG failure does not roll back history already advanced.

A reboot or successful changed configuration save resets the histories.

This is last-successful-command direction tracking, not equipment-state discovery.

External remotes, HDMI-CEC, and manual equipment controls may independently change actual equipment state.

### 7.3 Custom Actions

Custom Actions are named, ordered sequences configured per room.

Each step specifies:

- A target device.
- A protocol-aware command.
- A wait following successful completion.

A Custom Action occupies one Dumb Queue™ task while progressing through its steps.

Waits use monotonic deadlines.

Other eligible actions may execute during those waits.

Custom Action steps resolve through their configured device types.

Existing Denon and Roku HTTP Custom Action steps retain ordinary single-command generic HTTP execution.

They do not implicitly acquire fundamental-action hold or repeat behavior.

LG SSAP and pointer steps use the LG adapter; Wake-on-LAN steps use the shared UDP transport. SSAP step waits begin at successful transmission rather than acknowledgement.

There is no branching engine, macro thread, rollback system, nested workflow engine, or independent Custom Action queue.

### 7.4 Stable Custom Action identity

Custom Action identifiers are independent of their display names and list positions.

Renaming or reordering an action does not change its identity.

The browser generates identifiers for new actions automatically and displays them read-only.

Existing identifiers are preserved.

Firmware validation requires uniqueness within each room.

---

## 8. The Dumb Queue™

**Module:** `clonker/actions.py`

The Dumb Queue™ is the single execution pipeline for physical and browser actions.

Its responsibilities are:

1. Validate action admission.
2. Maintain bounded pending work.
3. Determine eligible commands.
4. Preserve applicable ordering.
5. Resolve commands from active configuration.
6. Coordinate adapter readiness and execution.
7. Advance Custom Action steps.
8. Cancel pending work following execution failures.

### 8.1 Capacity and task representation

The queue holds up to 128 entries.

Supported task categories include:

- Fundamental actions.
- Custom Action sequences.
- Explicit physical-button hold events.

Ordinary fundamental actions use stable room and action identifiers.

Custom Actions use room-specific identifiers and compact step state.

Ordinary commands are resolved when eligible rather than copied into every queue entry.

Explicit hold events preserve their original validated device and command references.

This prevents a release from being redirected by a later room selection.

### 8.2 Eligibility and ordering

The queue scans pending work in admission order
for eligible execution opportunities.

A task waiting for a future deadline does not
block immediate eligible work.

An eligible operation that cannot yet complete
may remain pending for subsequent continuation.

Later independent eligible commands may proceed.

Queue admission order does not guarantee global
completion order.

The current implementation conservatively limits
additional same-device-type execution within a
dispatcher pass when an earlier operation of that
type cannot proceed.

Explicit resource ownership prevents unrelated
commands from advancing an incomplete LG or
Roku operation.

At most one queued command or Custom Action step
completes per action poll, although multiple
incomplete operations may receive servicing
opportunities.

Applicable protocol and application dependencies
remain important.

Unnecessary ordering restrictions should be
removed rather than replaced with increasingly
complicated ordering machinery.

See Section 12.8 for the cooperative continuation
architecture.

### 8.3 Custom Action progression

After successful completion of a nonfinal step:

1. Advance the step index.
2. Calculate the next eligible monotonic deadline.
3. Return the task to pending work.

The configured wait begins after successful completion of the preceding step. For LG SSAP and Wake-on-LAN this is successful transmission.

The final step completes the Custom Action.

Other eligible work may execute while a Custom Action waits.

### 8.4 Physical hold events

Explicit physical holds are additional task types within the existing queue.

They are not a separate execution system.

The physical coordinator determines whether a button gesture requires an ordinary tap, hold start, or hold release.

The adapter translates those events into protocol-specific operations.

### 8.5 Failure policy

An execution exception cancels remaining pending work, including unfinished Custom Actions.

An asynchronous LG request failure also cancels remaining pending work through the dispatcher. Commands already transmitted are not replayed or rolled back; some subsequent commands may already have been transmitted before the failure is detected.

New work may subsequently be admitted.

The queue does not automatically replay uncertain commands.

A failed transport operation may already have reached the equipment.

Blind repetition could duplicate the intended action.

Adapter-specific release cleanup is a separate safety responsibility.

**One failed external command cancels pending work, not the remote itself.**

### 8.6 Queue state versus adapter state

The queue owns pending action state.

An adapter may own transport and protocol state.

Examples:

- Denon owns one persistent TCP socket, its associated readiness poller, a bounded receive buffer, and independent command-pacing and receive-maintenance deadlines.
- Roku owns ECP held-key state, transport selection policy, and a persistent HTTP connection instance.
- The shared HTTP transport owns temporary one-shot sockets and the socket resources associated with each persistent connection instance.
- LG owns authenticated control and pointer sessions and bounded pending response metadata; the shared WebSocket connection objects own their transport resources.
- The LG pairing helper owns temporary pairing session state and credential handoff, using the LG adapter's connection and retirement mechanisms.
- Wake-on-LAN owns only a temporary UDP socket during transmission.

Chapter 18 additionally distinguishes incomplete
operation ownership from established session
ownership.

TCPConnector owns an incomplete raw connection
until successful transfer or retirement.

TLSStream owns the resources required for
incremental encrypted operations.

HTTPTransaction owns an incomplete HTTP request.

A PersistentConnection owns either its idle
reusable socket or its active transaction.

WebSocketConnector owns incomplete WebSocket
establishment until successful connection transfer.

The LG and Roku adapters associate incomplete
operations with their initiating command identity.

Independent maintenance operations retain their
own applicable ownership.

The dispatcher retains application task identity
without adopting the underlying protocol state.

Such state does not constitute permission to create another action queue.

---

## 9. Device Adapter Architecture

**Module:** `clonker/devices/device_adapters.py`

The adapter coordinator separates configured command intent from protocol-specific execution.

Adapter selection uses:

- Explicit device type.
- Command kind.
- Action context.
- Recognized command mappings where specialization is appropriate.

A generic HTTP device does not acquire Roku or Denon specialization merely because its command path resembles one of their commands.

### 9.1 Operational adapter matrix

| Execution path | Purpose |
|---|---|
| `generic-http` | Ordinary configured HTTP GET/POST commands |
| `denon-tcp` | Recognized Denon Fundamental Action and Custom Action commands |
| `roku-volume-hold` | Encoder-driven Roku volume holds |
| `roku-button-tap` | Persistent Roku navigation and skip taps |
| `roku-tap` | Persistent ordinary Roku Home, Back, Select, Play/Pause and Mute taps without physical hold behavior |
| `roku-button-hold` | Explicit Roku navigation and skip holds |
| `lg-webos` | Authenticated SSAP and pointer commands |
| `wake-on-lan` | UDP magic packets for power and Custom Actions |

The original five paths were exercised on physical equipment during Chapter 12. Chapter 13 hardware-tested LG and Wake-on-LAN on the Sunroom G1.

### 9.2 Specialized command recognition

Recognized Denon HTTP mappings eligible for native TCP execution:

```text
GET /goform/formiPhoneAppDirect.xml?MVUP
GET /goform/formiPhoneAppDirect.xml?MVDOWN
GET /goform/formiPhoneAppDirect.xml?MUON
GET /goform/formiPhoneAppDirect.xml?MUOFF
GET /goform/formiPhoneAppDirect.xml?MSQUICK1
GET /goform/formiPhoneAppDirect.xml?MSQUICK2
GET /goform/formiPhoneAppDirect.xml?MSQUICK3
GET /goform/formiPhoneAppDirect.xml?MSMOVIE
```

Chapter 20 extends Denon specialization to recognized Fundamental Action and Custom Action commands.

The Denon adapter owns the translation table and the `DENON_EXTENDED_TCP` eligibility switch.

The adapter coordinator selects the execution path without modifying the configured command representation.

Recognized Denon commands are evaluated before the generic HTTP Custom Action fallback.

No new configuration command kind is required.

Unrecognized compatible commands retain generic HTTP execution.

An uncertain native TCP transmission is not automatically replayed through HTTP.

Recognized Roku fundamental volume mappings:

```text
POST /keypress/VolumeUp
POST /keypress/VolumeDown
```

Recognized Roku navigation and skip mappings:

```text
POST /keypress/Up
POST /keypress/Down
POST /keypress/Left
POST /keypress/Right
POST /keypress/Rev
POST /keypress/Fwd
```

Recognized Roku ordinary fundamental tap mappings:

| Action ID | HTTP command |
|---|---|
| `home` | `POST /keypress/Home` |
| `back` | `POST /keypress/Back` |
| `select` | `POST /keypress/Select` |
| `play-pause` | `POST /keypress/Play` |
| `mute-toggle` | `POST /keypress/VolumeMute` |

Ordinary tap specialization requires a matching fundamental action context, HTTP method, and configured command path.

These commands select `roku-tap`, rather than the hold-capable `roku-button-tap` execution path.

Roku Power and configured HTTP Custom Action steps retain generic HTTP execution. Compatible commands that do not match the ordinary tap specialization also retain generic HTTP execution.

Specialization additionally requires the appropriate explicitly configured device type.

Unrecognized compatible HTTP commands use ordinary generic HTTP.

Disabled device types must not silently fall back to generic HTTP.

Wake-on-LAN is selected by command kind before manufacturer-specific routing, after device availability and compatibility checks. LG SSAP and pointer commands select the LG adapter.

### 9.3 Adapter cache

Specialized fundamental selections are cached by:

```text
(room_id, action_id)
```

Physical hold selections use separate keys:

```text
("hold", room_id, action_id)
```

The cache is derived from validated configuration.

It is not persisted in the JSON.

It does not contain authoritative equipment state.

A replacement cache is prepared before changed configuration persistence.

Publication occurs during successful configuration activation.

Recognized ordinary Roku taps use the `roku-tap` execution identifier. They do not acquire physical hold cache entries.

Only the existing hold-capable Roku button selections participate in native physical hold caching.

Toggle commands remain dynamically resolved using the selected ON or OFF command. A recognized Roku Mute command may therefore use persistent HTTP without introducing a separate toggle cache entry.

### 9.4 Execution interface

The coordinator exposes protocol-neutral responsibilities for:

- Resolving an execution path.
- Preparing and publishing adapter selections.
- Checking adapter readiness.
- Executing an ordinary command.
- Executing a supported physical hold event.
- Polling adapter maintenance.
- Canceling active protocol state.
- Closing transport resources.

Ordinary execution receives the typed device record and protocol-aware command object.

The coordinator delegates protocol-specific work to the appropriate adapter or transport.

### 9.5 Adapter lifecycle

Adapter maintenance may continue when no queue command is ready.

Examples include:

- Releasing a Roku volume hold.
- Retrying a failed key release.
- Performing independently paced, readiness-based Denon TCP receive maintenance and retiring failed connections.
- Processing bounded LG SSAP responses and retiring failed or idle LG sessions.
- Retiring idle or obsolete transport resources.

Changed configuration activation retires existing adapter sessions.

This prevents old session state from silently surviving a changed endpoint, device type, or credential update.

Cleanup is best effort.

A network failure can prevent confirmation that a remote key or session was successfully released.

Adapter-specific recovery must remain bounded.

Chapter 14 verified that failed Roku physical-button
releases can exhaust their recovery attempts and clear
local hold state without indefinitely monopolizing
adapter maintenance.

Abandoning local release state does not establish
that the equipment received the corresponding keyup.

Application survivability takes precedence over
indefinite attempts to restore remote equipment state.

### 9.6 Architectural intent

**Specialize where necessary. Keep the common architecture simple.**

A new protocol should extend the existing adapter architecture rather than require changes to every physical input or introduce another action executor.

---

### 9.7 Adapter-specific adaptive behavior

Chapter 17 extends the specialized volume adapters
with nonlinear adaptation to human rotary gestures.

The shared action execution path conveys the
original accepted encoder event observation timestamp.

The individual adapter determines how to interpret
that timing information.

| Responsibility | Owner |
|---|---|
| Electrical encoder transition decoding | Encoder driver |
| Generic action creation | Physical coordinator |
| Event admission and observation timestamp | Shared action queue |
| Ordered action execution | Shared dispatcher |
| Device-specific gesture interpretation | Device adapter |
| Roku adaptive native hold duration | Roku adapter |
| Denon adaptive transmission pacing | Denon adapter |
| Native command repetition | Equipment, where applicable |

Roku adapts its native volume hold duration
between 60 and 200 ms.

Denon adapts its minimum command transmission
interval between 25 and 50 ms.

The two algorithms intentionally differ because
their underlying equipment control mechanisms
differ.

Both retain bounded gesture history and reset
that history when it no longer represents the
current interaction.

The shared dispatcher does not calculate adaptive
hold durations or transmission pacing.

Shared transport modules do not interpret human
gestures.

The existing Config v5 schema remains unchanged.

No additional application command queues are
introduced.

**Fast to Adapt. Fast to Forget.**

**Standardize the plumbing. Personalize the behavior.**

---

## 10. Operational Protocol Responsibilities

### 10.1 Denon TCP

**Module:** `clonker/devices/denon.py`

The Denon adapter:

- Extracts the receiver host from the configured endpoint.
- Uses native TCP port 23 for recognized Denon commands.
- Maintains one persistent receiver connection and its associated readiness poller.
- Reuses an existing connection without repeatedly parsing and validating an unchanged endpoint.
- Owns the recognized HTTP-to-native-TCP command translation table.
- Uses preallocated native command payloads.
- Enforces cooperative adaptive volume pacing between 25 and 50 ms.
- Applies standard 50 ms pacing to other recognized commands and resets volume gesture history.
- Services incoming receiver status independently at cooperative 50 ms intervals.
- Checks socket readiness before attempting bounded, nonblocking receives.
- Explicitly detaches and retires its socket and poller on connection replacement, applicable lifecycle transitions, or transport failure.
- Retains HTTP compatibility through the generic HTTP execution path for unrecognized commands.

Command pacing and receive maintenance are independent
scheduling policies.

Receive maintenance retains its fixed 50 ms interval.

Volume command pacing uses a nominal 50 ms interval
with adaptive reduction toward a 25 ms minimum during
rapid encoder rotation.

The adapter derives pacing from observed encoder
detent timing rather than delayed transport execution
timing.

Direction reversal, inactivity and invalid observation
timing restore conservative behavior.

The adapter preserves one volume command per accepted
detent and does not synthesize additional commands.

Successful command transmission establishes the next pacing deadline without requiring an immediate receive operation.

The adapter does not maintain a pool of simultaneous receiver connections. Selecting another room does not by itself require retiring the active Denon connection. Connecting to a different Denon receiver replaces the existing connection.

Connection establishment retains local ownership of the socket and poller until both resources are successfully initialized. Retirement detaches active ownership before independently attempting resource cleanup.

The adapter does not interpret receiver responses as authoritative equipment state.

Receive draining supports persistent connection reliability, but unnecessary receive attempts and expected empty-read exceptions are avoided through readiness-based maintenance.

A successful TCP write does not prove that the receiver executed the command.

Transport failures retire the affected connection. A subsequent explicitly requested command can establish a fresh connection without rebooting the Clonker. Failed or uncertain transmissions are not automatically replayed.

Chapter 17 applied defensive transport principles without prematurely extracting a shared TCP establishment abstraction.

Chapter 18 subsequently demonstrated sufficient common requirements to introduce TCPConnector.

The Denon adapter now uses the shared connector for incomplete TCP establishment while retaining its own persistent receiver session, volume pacing, command transmission, receive maintenance, and equipment-specific behavior.

See [Firmware, Network & Clock](FIRMWARE_NETWORK.md) for implementation details and measured performance, and [Device Adapter Design](DEVICE_ADAPTER_DESIGN.md) for the underlying engineering principles.

### 10.2 Roku persistent taps

**Module:** `clonker/devices/roku.py`

Recognized Roku navigation and skip taps use persistent HTTP where available.

Chapter 17 expanded persistent eligibility to recognized Home, Back, Select, Play/Pause, and Mute commands.

Ordinary taps remain distinct from hold-capable navigation and skip taps. Expanding transport eligibility does not introduce new physical hold gestures.

The Roku adapter selects the transport policy and owns a shared HTTP persistent connection instance. The shared transport implements connection establishment, reuse, response processing, and resource retirement.

The current Roku reuse window remains one second.

Live equipment testing has demonstrated that reusing an established connection typically avoids approximately 100 ms of connection-establishment overhead.

Persistent transport behavior does not change the generic fundamental action vocabulary or the Dumb Queue™.

### 10.3 Roku held-volume

In hold mode, the Roku volume adapter converts repeated encoder detents into temporary ECP key holds.

Its responsibilities include:

- Starting a hold on the first detent.
- Extending same-direction holds without additional HTTP requests.
- Releasing after inactivity.
- Releasing before direction reversal.
- Bounding maximum hold duration.
- Retaining unresolved release state after failures.
- Pacing release retries.
- Participating in cancellation and shutdown cleanup.

The release-retry mechanism is a specialized safety measure.

It is not a general command replay policy.

#### Chapter 18 experimental volume policies

The adapter provides three internal volume-control
strategies:

- Individual HTTP keypress commands.
- Simulated native holds with fixed braking.
- Simulated native holds with adaptive braking.

All three use the same cooperative HTTP
transport infrastructure.

The strategy selection remains an internal
adapter policy rather than a configuration
schema extension.

Individual keypress mode preserves one network
command per admitted detent.

Hold modes avoid unnecessary network commands
through local same-direction extensions.

The standalone HTTP experiments demonstrated
that the shared transport operates close to
the observed raw socket baseline.

Rapid rotation can nevertheless generate
individual keypress commands faster than the
serial HTTP connection can complete them.

This produces queue-related stopping skid
and reversal delay.

The preferred volume behavior remains under
investigation.

The shared dispatcher does not implement the
volume braking algorithm.

### 10.4 Roku physical-button holds

The six physical navigation and skip buttons support tap and hold gestures.

The physical coordinator owns gesture interpretation.

The Roku adapter owns ECP keydown and keyup execution.

The adapter maintains separate state for encoder-driven volume holds and explicit physical-button holds.

Both hold mechanisms retain sufficient local state to attempt bounded release recovery when a keydown transmission has an uncertain outcome.

Volume release maintenance, physical-button release maintenance, and persistent HTTP connection maintenance are serviced independently. Failure in one maintenance path must not prevent the remaining paths from receiving their maintenance opportunity.

A maximum hold safety limit protects against indefinitely held remote keys.

Network failures can still create uncertainty about remote key state. Exhausting bounded release attempts clears local hold state without claiming that the remote device received the corresponding keyup.

### 10.5 Shared outbound HTTP transport

**Module:** `clonker/net/http_transport.py`

The shared HTTP transport provides two bounded outbound request mechanisms:

- One-shot HTTP GET/POST requests.
- Reusable persistent HTTP connections.

Both mechanisms share endpoint parsing, request construction, socket-pool access, bounded operation deadlines, partial-send handling, and transport performance instrumentation.

One-shot requests create a temporary connection, process the response status using buffered reads, and retire the socket regardless of the request outcome.

One-shot HTTP remains appropriate for:

- Roku Power commands.
- Unrecognized compatible Roku HTTP command mappings.
- Denon HTTP commands.
- Configured HTTP Custom Action steps.
- Other compatible configured HTTP devices.

Persistent connections are represented by `PersistentConnection` instances.

Each instance owns its socket, endpoint identity, connection activity metadata, reuse policy, and transport diagnostics.

Persistent response processing validates bounded headers and supported response framing, consumes the complete framed response, and determines whether the connection remains eligible for reuse.

Failed or obsolete connections are detached from active state before resource retirement. Cleanup must not depend on successful diagnostic reporting.

The persistent transport does not automatically replay a failed request on a replacement connection.

#### 10.5.1 HTTP responsibility boundaries

| Responsibility | Owner |
|---|---|
| Action admission, ordering, waits and cancellation | Action dispatcher |
| Typed device and command eligibility | Device adapter coordinator |
| ECP command recognition and transport selection | Roku adapter |
| Encoder-driven and physical held-key state | Roku adapter |
| Key-release timing and bounded release recovery | Roku adapter |
| Persistent connection instance and reuse policy selection | Roku adapter |
| HTTP request construction and bounded transmission | Shared HTTP transport |
| Response processing and framing validation | Shared HTTP transport |
| Socket ownership, reuse eligibility and retirement | Shared HTTP transport |
| Transport-level diagnostics | Shared HTTP transport |
| CONFIG-mode inbound HTTP management | Management web server |

The Roku adapter invokes persistent connection maintenance cooperatively, independently of ordinary queued command execution.

The outbound HTTP transport is separate from the inbound management HTTP server. Sharing outbound HTTP mechanisms does not imply sharing management connection ownership or response-processing state.

The transport is intentionally small. It is not a general browser, TLS client, authentication framework, or unrestricted HTTP implementation.

Chapter 17 extracted this common infrastructure because the existing one-shot and persistent paths demonstrated genuine shared requirements.

Chapter 18 extends this architecture with shared TCPConnector establishment and a common cooperative HTTPTransaction engine.

One-shot and persistent HTTP processing use the same transaction machinery. Synchronous compatibility drivers remain available.

Denon TCP, outbound HTTP, and WebSocket establishment share TCPConnector without sharing their equipment-specific session policies.

### 10.6 LG webOS

**Module:** `clonker/devices/lg_webos.py`

The adapter uses authenticated control WebSockets and a separate pointer WebSocket, with one active endpoint/key identity. Session reuse avoids repeated setup for rapid commands. Endpoint or credential changes retire obsolete sessions.

The adapter supports ordinary WebSockets (WS) and secure WebSockets (WSS). Secure sessions use bundled certificate trust material and share an SSL context between the authenticated control and pointer connections.

Idle retirement, endpoint transitions and failure cleanup remain adapter-owned responsibilities. TLS setup does not introduce a separate command execution path or queue.

SSAP requests carry configured URIs and optional JSON payloads. Pointer commands carry configured button names. Native LG hold/release is not implemented.

Successful transmission advances the dispatcher. SSAP request IDs and deadlines remain in bounded adapter metadata until responses arrive. The adapter polls receive data cooperatively; rejection or response timeout retires the session and propagates failure to the dispatcher. Idle transport failures without pending requests do not cancel unrelated queued work.

Chapter 18 advances runtime control and pointer connection establishment cooperatively through the shared TCP, TLS, and WebSocket infrastructure.

Registration, pointer endpoint acquisition, established-session transmission, and individual native TLS operations retain potential synchronous execution boundaries.

This is not a fully nonblocking or preemptible WebSocket implementation.

Chapter 17 introduced an experimental bounded WSS connection recovery policy.

A qualified WSS connection-establishment failure may permit one fresh connection attempt after successful retirement of the failed socket resources, a short settling interval, and garbage collection. The replacement attempt remains within the original setup deadline.

This recovery applies only to selected connection-stage failures before registration or application command transmission. It does not authorize replay of uncertain registration, SSAP, or pointer commands.

Ordinary WS connection behavior remains unchanged.

Connection recovery does not introduce another scheduler, suspend unrelated adapter maintenance through a new operating mode, or create another command queue.

Intermittent cold WSS failures remain unresolved. Controlled HTTP/WSS coexistence experiments have not established a causal relationship between Roku HTTP activity and the observed production WSS failures.

### 10.7 Wake-on-LAN

**Module:** `clonker/net/wake_on_lan.py`

The transport sends one 102-byte magic packet to the configured IPv4 broadcast destination and UDP port using a temporary socket. It closes the socket after the attempt. Successful transmission is not a wake acknowledgement. There are no automatic retries, persistent sessions or response tracking.

### 10.8 Why these paths coexist

Recognized Denon volume, mute, Quick Select and sound mode commands benefit from persistent native TCP.

Roku volume benefits from minimizing HTTP requests during repeated encoder movement.

Roku navigation benefits from persistent taps and explicit keydown/keyup behavior.

Ordinary commands remain well served by bounded generic HTTP.

LG benefits from authenticated session reuse and asynchronous SSAP response processing. Wake-on-LAN provides a separate endpoint-independent wake mechanism.

The architecture allows these approaches to coexist without changing physical controls or creating separate execution pipelines.

See [Firmware, Network & Clock](FIRMWARE_NETWORK.md) for detailed transport behavior and timing parameters.

---

## 11. Physical Controls

The physical interface consists of:

- A three-position room selector.
- A rotary volume encoder with push-to-mute.
- A rotary Custom Action encoder with push-to-run.
- Four directional navigation buttons.
- Select, Home, and Back.
- Skip Back, Play/Pause, and Skip Forward.
- A guarded momentary Power Toggle.
- Operating-mode controls.
- OLED feedback.

### 11.1 GPIO assignments

| GPIO | Function |
|---|---|
| GP2 | Momentary Power Toggle |
| GP3 | Room selector — Room 1 |
| GP4/GP5 | OLED I²C |
| GP6 | Room selector — Room 2 |
| GP7 | Room selector — Room 3 |
| GP8/GP9 | Volume encoder A/B |
| GP10 | Volume encoder push-to-mute |
| GP11/GP12 | Custom Action encoder A/B |
| GP13 | Custom Action encoder pushbutton |
| GP14 | Navigation Up |
| GP15 | Navigation Down |
| GP16 | Navigation Left |
| GP17 | SERVICE/DEVICE |
| GP18 | CONFIG/RUN |
| GP19 | Navigation Right |
| GP20 | Select / OK |
| GP21 | Back |
| GP22 | Home |
| GP26 | Skip Back |
| GP27 | Play/Pause |
| GP28 | Skip Forward |

`controls/pins.py` is the source of truth for assignments.

GPIO assignment, electrical detection, and complete application behavior are separate verification milestones.

See [Hardware Design](HARDWARE_DESIGN.md) for physical construction and wiring.

### 11.2 Room selection

The physical selector recognizes three stable positions.

Invalid transitional readings do not replace the last valid room.

The selector changes room context.

It does not dispatch an equipment command.

Room availability is determined independently by active configuration.

An unavailable room must never silently redirect commands to another room.

### 11.3 Momentary buttons

The reusable button driver provides debounced press and release events.

The physical coordinator maps button identities to generic fundamental actions.

Most ordinary buttons dispatch on press.

The navigation and skip buttons additionally support specialized tap/hold gestures when the configured device and command permit them.

### 11.4 Rotary volume control

Rotation generates `volume-up` or `volume-down`.

Pressing the shaft generates `mute-toggle`.

The selected room and active configuration determine the target equipment.

The encoder driver does not know whether the command uses Denon TCP, Roku ECP, generic HTTP, LG webOS, or another protocol.

### 11.5 Custom Action encoder

Rotation cycles through the selected room's ordered Custom Actions.

The physical coordinator maintains the selected action index.

Changing rooms resets the selection.

An empty Custom Action list is handled without attempting execution.

Pressing the encoder dispatches the selected action through the shared queue.

The selected action name is also sent to the OLED.

### 11.6 Physical tap/hold interpretation

The four navigation buttons and two skip buttons support Roku tap/hold gestures.

With `NAV_PRESS_FIRST = True`:

1. A debounced press immediately queues an ordinary tap.
2. If the button remains pressed for 250 ms, a hold start is queued.
3. Releasing an active hold queues the matching release.
4. Releasing a short press produces no additional command.

With `NAV_PRESS_FIRST = False`, the original release-first behavior remains available.

A short press dispatches on release, while a sustained press uses hold start and release.

Press-first operation can produce an additional initial movement when a sustained press transitions into a hold.

This was accepted as a practical tradeoff for immediate tap responsiveness.

Compatible commands without specialized hold support, including LG pointer commands, receive one ordinary action rather than an invented repeat mechanism.

### 11.7 Press and release ownership

The physical coordinator captures the original:

- Room identifier.
- Action identifier.
- Validated device record.
- Validated command object.
- Adapter selection.
- Press timing and gesture state.

Changing rooms while a button is held must not redirect its release.

Pending releases retain the original destination and command.

When queue capacity temporarily prevents admission, the physical coordinator retains necessary release context for subsequent admission attempts.

This is physical gesture bookkeeping, not a second execution queue.

### 11.8 Configuration changes

A successful changed configuration save calls the physical coordinator's configuration-change reset.

This clears:

- Outstanding hold gesture state.
- Pending physical releases.
- The Custom Action selection index.

The dispatcher separately clears pending actions and resets toggle histories.

Adapter activation retires obsolete sessions.

These responsibilities work together to prevent an old physical gesture from restarting against outdated configuration.

An unchanged configuration save does not require these resets.

### 11.9 OLED feedback

**Module:** `clonker/display/oled.py`

The SH1106 128×64 OLED operates over I²C.

The display driver owns:

- Initialization.
- Text rendering.
- Single-line and two-line layouts.
- Hardware inversion.
- Refresh pacing.
- Activity tracking.
- Idle display-off.

Physical controls request display changes without performing direct I²C operations.

Implemented feedback includes:

- Selected room and room name.
- `UNASSIGNED` for an unavailable room.
- Selected Custom Action name.
- Custom Action dispatch acknowledgment.
- Volume direction.
- Successful mute-toggle direction.
- Navigation and playback labels.
- Power Toggle dispatch feedback.

Custom Action acknowledgment uses persistent hardware inversion until reset, a new message, or idle sleep.

Repeated identical display requests avoid unnecessary framebuffer refreshes.

Display activity and rendering remain cooperative and separate from network execution.

OLED feedback must not be interpreted as independent confirmation of actual equipment state.

---

## 12. Cooperative Scheduler

**Module:** `clonker/main.py`

The firmware uses a cooperative main loop rather than threads or hardware-interrupt-driven network execution.

The scheduler coordinates:

- Physical GPIO polling.
- Eligible queued actions.
- Adapter maintenance.
- Operating-mode evaluation.
- Management HTTP.
- OLED updates.
- Memory monitoring.
- Sleep policy.
- Brief CircuitPython yields.

### 12.1 Scheduling targets

The established awake-mode scheduling targets include:

| Responsibility | Target |
|---|---:|
| Physical controls | 1 ms |
| Action queue | 2 ms |
| Management HTTP | 1 ms |
| Main-loop yield | 1 ms |

These are scheduling targets, not guaranteed maximum latencies.

The current implementation and its constants remain authoritative.

### 12.2 Physical responsiveness

Rotary encoders generate electrical transitions that must be sampled.

The encoder driver decodes transitions and reports completed movements.

Physical coordination converts those movements into generic actions.

Network execution occurs separately through the queue.

Specialized volume adapters reduce network overhead during rapid rotation.

However, synchronous operations can delay the cooperative scheduler.

The queue cannot reconstruct electrical transitions that were never observed.

### 12.3 Adapter maintenance

The scheduler polls the adapter coordinator even when no queued action is ready.

Roku release handling and Denon receive draining are examples of maintenance that must not depend on queue depth.

LG response processing also runs independently of queue depth. The coordinator returns an adapter/error pair on LG asynchronous failure; the main loop forwards it to `actions.fail_async()` to cancel pending work.

This remains cooperative work within the same application loop.

### 12.4 Performance instrumentation

`system/perf.py` provides shared timing measurements and accumulated statistics.

Instrumentation may measure:

- Physical polling gaps.
- Physical execution.
- Queue execution.
- Adapter maintenance.
- Management HTTP.
- OLED polling.
- Main-loop execution.

Detailed diagnostics should be enabled deliberately.

Excessive logging and instrumentation can themselves affect timing and allocation behavior.

Performance measurements must distinguish execution duration from gaps between scheduler opportunities.

### 12.5 Timing reference

Scheduling deadlines use monotonic time.

Readable wall-clock timestamps are a separate concern.

Adjusting the UTC reference must not shift action deadlines, Custom Action waits, hold timing, or transport pacing.

See [Firmware, Network & Clock](FIRMWARE_NETWORK.md) for current timing implementation details.

### 12.6 Inactive-state efficiency

Chapter 17 reduces unnecessary work in frequently
executed scheduler and physical-control paths.

The action queue exposes an inexpensive pending-work
query independently of its diagnostic snapshot.

Disabled sleep-management behavior is not evaluated
on every awake scheduler iteration.

Inactive physical hold and pending-release collections
are checked before unnecessary timestamp reads or
temporary collection construction.

These changes preserve the existing cooperative
scheduler and shared action execution model.

The objective is to avoid demonstrated unnecessary
work, not to eliminate useful diagnostics or
indiscriminately replace ordinary Python operations.

### 12.7 Chapter 17 experimental foundation

Chapter 17 standalone laboratories demonstrated
that native TCP establishment can be initiated
and subsequently observed through short
nonblocking connection calls.

The original established socket remained usable
for subsequent protocol operations.

The laboratories also demonstrated that an
established raw TCP socket can be wrapped for
TLS and used for encrypted WebSocket negotiation
without an additional SSL connect call.

This permits TCP establishment to be separated
from TLS allocation and negotiation.

However, nonblocking SSL configuration did not
eliminate all significant native operation delays.

Fully cooperative TLS negotiation remains
unqualified.

### 12.8 Cooperative dispatcher continuation

Chapter 18 integrates cooperative TCP establishment
and incremental transport operations into the
production dispatcher.

The architecture retains:

- One CircuitPython interpreter.
- One application scheduler.
- One action dispatcher.
- One Dumb Queue.
- Adapter-owned protocol and transport state.

An admitted operation may progress through several
dispatcher opportunities:

    Accepted application action
              |
              v
    Pending transport establishment
              |
              v
    Transport ready
              |
              v
    Application command transmission
              |
              v
    Applicable response processing
              |
              v
    Application completion

An operation does not necessarily complete during
the dispatcher pass that initiates it.

An incomplete operation remains associated with
its existing queue task.

The dispatcher revisits eligible incomplete work
during subsequent polling opportunities.

Other independent eligible commands may proceed
while an operation remains incomplete.

#### Completion ordering

Admission order does not impose an unconditional
global completion order.

A later independent command may complete before
an earlier pending command.

Necessary local dependencies remain applicable.

Examples include:

- Ordered steps within a Custom Action.
- Ownership of an incomplete HTTP transaction.
- Ownership of incomplete LG session establishment.
- Required hold release before opposing hold start.
- Applicable toggle history and protocol dependencies.

The objective is to preserve demonstrated
dependencies, not to construct a sophisticated
global ordering mechanism.

The current dispatcher uses a conservative
per-pass device-type blocking mechanism.

Its necessity and scope remain subject to
further review.

An incomplete operation's resource ownership
is distinct from a general ordering restriction.

#### Continuation ownership

The initiating queue task provides operation
identity.

The adapter or shared transport retains the
state needed to advance its incomplete operation.

An unrelated command must not accidentally
advance or adopt that operation.

Transport state is not another application queue.

The dispatcher does not duplicate connection
state, TLS state, HTTP parsing state, or
equipment-specific protocol behavior.

#### Cancellation and failure

Cancellation and terminal failure must retire
incomplete command-owned transport operations.

Adapter maintenance may retain independent
cleanup responsibilities, including defensive
Roku key release.

Previously transmitted commands are not
automatically replayed or rolled back.

A command that completed while another operation
was pending remains completed, even if that
pending operation subsequently fails.

Deadlines remain applicable across continuation.

An incomplete operation must not receive an
unlimited new lifetime merely because the
dispatcher revisits it.

Bounded recovery mechanisms may establish
explicitly qualified recovery deadlines.

#### Native execution limitations

Cooperative continuation creates opportunities
for other application work between native calls.

It does not provide preemptive scheduling
inside CircuitPython networking operations.

Native TLS operations may still occupy the
interpreter for extended intervals.

Fully bounded native TLS execution remains
unqualified.

**Cooperative concurrency, not parallelism.**

### 12.9 Chapter 18 HTTP scheduling policy

The interim action dispatcher interval is 2 ms.

Shared HTTP transactions use independent timing
policies for cooperative and synchronous callers.

| Policy | Interval |
|---|---:|
| Action dispatcher | 2 ms |
| Cooperative HTTP retry | 0 ms |
| Synchronous HTTP retry | 2 ms |
| TCP establishment retry | 10 ms |

Zero additional cooperative HTTP retry delay
allows the existing scheduler to determine the
next servicing opportunity.

It does not introduce an unrestricted busy loop
or an independent HTTP scheduler.

The synchronous compatibility drivers retain
explicit retry pacing.

Comparative HTTP testing demonstrated that
cooperative execution can approach the observed
raw blocking transaction duration while
substantially reducing individual native
blocking intervals.

See [Firmware, Network & Clock](FIRMWARE_NETWORK.md)
and Chapter 18 in [Development History](DEVELOPMENT_HISTORY.md)
for measured results and qualification boundaries.

**One Monster. One Dumb Queue.**

---

## 13. Management HTTP and Failure Isolation

The management server is a cooperative, single-client HTTP listener.

It is enabled only in CONFIG mode.

It is not a concurrent web server or an operational dependency of the physical remote.

### 13.1 Responsibility boundaries

| Component | Responsibility |
|---|---|
| `net/web.py` | Listener, request handling, client state, bounded response delivery |
| `net/web_diag.py` | Per-connection diagnostics |
| `main.py` | Operating-mode lifecycle, exception boundaries, listener recovery scheduling |
| `device_config.py` | Configuration validation and persistence |
| `actions.py` | Shared action admission and execution |

Static HTML is streamed from flash in bounded chunks.

Management requests are subject to explicit size and timing limits.

The configuration API returns active configuration together with response-only metadata.

### 13.2 Configuration editor

The Config v5 editor supports:

- Adding and removing configured rooms.
- Stable room identifiers.
- Typed device records.
- Registry-driven device selectors.
- Device-specific attributes.
- Protocol-aware command editing.
- Independent toggle command objects.
- Ordered Custom Actions and steps.
- Stable generated Custom Action identifiers.
- Revision-protected saves.
- Configuration recipe browsing and JSON import.
- Clock tools.
- Access to the Test Remote.

The editor does not silently translate incompatible commands when a device type changes.

The user must resolve incompatible mappings before saving.

LG SSAP, pointer and Wake-on-LAN editing and execution are operational. Client keys can be entered manually or obtained through integrated device pairing.

#### 13.2.1 Integrated device pairing

The Clonker Assisted Paste Utility™ provides a reusable management interface for adapter-owned device pairing.

```text
                 CONFIGURATION EDITOR
                  Unsaved device record
                           |
                           v
                   Generic Pair Dialog
                           |
                    Management HTTP
                           |
                           v
                       net/web.py
                 Temporary Pairing Session
                           |
                           v
                    device_adapters.py
                  Pairing Adapter Lookup
                           |
                           v
                  Device-Specific Adapter
                 Connection / Registration
                  Cooperative Approval RX
                           |
                           v
                        Equipment

                 Acquired Credential
                           |
                    Explicit Handoff
                           |
                           v
                  Editable Client-Key Field
                           |
                      Explicit Save
                           |
                           v
              Existing Configuration Lifecycle
```

Responsibility boundaries:

| Component | Pairing responsibility |
|---|---|
| `www/index.html` | Generic dialog, endpoint validation, sequential status polling, explicit credential insertion |
| `devices/device_types.py` | Pairing capability and device attribute metadata |
| `net/web.py` | Single temporary management session, request routing, polling, expiry and cleanup |
| `devices/device_adapters.py` | Resolve the requested device type to its supported pairing adapter |
| `devices/lg_webos.py` | Public pairing interface, LG-specific connection setup, registration messages, certificate policy and connection retirement |
| `devices/lg_webos_pairing.py` | Temporary pairing session ownership, approval processing, bounded response text, credential extraction and handoff |
| `device_config.py` | Existing configuration validation, persistence and activation following an explicit save |

#### 13.2.2 Pairing adapter contract

The LG adapter implements the initial pairing interface:

| Operation | Responsibility |
|---|---|
| `pair_begin(endpoint)` | Establish the temporary connection and initiate pairing |
| `pair_poll()` | Cooperatively process device responses |
| `pair_ui_status()` | Return browser-facing status and bounded temporary response text |
| `pair_take_client_key()` | Explicitly retrieve the acquired credential |
| `pair_cancel()` | Release temporary session resources and credentials |
| `pair_status()` | Return credential-free diagnostic status |

The management interface owns the temporary session lifetime. The adapter owns protocol-specific approval timing and connection resources.

Connection establishment remains bounded blocking I/O. Waiting for human approval is cooperative.

Only one management pairing session is supported at a time. Configuration saves are rejected while that session remains active.

Leaving CONFIG mode, cancelling, retrieving the credential, or reaching the management session deadline releases temporary pairing data.

#### 13.2.3 Architectural constraints

Pairing is not an action execution path.

- No second action queue.
- No new persisted configuration fields.
- No implicit credential replacement.
- No automatic configuration save or activation.
- No dependency on browser participation for eventual session cleanup.
- No credential-bearing response text in ordinary diagnostic snapshots.

The browser pairing dialog and management session infrastructure are intentionally reusable. Future adapters may adopt this interface where their actual pairing requirements are compatible.

Do not introduce a generalized authentication framework until another implemented protocol demonstrates the need.

### 13.3 Test Remote

The browser Test Remote submits generic room and action identifiers.

It does not independently execute equipment protocols.

Browser actions and physical actions enter the same dispatcher and Dumb Queue™.

An accepted browser action is not proof of equipment execution.

### 13.4 Listener failure handling

Management HTTP failure must not deliberately terminate the physical-control application.

Established recovery behavior includes:

- Discarding a failed client transaction.
- Reclaiming memory following management allocation failures.
- Retiring listener resources following unexpected listener errors.
- Delayed listener restart while CONFIG remains enabled.
- Stopping the listener when switching to RUN.

Expected nonblocking socket conditions do not require listener restart.

These recovery boundaries do not guarantee recovery from every underlying Wi-Fi or socket-stack failure.

### 13.5 Intermittent socket-send stall

Chapter 12 testing reproduced intermittent management HTTP socket sends taking approximately ten seconds despite intended nonblocking operation.

Observed effects included:

- Incomplete configuration GET responses.
- Incomplete HTML responses.
- Delayed or unsuccessful delivery of save acknowledgments.
- Browser reports of uncertain save outcomes.
- Repeated failures across separate browser clients.

The problem also occurred on ordinary GET requests without configuration saves.

A successful configuration persistence operation could precede a stalled HTTP response.

Increasing management send chunks from 128 to 512 bytes
during Chapter 12 improved ordinary response efficiency
but did not eliminate the intermittent stall.

Chapter 14 introduced additional refinements:

- Reusable receive storage and reduced request allocations.
- Separate dynamic HTTP header and payload buffers.
- 1,024-byte send chunks.
- Cooperative send pacing and completed-response close grace.
- Improved connection cleanup and failure diagnostics.

Persistent network degradation can affect both inbound
management HTTP and outbound equipment communications.

Listener restart and extended idle periods do not
guarantee recovery.

Inspection of CircuitPython 10.3.1 identified native
TCP send retry behavior consistent with the observed
ten-second stalls.

The precise underlying resource condition remains
unconfirmed.

The cooperative scheduler cannot preempt a lower-level
socket call that has already blocked.

Application-level recovery must therefore prioritize
bounded cleanup, physical-control survivability,
and preservation of diagnostic evidence.

The current implementation is accepted as the working
baseline. Further investigation is deferred.

See [Firmware Networking](FIRMWARE_NETWORK.md)
for detailed findings and operational recovery guidance.

### 13.6 Distinguish persistence from response delivery

Configuration persistence and HTTP response delivery are separate operations.

A successful save does not guarantee that its acknowledgment reaches the browser.

The browser must not automatically replay a configuration POST after an uncertain outcome.

The appropriate recovery is to obtain the current configuration and revision, then determine whether the intended change was persisted.

See [Configuration, Persistence & Recovery](CONFIGURATION.md) for the recovery procedure.

### 13.7 Security boundary

The management service has no application-level authentication or HTTPS.

It is intended for a trusted LAN.

Do not expose it directly to the public internet.

Configuration now contains operational LG credentials. Protect management access and exported configuration files; the configuration API includes stored client keys.

Integrated pairing also exposes temporary device response text and newly acquired credentials through the management interface.

These responses are intended only for the active browser pairing session. They must not be included in ordinary application logs or Flight Recorder snapshots.

A management pairing session identifier associates requests with the current temporary session; it is not an authentication token or a substitute for management access control.

Secure WebSocket connectivity to a television does not encrypt the separate HTTP connection between the browser and the Clonker.

---

## 14. Software Sleep and Power Management

**Primary module:** `clonker/system/sleep_manager.py`

The Clonker supports software-managed inactivity sleep.

This is an application-level power state, not hardware light sleep or deep sleep.

The CPU remains active to monitor physical inputs.

### 14.1 Responsibility boundaries

The sleep manager owns:

- Inactivity tracking.
- Sleep eligibility.
- Sleep state transitions.
- Development dry-run behavior.
- Wake-event policy.
- OLED shutdown coordination.
- Wi-Fi radio shutdown.
- Recovery reboot policy.

The scheduler coordinates ordinary application work with the sleep state.

Physical controls report activity.

They do not independently manage Wi-Fi or display shutdown.

The OLED driver retains ownership of its display and I²C resources.

### 14.2 Sleep eligibility

Software sleep is permitted when:

- Sleep is enabled.
- CONFIG mode is inactive.
- The inactivity timeout has elapsed.
- No queued actions remain.

CONFIG mode inhibits sleep and resets inactivity timing.

Physical activity while awake restarts the inactivity timer.

### 14.3 Sleep entry

When the inactivity timeout expires:

1. The OLED displays `Going Zzzz!`.
2. The OLED is closed and its I²C resources are released.
3. The Wi-Fi radio is disabled.
4. The sleep manager enters its asleep state.

The CPU continues running.

A shutdown exception triggers a recovery reboot rather than deliberately remaining in a partially shut-down state.

### 14.4 Scheduler behavior while asleep

During software sleep:

- Physical GPIO polling continues.
- Action execution is suspended.
- Adapter maintenance is suspended.
- Management HTTP cannot start.
- OLED polling is suspended.
- Memory-monitor polling is suspended.
- The main-loop delay increases to 25 ms.

The longer delay is a polling optimization, not a guaranteed wake latency.

Very short button presses may be missed.

### 14.5 Wake policy

Wake-eligible inputs are:

- Supported momentary pushbutton presses.
- A physical CONFIG/RUN switch transition.

Encoder rotation and room-selector movement do not wake the Clonker.

The wake-triggering input is consumed.

It must not issue an equipment command.

In real sleep mode, wake calls `microcontroller.reset()`.

CircuitPython and Clonker then initialize normally, restoring Wi-Fi and application services.

In dry-run mode, the simulated awake state is restored without rebooting.

### 14.6 Runtime sleep override

The sleep manager owns the startup sleep-enabled default and a volatile runtime override.

The physical coordinator recognizes the room-selector sequence:

```text
1 -> 2 -> 1 -> 2 -> 1 -> 2
```

The sequence must be completed within ten seconds while the physical CONFIG switch is enabled.

Successful recognition toggles the sleep-enabled state and requests OLED confirmation:

```text
SLEEP ON
SLEEP OFF
```

A reboot restores the developer-configured startup default.

The physical coordinator recognizes the gesture.

The sleep manager owns the power-management decision.

### 14.7 Power measurements and limitations

Chapter 9 bench measurements at approximately 5 V established:

| Condition | Approximate current |
|---|---:|
| Awake RUN | 38 mA |
| Initial software sleep | 25 mA |
| Optimized software sleep | 24 mA |

These measurements represent USB-side load, not total battery current.

Battery conversion losses and power-module consumption must be considered separately.

Battery-powered software sleep and physical-button wake have been demonstrated, including an approximately twelve-hour overnight endurance test.

Longer-term endurance and full-discharge behavior remain separate verification tasks.

### 14.8 Future sleep strategies

The sleep manager is intended to remain the central policy owner if hardware-assisted sleep becomes available.

Future strategies may require changes to:

- GPIO wake configuration.
- Peripheral initialization.
- Network session lifecycle.
- Scheduler coordination.

Do not introduce additional sleep modes or lifecycle interfaces until concrete requirements justify them.

---

## 15. Protocol Integration and Future Work

Config v5 establishes the architectural foundation for authenticated and non-HTTP device protocols. Configuration support does not automatically imply runtime support.

### 15.1 LG webOS integration

**Module:** `clonker/devices/lg_webos.py`

Chapter 12 established typed LG records and command objects in direct support of the experimental adapter. Chapter 13 connected the adapter to operational dispatch and verified native control on the Sunroom LG G1.

Chapter 14 extended this integration to the newer Den LG C6H using secure WebSockets. Both secure and unsecured connections operate through the same production adapter and execution path.

Standalone cold-start WSS operation was validated following an initial heap configuration investigation. See [Firmware, Network & Clock](FIRMWARE_NETWORK.md) for the experimental evidence and deployment setting.

Chapter 15 integrated the existing cooperative pairing helpers with the configuration editor.

Client keys can now be acquired directly through the Clonker Assisted Paste Utility™, while standalone pairing experiments and manual credential entry remain available.

The generic management interface selects the appropriate pairing adapter. LG-specific connection establishment and registration message construction remain within the LG adapter. Chapter 17 extracted temporary pairing state, approval handling, response processing, and credential extraction into a dedicated LG pairing helper.

### 15.2 LG integration boundaries

Keep these responsibilities distinct:

- Initial pairing.
- Stored credential handling.
- Authenticated control-session establishment.
- Pointer-session establishment.
- Command transmission.
- Response processing.
- Session retirement.

Pairing and authenticated session setup are not ordinary equipment commands.

Integrated pairing uses cooperative adapter-owned approval processing, temporary credential storage, and explicit credential handoff through the configuration editor.

Pairing does not enter the Dumb Queue™, modify toggle history, create runtime command tasks, or establish an alternative action executor.

The LG adapter retains standard and extended registration manifests.

Ordinary authenticated WS registration uses the standard manifest. WSS registration and initial pairing use the extended manifest. The extended manifest is not exclusively a pairing manifest.

Chapter 17 renamed the extended permission and manifest definitions to reflect their actual use, without changing their contents or selection behavior.

Pairing-specific implementation and temporary credential state reside in `devices/lg_webos_pairing.py`. The LG adapter retains registration message construction, certificate trust policy, connection establishment, resource retirement, and the public pairing interface.

The helper reuses these adapter mechanisms rather than creating a second LG transport implementation.

### 15.3 Command completion semantics

A transmitted command is not necessarily an acknowledged command. An acknowledged command is not necessarily proof of physical equipment state.

LG uses transmit-and-continue semantics. Successful transmission removes a fundamental task or advances a Custom Action step, starts its configured wait and advances applicable toggle history.

Pending SSAP response metadata belongs to the adapter, not a second execution queue. Readiness prevents additional transmission when pending capacity or session-transition constraints require it.

Asynchronous rejection or timeout cancels remaining queued work. Already transmitted commands are not replayed or rolled back. Live rejection and recovery were verified; an actual response-timeout experiment remains outstanding.

### 15.4 Credential lifecycle and compatibility

Stored credentials must remain associated with the intended device. A changed endpoint or credential must not silently reuse an obsolete authenticated session.

Public recipes must exclude real client keys and equipment-specific MAC addresses. A blank key or published placeholder can be structurally valid without making authenticated execution ready.

Chapter 14 established operational secure WebSocket support on the Den LG C6H using port 3001, while retaining ordinary WebSocket support on the Sunroom G1 using port 3000.

TLS certificate trust material is bundled with the LG adapter. The authenticated control and pointer connections share an SSL context, which is released when both sessions are retired.

Certificate compatibility beyond the tested equipment remains unverified.

Chapter 15 verified integrated pairing on both tested LG generations. Both televisions issued new client keys while continuing to accept their previously issued credentials.

Credential coexistence is an observed equipment behavior, not a general protocol guarantee.

Acquiring a new credential does not change the active configuration. The acquired key may be transferred into the browser editor, manually copied, or discarded.

Only the existing configuration save and activation lifecycle can replace the configuration-owned credential.

Temporary pairing connections are independent of authenticated runtime sessions and do not become reusable runtime control connections.

### 15.4.1 A precedent for complex device adapters

The LG adapter establishes a practical architectural precedent for future authenticated and encrypted device protocols.

Reusable design principles include:

- Separate initial pairing from ordinary command execution.
- Expose pairing capability through lightweight device-type registry metadata.
- Reuse the management pairing session and browser dialog where device protocols permit.
- Keep protocol-specific pairing messages and approval processing inside the device adapter.
- Treat newly acquired credentials as temporary data until explicitly transferred to the editor.
- Keep credential acquisition separate from configuration persistence and activation.
- Ensure session cleanup does not depend on continued browser participation.
- Associate stored credentials with the intended device identity.
- Keep authentication, encryption and protocol-specific session state inside the adapter.
- Reuse expensive connection and authentication resources where appropriate.
- Bound connection setup, receive buffers, pending responses and maintenance work.
- Process asynchronous responses through cooperative adapter maintenance.
- Retire obsolete sessions following endpoint, credential or configuration changes.
- Contain transport failures without introducing automatic command replay.
- Preserve the shared dispatcher and Dumb Queue™ execution architecture.

These principles may inform future Apple TV, Fire TV or other authenticated device integrations.

They do not imply that those devices use equivalent protocols or that the LG implementation can be reused unchanged.

Extract common infrastructure when multiple operational paths demonstrate a genuine shared requirement. Chapter 16 established this boundary within the LG integration itself: authenticated control, pointer navigation, pairing, and credential verification share the same WebSocket transport machinery.

Avoid speculative abstraction, unnecessary framework development, and premature generalization of device-specific behavior.

The Clonker should acquire new languages without acquiring a new nervous system for each one.

### 15.4.2 Shared WebSocket transport architecture

**Introduced:** Chapter 16

**Module:** `clonker/net/websocket.py`

The LG adapter was reorganized to separate device-specific protocol behavior from reusable WebSocket transport machinery.

```text
              Shared Action Dispatcher
                    Dumb Queue
                        |
                        v
                Device Adapter Router
                        |
                        v
                  LG webOS Adapter
               devices/lg_webos.py
                        |
          +-------------+-------------+
          |             |             |
       Control       Pointer       Pairing /
       Session       Session       Verification
          |             |             |
          +-------------+-------------+
                        |
                        v
              Shared WS/WSS Transport
                 net/websocket.py
                        |
                        v
              CircuitPython Networking
            socketpool / select / ssl
                        |
                        v
                 lwIP / mbedTLS
```

The shared transport is a reusable mechanism, not an additional device adapter or execution engine.

| Responsibility | Owner |
|---|---|
| Action admission, ordering, waits, cancellation | Action dispatcher |
| Device selection and adapter lifecycle coordination | Device adapter router |
| SSAP commands and response interpretation | LG adapter |
| Pointer commands and pointer endpoint acquisition | LG adapter |
| Registration messages and runtime authentication | LG adapter |
| Temporary pairing sessions, approval processing and credential handoff | LG pairing helper, through the LG adapter interface |
| Certificate trust and SSL context reuse policy | LG adapter |
| Session retention and idle-expiration policy | LG adapter |
| Cooperative TCP establishment | Shared TCPConnector |
| TLS wrapping and incremental encrypted upgrade I/O | Shared TLSStream |
| WebSocket establishment coordination | Shared WebSocketConnector |
| HTTP WebSocket upgrade | Shared WebSocket transport |
| Frame encoding, decoding and bounded buffering | Shared WebSocket transport |
| Receive readiness and maintenance cadence | Shared WebSocket transport |
| WebSocket PING, PONG and peer-close handling | Shared WebSocket transport |
| Poller, wrapper and raw-socket retirement | Shared WebSocket transport |

The shared `WebSocketConnection` class owns the connection's transport resources. The LG-specific connection subclass adds application activity tracking and adapter diagnostics.

The shared WebSocketConnector accepts an optional connection class, TLS context provider, and diagnostic callbacks. It advances connection establishment incrementally and transfers the established WebSocket connection upon successful completion.

Chapter 18 delegates raw TCP establishment to TCPConnector and encrypted upgrade I/O to TLSStream.

Ordinary WS operation does not require TLS or LG-specific configuration.

The transport does not interpret SSAP messages, manage client keys, select rooms, schedule Custom Actions, or replay failed commands.

### 15.4.3 Cooperative and demand-driven transport maintenance

Chapter 16 separated high-frequency application polling
from the cadence of actual WebSocket receive operations.

Subsequent chapters refined receive maintenance according
to transport behavior and outstanding application work.

Ordinary WS retains its existing receive-readiness and
maintenance behavior.

The current WSS policy distinguishes:

- Active control-channel response processing.
- Idle control-channel receive processing.
- Pointer-channel receive processing.

The active WSS control receive interval is 20 ms.

Idle WSS control and pointer receive intervals are
500 ms.

Native readiness polling remains disabled for WSS
runtime receive processing.

The shared transport implements receive scheduling
and frame processing mechanisms.

The LG adapter determines the appropriate application
receive policy.

Physical controls, action dispatch and the main
scheduler remain independent of receive-service
cadence.

Outbound commands are not delayed merely to align
with an idle receive deadline.

The LG adapter may bypass ordinary runtime maintenance
when no setup, transmission, response processing,
buffered frame inspection or scheduled receive
service requires attention.

Required WebSocket protocol maintenance remains
independent of application JSON parsing.

Transport liveness and application activity remain
distinct concepts.

The current LG retention policy includes:

- Existing time-based idle retirement for ordinary WS.
- Disabled time-based idle retirement for WSS.
- WSS retirement on departure from the owning room
  during RUN mode.
- WSS retirement upon entering CONFIG mode.
- Outstanding-work protection before voluntary
  retirement.
- Demand-driven connection establishment.

Successful WSS pointer commands continue to renew
the parent control session's application activity.

Protocol-maintenance traffic does not renew
application activity merely because a PONG was
transmitted.

These are LG adapter policies, not universal
WebSocket transport requirements.

See FIRMWARE_NETWORK.md for exact production
settings and DEVICE_ADAPTER_DESIGN.md for reusable
adapter engineering principles.

### 15.4.4 Explicit transport resource ownership

A secure connection involves multiple independently significant resources:

- The underlying raw TCP socket.
- The SSL socket wrapper.
- The receive-readiness poller and its registration.
- Receive buffers and connection metadata.
- An SSL context, whose reuse and retention policy belongs to the adapter.

Connection establishment retains the raw socket reference even after creating the SSL wrapper.

Failed setup and established-session retirement use shared defensive cleanup machinery. Poller unregistration, wrapper closure, and distinct raw-socket closure are attempted independently.

A cleanup failure must not prevent retirement of another resource.

Diagnostic callbacks are optional and best-effort. Diagnostic failures must not prevent resource retirement or replace the original connection exception.

The adapter detaches obsolete session references and independently retires its pointer and control connections. The shared runtime SSL context is released when neither runtime connection remains.

Pairing and credential verification use temporary connections rather than adopting or modifying authenticated runtime sessions.

### 15.4.5 Experimentally validated retirement policy

Chapter 16 source inspection identified a native TLS handshake failure path in CircuitPython 10.3.1 that marks the SSL wrapper closed and releases mbedTLS structures without explicitly closing the underlying socket.

The Clonker Transport Failure & Recovery Laboratory reproduced the resource-retention consequence on the Pico 2 W.

| Retirement strategy | Observed available socket capacity |
|---|---|
| Wrapper closure only, three raw references retained | 7 -> 4 |
| Explicit wrapper and raw-socket closure, three raw references retained | 7 -> 7 |
| Wrapper closure followed by reference release and garbage collection | All 7 recovered |

The comparative experiment demonstrated that successful SSL wrapper closure is not sufficient evidence that the underlying socket has been retired.

Garbage collection recovered socket capacity when references were released under the controlled test conditions. This does not justify depending on garbage collection as the primary resource-retirement mechanism.

The complete comparative run recovered its initial measured Python heap of 382864 bytes.

The production transport therefore retains explicit ownership of both socket layers and retires them deliberately.

This finding establishes a specific native cleanup omission and validates the defensive workaround. It does not establish a permanent native memory leak, explain every intermittent WSS failure, or resolve the separate CONFIG HTTP socket-send stall.

See [Firmware, Network & Clock](FIRMWARE_NETWORK.md) for transport behavior and experimental details, and [Device Adapter Design](DEVICE_ADAPTER_DESIGN.md) for reusable engineering principles.

**Encapsulate complexity. Do not multiply it.**

### 15.5 Apple TV

Apple TV compatibility remains a research objective.

Potential requirements include:

- Discovery.
- Pairing.
- Authentication.
- Encrypted communication.
- Session management.
- Protocol-specific command handling.

[pyatv](https://github.com/postlund/pyatv), particularly its modular Companion protocol implementation, remains a useful research reference.

Desktop Python dependencies and asynchronous networking are not assumed to work unchanged on CircuitPython.

Prefer small, purpose-built protocol components over importing an entire desktop framework.

Begin with focused experiments before introducing operational firmware modules.

### 15.6 Amazon Fire TV

Fire TV is reserved in the device-type registry as a future type.

No operational protocol support is currently implemented.

The disabled registry entry communicates architectural intent without pretending the capability exists.

### 15.7 Integration rule

New protocol support must preserve:

- Generic fundamental action identities.
- Stable device identifiers.
- Explicit protocol-aware commands.
- Shared queue execution.
- Cooperative scheduling.
- Bounded resource use.
- Deliberate failure handling.
- Configuration validation boundaries.

**A protocol adapter is not permission to invent another action queue.**

---

## 16. Future Device Destinations

Config v5 currently defines exactly three built-in device slots per configured room.

The TV, AVR, and Streaming labels remain useful organizational roles.

They do not constrain the actual configured device types.

Additional named device destinations remain a future extension.

Potential identifiers include:

```text
device-4
device-5
...
```

Additional destinations could primarily serve Custom Actions involving equipment beyond the three built-in roles.

Their schema, creation, deletion, identity, and reference behavior must be designed before implementation.

Removing a destination must not silently redirect existing actions.

A destination has identity and connection information.

Behavior belongs to actions.

---

## 17. Configuration Recipe Library

**Directory:** `recipes/`

The hosted recipe library provides downloadable configuration examples.

The embedded editor provides Browse Recipes and Import JSON controls.

Recipes are configuration resources, not operational dependencies.

The Clonker does not require access to the hosted recipe site to execute ordinary equipment commands.

### 17.1 Import boundary

Import loads configuration into the browser's editable model.

It does not immediately persist anything to the Pico.

The user reviews and modifies the imported configuration before explicitly saving it.

Imported recipes must not bypass:

- Schema validation.
- Device compatibility rules.
- Revision protection.
- Persistence safeguards.

The active editor requires Config v5.

Older recipe versions are rejected rather than silently migrated.

The hosted library's published examples must be maintained independently of firmware deployment.

### 17.2 Publication boundary

Published recipes should preserve stable identifiers, command mappings, protocol payloads, Custom Action ordering, and delays.

Sensitive credentials must be removed or replaced with explicit placeholders.

For example:

```json
"client_key": "PASTE_OR_PAIR_CLIENT_KEY_HERE"
```

A published placeholder is not an operational credential.

Use a synthetic MAC such as `02:00:00:00:00:00` for published Wake-on-LAN commands. Replace it with the intended equipment MAC before use.

The active configuration can be exported via `GET /api/config`; remove response-only metadata and sanitize credentials before publication. This is an active RAM export, not independent disk verification.

Sanitized recipes must be validated before publication.

**Recipes help configure the Clonker; they do not become a runtime dependency.**

---

## 18. Diagnostics and Verification Discipline

The Clonker uses serial logging, performance instrumentation, memory monitoring, and Flight Recorder diagnostics to support incremental development.

Diagnostics should expose useful operational context without unnecessarily increasing allocation pressure or revealing credentials.

### 18.1 Evidence vocabulary

| Term | Meaning |
|---|---|
| Implemented | Code exists |
| Deployed | Code was copied to the target hardware |
| Verified | Behavior was observed within a specified test scope |
| Regression passed | Previously established behavior survived the tested changes |
| Experimental | Research implementation not yet part of the operational baseline |
| Planned | Future capability |
| Historical | Earlier implementation superseded by current code |

A commit proves source changed.

Deployment proves files were copied.

HTTP 200 establishes a transport-level response.

A successful TCP write establishes that bytes were handed to the network stack.

Equipment observation supports a physical-behavior claim.

These are different evidence levels.

### 18.2 Test inventory

Standalone experiments and regression tests live in:

```text
firmware/tests/
```

They are deployed to:

```text
/tests/
```

on the Pico.

A typical standalone test is executed from the CircuitPython REPL:

```python
exec(open("/tests/test_filename.py").read())
```

The test directory includes both Clonker-specific regression tests and independent hardware, CircuitPython, and protocol experiments.

Not every test is intended to run against an active production application.

Some persistence tests require Pico-owned filesystem writes.

### 18.3 Focused regression suites

| Test | Chapter 12 | Chapter 13 |
|---|---:|---:|
| `test_config_validation.py` | 49/49 | 71/71 |
| `test_config_persistence.py` | 56/56 | 56/56 |
| `test_typed_adapters.py` | 56/56 | 85/85 |
| `test_config_activation.py` | 54/54 | 54/54 |
| `test_typed_queue.py` | 92/92 | 153/153 |
| `test_typed_physical.py` | 129/129 | 129/129 |
| **Total** | **436/436** | **548/548** |

Chapter 12 results represent implementation-stage runs. All six Chapter 13 suites passed on the physical Pico after LG and Wake-on-LAN integration, before final comment and editor-label cleanup.

Live testing verified LG SSAP volume, pointer navigation, mute toggles, Custom Actions, network failure recovery, asynchronous rejection cancellation and extended-standby Wake-on-LAN. Actual response-timeout testing and longer endurance remain outstanding.

The Flight Recorder registers the LG transport snapshot as `lg_transport`, exposing session, transmission, response and failure statistics without client keys.

#### Chapter 17 Native Failure Fingerprinter

**Module:** `clonker/net/failure_diagnostics.py`

The shared failure evidence mechanism preserves
important native transport failure information
independently of rolling logger history.

Its bounded records distinguish initial failures
from associated recovery failures and outcomes.

The mechanism may capture native exception identity,
connection role, failure stage, endpoint, timing,
available heap and environmental observations.

It does not retain native exception or socket objects.

It does not own connections, execute recovery,
schedule commands or perform periodic maintenance.

The applicable transport or adapter remains
responsible for recovery policy and resource
retirement.

The Flight Recorder exposes the retained snapshot
under `native_failure_fingerprints`.

Successful operations do not automatically erase
previously retained failure evidence.

A subsequent initial failure in the same transport
category may replace the previous retained record.

Diagnostic capture remains best-effort and must
not prevent cleanup or replace the primary
transport exception.

Chapter 17 completed 68 deterministic checks
covering failure evidence capture, bounded retention,
transport integration, recovery association and
Flight Recorder snapshot preservation.

Detailed evidence and qualification boundaries
are documented in [Firmware, Network & Clock](FIRMWARE_NETWORK.md)
and the [Transport Failure & Recovery Laboratory](../firmware/tests/TRANSPORT_FAILURE_LAB.md).

### 18.4 Development discipline

- Preserve known-good configurations.
- Change one meaningful component at a time.
- Test hardware independently before integration.
- Keep optional inputs optional.
- Validate at trust boundaries.
- Avoid unnecessary temporary allocations.
- Record network failures with useful context.
- Keep credentials out of diagnostics and public recipes.
- Avoid excessive production logging.
- Preserve regression tests and standalone experiments.
- Record dated findings in Development History.
- Avoid abstractions without demonstrated requirements.

Passing focused tests does not establish exhaustive reliability.

---

## 19. Architectural Milestones

| Milestone | Architectural result |
|---|---|
| XML v1 | Initial configuration and browser editing foundation |
| Config v2 | JSON validation, revisions, verified persistence |
| Config v3 | Stable generic device identifiers |
| Config v4 | Optional rooms, fundamental actions, Custom Actions |
| Chapters 3–4 | Shared Dumb Queue™, real network execution, cooperative sequences |
| Chapters 5–6 | Physical GPIO integration, room selection, specialized volume adapters |
| Chapter 7 | Physical navigation and playback, explicit button holds, OLED integration |
| Chapter 8 | Lightweight validated configuration access, improved physical responsiveness |
| Chapter 9 | Battery operation, software sleep, monotonic timing |
| Chapters 10–11 | Physical tap/hold refinement, persistent transport improvements, receive draining, Flight Recorder |
| Chapter 12 | Typed devices, protocol-aware commands, central registry, redesigned editor |
| Chapter 12 | Configuration activation lifecycle and obsolete gesture invalidation |
| Chapter 12 | Reduced redundant validation and bounded persistence verification |
| Chapter 13 | Operational LG webOS, asynchronous response handling and shared queue failure propagation |
| Chapter 13 | Reusable Wake-on-LAN transport and endpoint-independent power commands |
| Chapter 14 | Secure LG WebSocket transport, certificate trust, and shared runtime SSL context |
| Chapter 15 | Generic configuration pairing interface, adapter-owned pairing protocol, and explicit credential handoff |
| Chapter 16 | Defensive LG adapter hardening and extraction of reusable WS/WSS transport machinery |
| Chapter 16 | Readiness-based receive maintenance, explicit dual-socket retirement, and controlled native TLS failure qualification |
| Chapter 17 | Denon TCP readiness-based receive maintenance, independent command pacing, and explicit socket/poller ownership |
| Chapter 17 | Shared outbound HTTP transport with buffered response processing, bounded deadlines, and explicit persistent connection ownership |
| Chapter 17 | Defensive Roku held-key recovery, independent maintenance paths, and expanded persistent HTTP command eligibility |
| Chapter 17 | Extraction of LG pairing implementation into a device-specific helper without changing the management pairing interface |
| Chapter 17 | Bounded WSS connection and runtime session recovery following qualified establishment failures |
| Chapter 17 | Adapter-specific nonlinear adaptive rotary volume control using original event observation timing |
| Chapter 17 | Reduced unnecessary idle-loop processing and temporary allocation |
| Chapter 17 | Shared Native Failure Fingerprinter with bounded evidence retention and recovery outcome association |
| Chapter 17 | Experimentally demonstrated cooperative raw TCP establishment and original socket reuse |
| Chapter 17 | Experimentally demonstrated TCP-first TLS establishment through implicit encrypted I/O |
| Chapter 17 | Functional qualification of alternative WSS establishment with residual native TLS blocking explicitly identified |
| Chapter 18 | Shared cooperative TCP establishment, incremental TLS and cooperative HTTP execution |
| Chapter 19 | Optional TCPProxy instrumentation and independent TCPSendThrottle admission policy |
| Chapter 20 | Device-specific WSS connection retention without changing shared resource ownership |
| Chapter 20 | Optional blocking transmission through shared TCP, TLS and WebSocket infrastructure |
| Chapter 20 | Expanded Denon persistent TCP command eligibility with transparent HTTP-to-TCP translation |
| Chapter 21 | CircuitPython 11.0.0 production qualification and replacement Pico hardware qualification |
| Chapter 21 | Reduced CONFIG allocation through validated-data reuse, revision caching and response caching |
| Chapter 21 | Configuration-time LG registration and SSAP payload preparation |
| Chapter 22 | Adapter-owned WSS retirement on room departure and CONFIG entry |
| Chapter 22 | Outstanding-work protection without a generic resource lease |
| Chapter 22 | Demand-driven LG receive pacing and runtime JSON processing |
| Chapter 22 | LG and Roku idle fast paths complementing existing Denon maintenance gates |
| Chapter 22 | Minimal shared HTTP resource predicate preserving transport ownership |

Chapter 12 reorganized the existing architecture rather than replacing its fundamental execution model.

The shared action vocabulary, Dumb Queue™, physical controls, cooperative scheduler, and operational Roku and Denon transports remain intact.

The principal architectural change is that device identity and command protocol are now explicit configuration data.

Chapter 13 exercised that foundation without changing the schema version or introducing a second execution queue.

Detailed experiments, dated measurements, and historical implementation decisions belong in [Development History](DEVELOPMENT_HISTORY.md).

---

## 20. Current Boundaries and Open Issues

The current baseline includes operational:

- Generic HTTP commands.
- Denon persistent TCP execution for recognized volume, mute, Quick Select and sound mode commands.
- Optional blocking transmission through shared transport infrastructure.
- Device-specific WSS connection retention.
- Roku persistent button taps.
- Roku explicit button holds.
- Roku encoder-driven volume holds.
- LG webOS SSAP and pointer commands over WS and WSS on tested equipment.
- Integrated LG device pairing and assisted credential entry over WS and WSS.
- Shared outbound HTTP transport supporting bounded one-shot requests and reusable persistent connections.
- Expanded Roku persistent HTTP eligibility for recognized ordinary keypresses without additional native hold behavior.
- Dedicated LG pairing helper retaining the existing adapter-facing pairing contract.
- Wake-on-LAN power and Custom Action commands.
- Physical room selection.
- Fundamental and Custom Action execution.
- Config v5 validation and persistence.
- Protocol-aware browser configuration editing.
- Software sleep and wake.
- Flight Recorder diagnostics.
- Adaptive Roku encoder-driven native volume hold duration.
- Adaptive Denon volume command transmission pacing.
- Original encoder event observation timestamps conveyed through queued execution.
- Bounded LG WSS runtime session recovery.
- Shared Native Failure Fingerprinter with Flight Recorder snapshot integration.
- Reduced unnecessary allocation and processing in inactive scheduler paths.

### 20.1 Current production platform and transport architecture

CircuitPython 11.0.0 is the accepted production
runtime following Chapter 21 qualification.

The production hardware remains Raspberry Pi Pico 2 W,
including the replacement hardware qualified during
Chapter 21.

The configuration schema remains Clonker Config v5.

Cooperative raw TCP establishment, TCP-first TLS,
incremental encrypted I/O and cooperative HTTP
execution are integrated production mechanisms.

The experimental establishment techniques demonstrated
during Chapter 17 were subsequently integrated into
the shared transport architecture during Chapter 18.

Native execution remains an important architectural
boundary.

Nonblocking socket configuration and cooperative
application scheduling do not guarantee that every
underlying native operation completes cooperatively.

The characteristic native networking Gremlin remains
unresolved on CircuitPython 11.0.0.

### 20.2 Configuration and allocation discipline

Chapter 21 retained the existing configuration
architecture while reducing unnecessary runtime
validation, configuration copying and serialization.

Revision caching, CONFIG response caching and
configuration-time LG payload preparation reduce
avoidable runtime allocation and processing.

Prepared data remains associated with the existing
configuration lifecycle.

No independent configuration authority or additional
configuration schema was introduced.

The accepted private initial Python heap setting
remains:

```toml
CIRCUITPY_HEAP_START_SIZE = 196608
```

This setting was originally qualified during earlier
Pico 2 W and CircuitPython 10.3.1 investigations and
was retained during CircuitPython 11 qualification.

It specifies the initial GC heap allocation rather
than a maximum Python heap limit.

Python heap availability must not be treated as
equivalent to native networking memory availability.

The precise native allocation and failure mechanisms
remain unconfirmed.

### 20.3 Demand-driven resource management

Chapter 22 introduced adapter-owned WSS resource
retirement on room departure and CONFIG entry.

Outstanding application work defers voluntary
retirement.

Connection establishment remains demand-driven.

The existing WSS time-based idle retirement policy
remains disabled.

Denon persistent TCP, Roku bounded persistent HTTP
reuse and ordinary LG WS retention policies remain
unchanged.

The dispatcher communicates application intent
without acquiring ownership of adapter resources.

No generic resource lease, additional dispatcher,
per-room connection collection or separate
maintenance state machine was introduced.

Chapter 22 also established demand-driven maintenance
as a reference adapter engineering principle.

The retained implementation includes:

- Denon's existing no-resource and receive-deadline
  fast paths.
- Roku's adapter-level idle fast path.
- LG WSS demand-driven receive pacing.
- LG WSS idle fast path.
- Demand-driven LG runtime application JSON parsing.

Existing transport and application responsibilities
remain intact.

These optimizations reduce unnecessary maintenance
without introducing additional scheduling machinery.

### 20.4 Current qualification boundaries

The production application has passed focused
functional regression testing.

The qualification does not establish universal
transport reliability or exhaustive coverage of
all equipment and operating conditions.

Outstanding Chapter 22 qualification includes:

- Sunroom Roku volume hold and braking regression.
- Repeated WSS retirement and reacquisition.
- Outstanding-work retirement deferral.
- CONFIG Test Remote regression.

Other continuing qualification boundaries include:

- Interrupted-write recovery and persistence.
- Longer-term battery endurance and reliability.
- Extended mixed-adapter operation.
- LG registration permissions and compatibility
  across television generations.
- Secure WebSocket certificate and equipment
  compatibility.
- LG physical-button hold and repeat behavior.
- LG SSAP response-timeout behavior.
- Extended production transport endurance.
- Cancellation and resource retirement during
  pending transport operations.

See DEVELOPMENT.md for current qualification
procedures and detailed outstanding work.

### 20.5 Unresolved native networking limitation

The native networking Gremlin remains observable
during WSS establishment and established-session
application transmission.

Earlier plain TCP CONFIG failures remain relevant
to the investigation.

Chapter 22 demonstrated that the failure condition
can recur after successful retirement and
recreation of WSS resources.

Substantial available Python heap and successful
communication through another adapter may coexist
with the WSS failure condition.

Successful application cleanup does not establish
complete native networking recovery.

The underlying defective component remains
unidentified.

Continuing investigation includes:

- Native TCP retry-loop behavior.
- Native networking allocation pressure.
- Residual native TLS blocking.
- Independent reproduction of the production failure.
- CONFIG native failure diagnostics.
- Independent packet capture.
- CircuitPython and upstream networking maintenance.
- Alternative runtime and platform comparisons.

No additional automatic recovery policy or platform
migration has been authorized.

See TCP_GREMLIN_INVESTIGATION.md for detailed
evidence, hypotheses and experimental results.

### 20.6 Other deferred development

Additional development opportunities include:

- Further CONFIG allocation reduction.
- Further LG transport buffer ownership refinement.
- Assisted pairing initiation responsiveness.
- Additional user-defined device destinations.
- Apple TV and Fire TV protocol research.
- Emergency Flight Recorder persistence under
  sustained critical memory pressure.
- Future hardware-assisted sleep.
- Possible audible feedback.

These opportunities do not imply a requirement
to redesign the established application architecture.

The current production improvements are retained
for their independent engineering benefits.

Do not describe the current firmware as universally
fault-free.

---

## 21. Design Principles Worth Remembering

**Less sleek. More CLONK.**

**Smart enough to know when to be dumb.**

**Be resilient in our dumbness.**

**One queue. One poller. One shared execution path.**

**Cooperative concurrency, not parallelism.**

**Standardize the plumbing. Personalize the behavior.**

**Shared transport mechanisms, device-specific lifecycle policies.**

**Consistency of architecture does not require uniformity of behavior.**

**Be aggressive about preserving healthy connections. Be meticulous about retiring unhealthy ones.**

**Nonblocking by default. Blocking by deliberate exception.**

**The dispatcher communicates intent. The adapter retains authority.**

**Preserve necessary dependencies, not unnecessary ordering.**

**Hardware detects events. Physical coordination maps intent. Actions execute commands.**

**A future task must not hold an immediate button press hostage.**

**One failed external command cancels pending work, not the remote itself.**

**Clonker sends commands. Equipment owns state.**

**Configuration describes the destination and command. The dispatcher schedules it. The adapter delivers it.**

**Validate at trust boundaries, not repeatedly throughout the application.**

**Do not reconstruct trusted data merely to inspect it.**

**A successful save and a successfully delivered save acknowledgment are different events.**

**Do not silently control another room when the selected room is unavailable.**

**A button release belongs to the room where its press began.**

**A command sequence is not permission to invent a workflow engine.**

**A protocol adapter is not permission to invent another action queue.**

**Doing nothing should cost almost nothing.**

**The dispatcher communicates application intent. The adapter owns its resource-retention policy.**

**Retain resources for a demonstrated purpose, not merely because they can be retained.**

**An operating-mode transition is not the same as a continuously enforced operating condition.**

**Reuse existing deadlines before introducing another scheduling mechanism.**

**Preserve required protocol maintenance without performing unnecessary application processing.**

**Standardize engineering principles without forcing identical adapter implementations.**

**Successful application resource cleanup does not prove successful native networking recovery.**

> **Do not make the Clonker more complicated merely because we are capable of making it more complicated.**

---

## 22. Reference Documents

- [Configuration, Persistence & Recovery](CONFIGURATION.md) — schema, validation, revisions, persistence, recovery.
- [Configuration Redesign](CONFIGURATION_REDESIGN.md) — Chapter 12 design decisions and implementation foundation.
- [Firmware, Network & Clock](FIRMWARE_NETWORK.md) — scheduler, adapters, transports, timing, diagnostics.
- [Device Adapter Design](DEVICE_ADAPTER_DESIGN.md) — reusable adapter principles, transport ownership, defensive cleanup, and qualification.
- [Cooperative HTTP Server](COOPERATIVE_HTTP_SERVER.md) — reusable cooperative HTTP server design reference.
- [Operating Modes](OPERATING_MODES.md) — filesystem ownership and application modes.
- [Hardware Design](HARDWARE_DESIGN.md) — physical components, GPIO assignments, construction.
- [Development & Deployment](DEVELOPMENT.md) — deployment workflow and regression testing.
- [Development History](DEVELOPMENT_HISTORY.md) — chronological engineering milestones.
- [Recipe Library](../recipes/) — hosted configuration examples.
- [Chapter 2 Handoff](CHAPTER_2_HANDOFF.md) — historical reference.
- [Old Architecture](OLD_ARCHITECTURE.md) — historical reference.

---

**THE CLONKER 10000**  
*Less sleek. More CLONK.*  
**CLONK! ⚡🔩**
