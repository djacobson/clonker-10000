# THE CLONKER 10000™

### Less sleek. More CLONK. ⚡🔩

**Extreme beta — an enthusiast-built home theater remote with an unreasonable appreciation for substantial metallic controls.**

<p align="center">
  <img src="images/clonker_final.jpeg" width="350" alt="Clonker Case">
</p>

<p align="center">
  <img src="images/main_knobs.jpeg"
       height="150"
       alt="Clonker Main Knobs"
       style="vertical-align: top;">
  &nbsp;&nbsp;
  <img src="images/tmp_toggle.jpeg"
       height="150"
       alt="Clonker Room Toggle Concept"
       style="vertical-align: top;">
</p>

**THE CLONKER 10000™** is my DIY maker project to build the home theater and Hi-Fi remote control I've always wanted.

Fewer buttons. Bigger switches. Beautiful metallic knobs. Real tactile feedback. Modern Wi-Fi control.

And perhaps a case that opens with actual lunchbox latches.

*(Imagine a collection of magnificent controls mounted on a big-ass, honkin' enclosure, weighing somewhere between 0.5 and 10 pounds. Possibly steampunk-ish. Definitely not something that disappears between sofa cushions.)*

<p>
  <sub>
    <b>⚙️ CURRENT COMPATIBILITY — EXTREME BETA</b><br>
    <b>Controller:</b> Raspberry Pi Pico 2 W · CircuitPython 10.3.1<br>
    <b>Streaming:</b> Roku Ultra (working) · Apple TV (planned) · Amazon Fire TV (planned)<br>
    <b>Audio:</b> Denon AVRs (working) · Other network-capable AVRs (future)<br>
    <b>Televisions:</b> LG webOS (tested G1 and C6H, WS/WSS, integrated pairing) · Samsung, TCL, and others (future possibilities)<br>
    <b>Power management:</b> Wake-on-LAN · Configurable power commands<br>
    <b>Configuration:</b> Browser editor · Config v5 · Typed devices · Custom Actions<br>
    <b>Physical controls:</b> Room selector · Power · Volume/Mute · Navigation · Playback
  </sub>
</p>

---

## Why Does This Thing Exist?

I dislike modern remote controls.

Not because they're modern. I like modern technology.

I dislike the tiny, nearly indistinguishable rubber buttons, the obsession with sleekness, and the apparent assumption that everybody operates their television while staring directly at the remote.

**Humans are tactile beasts.**

I want to reach for my remote in pitch-black darkness, immediately recognize what I'm touching, and operate the important functions without looking.

I want my fingertips to encounter the kind of beautiful metallic knobs and substantial switches normally reserved for high-end Hi-Fi equipment, industrial control panels, and nuclear submarines.

Some vintage remotes came close.

<p align="center">
  <img src="images/nr1_nuclear_sub.jpeg"
       height="300"
       alt="NR-1 Nuclear Submarine"
       style="vertical-align: top;">
  &nbsp;&nbsp;
  <img src="images/vintage_zenith_remote.jpeg"
       height="300"
       alt="Vintage Zenith Remote"
       style="vertical-align: top;">
</p>

And when I press a button, I'd like my aging ears to hear a satisfying little **CLONK**.

Thus was born The Clonker 10000.

Because apparently the only way to get the remote I want is to build the damn thing myself.

---

## The Clonker Design Manifesto

**The Clonker 10000 is not a return to the past. It's a selective rescue operation.**

Once upon a time, remote controls had real buttons, satisfying mechanical feedback, and enough heft to remind you that you were holding an actual piece of equipment.

Unfortunately, they also had 117 buttons, six POWER switches, three mysterious INPUT selectors, and a row of controls nobody had touched since the Reagan administration.

Then came the modern remote: sleek, minimalist, and apparently designed for people with microscopic thumbs, perfect eyesight, and a deep emotional attachment to sponsored streaming services.

**The Clonker rejects the worst of both eras.**

We're keeping:

- Big, beautiful metallic switches and knobs.
- Fewer, thoughtfully chosen controls.
- Essential functions you can operate in complete darkness.
- Mechanical feedback that leaves no doubt something happened.
- Repairability and accessible internals.
- Modern Wi-Fi connectivity, configurable commands, and firmware updates.
- A healthy appreciation for vintage Hi-Fi equipment and nuclear submarines.

We're throwing overboard:

- The 117-button remote with six different POWER buttons.
- Microscopic rubber chiclets masquerading as controls.
- Sponsored streaming-service buttons.
- Sealed enclosures and microscopic proprietary screws.
- Complicated universal-remote programming rituals.
- Manufacturer IR code archaeology.
- Elaborate activity wizards that lose their minds when somebody manually changes an input.
- Anything designed primarily to look fabulous in a marketing photograph.

### The Harmony Memorial Department

I remember the Logitech Harmony era.

Those remotes were an ambitious attempt to bring order to the home theater industry's spectacular mess.

I respect the effort.

I also remember the configuration software.

The Clonker keeps the useful idea — one configurable controller for multiple devices — and leaves the infrared archaeology behind.

No hunting through 400 manufacturer codes. No teaching one remote to blink at another. No spending Saturday programming a *Watch TV* activity that gets confused when somebody turns the receiver on manually.

Our initial design uses network commands and readable configuration.

No IR is planned for the current version, although future optional support isn't ruled out.

**We want to watch the movie, not spend Saturday teaching the remote what a movie is.**

### Credit Where Credit Is Due

A respectful tip of the hat to companies making simplified, large-button remotes for seniors and people with accessibility needs.

They're addressing genuine problems, and I applaud them.

The Clonker isn't intended to replace or compete with those products.

I'm simply wondering why tactile, easy-to-find controls, sensible button counts, and straightforward operation shouldn't be desirable for *everybody*.

After all, you shouldn't have to qualify for a senior discount to get a volume button you can find in the dark.

**Accessibility isn't a niche feature. Sometimes it's just good engineering.**

### Serviceability Is a Feature

The enclosure should be something you can open, inspect, modify, and repair.

I'm seriously considering actual lunchbox-style latches.

And a real internal work light.

Because if servicing your remote requires three proprietary screwdrivers, reading glasses, tweezers, and holding a flashlight in your teeth, somebody has lost the plot.

These are design ideas, not completed hardware features.

**The Clonker isn't retro. It isn't minimalist. It's selectively maximalist.**

Maximum attention to the things that matter. Minimum tolerance for everything that doesn't.

---

## The Officially Unofficial Clonker Tagline Competition

The marketing department has been disbanded.

Unfortunately, nobody told them to stop submitting slogans.

The current finalists:

- **Less sleek. More CLONK.**
- **Six power buttons were five too many. Sponsored buttons are one too many.**
- **Our buttons are so big, the marketing department called them a safety hazard.**
- **No IR codes. No programming rituals. No HELP button to help the HELP button.**
- **[The Complete List](docs/TAGLINE_COMPETITION.md)** — Because apparently the disbanded marketing department didn't get the memo.

**Winner:** TBD. The selection committee is still arguing.

**Selection committee:** One engineer and an AI with questionable judgment.

**Marketing department:** Still disbanded.

---

## What Is the Clonker Actually Going to Do?

The Clonker is a configurable Wi-Fi remote for multiple home theater systems.

Instead of maintaining separate physical controls for every device, it sends generic actions to equipment selected through the current room's configuration.

### Fourteen Fundamental Actions

Each configured room supports the same fourteen action IDs:

| Function | Actions |
|---|---|
| Volume | Up, Down, Mute Toggle |
| Navigation | Up, Down, Left, Right, Select |
| Shortcuts | Back, Home |
| Playback | Play/Pause, Skip Back, Skip Forward |
| Power | Power Toggle |

Each action can target a configured television, AV receiver, or streaming device.

The current installation has three configured room entries:

- **Den:** Operational Denon AVR and Roku equipment.
- **Sunroom:** Operational Denon AVR and Roku equipment.
- **Room 3:** A configured placeholder for future expansion.

The physical room selector switches between them.

The third room is not a combined-room mode. Its device addresses and commands are currently blank.

### Custom Actions

The Clonker can also execute named sequences of configured commands.

For example, a *Movie* action might:

1. Send Home to the streaming device.
2. Wait a few seconds.
3. Select a receiver listening mode.

Custom actions are already operational through the browser Test Remote.

They use the same command queue as ordinary actions, so an unrelated eligible command can execute while a custom action is waiting.

The second rotary encoder selects and executes room-specific custom actions directly, with OLED feedback. No browser required.

### Device Compatibility Roadmap

Current tested equipment and protocols include:

- **Denon AV receivers**, using HTTP commands and persistent TCP for recognized volume actions.
- **Roku streaming devices**, using ECP commands over shared one-shot and persistent HTTP transports, including native held-key behavior, expanded connection reuse, and bounded release recovery.
- **LG webOS televisions**, using authenticated WebSocket connections, SSAP commands, and pointer navigation. Operational control and integrated pairing have been hardware-tested on the 2021 Sunroom LG G1 (WS, port 3000) and the 2026 Den LG C6H (WSS, port 3001).
- **Generic HTTP devices**, using configurable GET and POST commands.
- **Wake-on-LAN-compatible equipment**, using configurable UDP magic packets. Extended-standby wake-up has been hardware-tested on the LG G1.

The [LG webOS adapter](firmware/clonker/devices/lg_webos.py) is fully connected to the typed-device architecture and the existing command dispatcher.

LG pairing is integrated into the configuration editor. A reusable pairing dialog displays television responses, guides the user through on-screen approval, and optionally transfers the acquired client key into the existing editable field. Manual credential entry remains available.

The device-specific adapter owns the pairing protocol. The browser and management interface provide a generic assisted credential-entry mechanism suitable for future adapters with similar pairing requirements.

**Pairing is an assisted paste operation, not an automatic configuration change.**

Native LG control and integrated pairing are operational on both tested television generations. The shared WS/WSS transport has undergone integrated hardware qualification and controlled failure-recovery testing. Extended everyday reliability testing continues, and compatibility with additional LG models remains to be established.

**Apple TV and Amazon Fire TV remain future compatibility objectives.**

Other network-controllable televisions, receivers, and streaming devices may be considered later.

The goal is simple:

**The physical controls shouldn't care whether they're talking to a Denon, Roku, or something we haven't added yet.**

---

## A Peek at the Hardware

The Clonker 10000 is still very much a work in progress.

The knobs, switches, buttons, and assorted electronic organs are assembling into something that might eventually resemble a remote control.

Or possibly the control panel of a very small submarine.

<p align="center">
  <img src="images/clonker_prototype2.png"
       width="600"
       alt="The Clonker 10000 hardware prototype">
</p>

*Actual prototype. Industrial design department still missing. Marketing department still disbanded.*

### The Clonker's Fighting Weight 🥊

| Configuration | Weight |
|---|---:|
| Without batteries | 1.4 lbs |
| Fully loaded | **1.8 lbs** |

Between the hefty metal switches, aluminum faceplate, and
rechargeable power plant, this remote has absolutely no
intention of being lightweight.

**The Monster is chunky.**

---

## The Actual Hardware

The current controller is a **Raspberry Pi Pico 2 W (RP2350)** running **CircuitPython 10.3.1**.

<a href="images/clonker_nervous_system.jpeg">
  <img src="images/clonker_nervous_system.jpeg"
       alt="Inside the Clonker 10000 — wiring and electronics"
       width="170"
       align="right">
</a>

A Pico Cowbell Terminal board provides screw-terminal GPIO connections, and a WAGO ground bus distributes common ground to the controls.

The physical build includes an aluminum faceplate, substantial controls, and a growing collection of wiring that would probably concern a minimalist industrial designer.

### Physical Controls

| Control | Current status |
|---|---|
| Three-position room selector | Operational |
| Momentary Power Toggle | Operational |
| Bourns volume encoder | Operational |
| Volume push-to-mute | Operational |
| Navigation Up/Down/Left/Right | Operational |
| Select / OK | Operational |
| Back and Home | Operational |
| Play/Pause | Operational |
| Skip Back / Skip Forward | Operational |
| Second Bourns custom-action encoder | Operational |
| SH1106 OLED status display | Operational |
| SERVICE/DEVICE switch | Operational |
| CONFIG/RUN switch | Operational |

### The Big Honkin' CONFIG Switch

You may notice that the CONFIG/RUN switch is somewhat... exaggerated.

This is not an accident.

In RUN mode, the Clonker is a dedicated physical remote. Buttons, knobs, and the Dumb Queue™ go about their business without inviting a web browser into the proceedings.

Throw the big switch into CONFIG mode, however, and the Pico opens the network gates, inviting Chrome into the house.

**What could possibly go wrong?**

Now we're dealing with browser connections, TCP buffers, timeouts, memory allocation, and whatever mysterious behavior Chrome has decided to exhibit today.

**The switch is not just a control. It's a physical declaration of distrust.**

CONFIG mode is deliberately separate from everyday operation. The web server is only needed occasionally, and it has its own diagnostics because experience has taught us that browsers are not always cooperative houseguests.

The engineering objective is serious: **a misbehaving browser must never be allowed to take down the physical remote.**

The industrial design objective is equally serious: make the switch big enough that nobody accidentally invites the gremlins inside.

*RUN MODE: Business as usual.*

*CONFIG MODE: HERE BE GREMLINS.*

**Less sleek. More CLONK. Trust no browser.**

The volume encoder controls real equipment in two rooms using different network protocols.

And now it adapts to the way you turn it.

Slow, deliberate movements favor precision. Rapid rotation enters the **Attack Zone™**, with each device adapter independently adjusting its behavior to suit its native control protocol.

Roku adapts its native volume hold duration. Denon adapts individual command transmission pacing.

The physical knob doesn't need to know the difference.

**Fast to Adapt. Fast to Forget.**

The navigation and skip buttons respond immediately to a press, using Roku's persistent HTTP connection for fast single and repeated taps. Hold a button longer and the Clonker engages Roku's native key-repeat behavior, releasing it when you let go. All six buttons use the same press-first gesture, with the original release-first behavior retained as a firmware fallback.

Recognized Roku Home, Back, Select, Play/Pause, and Mute commands also use persistent HTTP, benefiting from connection reuse without introducing additional held-key behavior.

The second Bourns encoder selects and executes room-specific Custom Actions. The OLED uses persistent hardware inversion to acknowledge execution.

The OLED provides two-line room identification, navigation and playback labels, `POW!` power-toggle feedback, volume-direction and mute feedback, and automatic display-off after inactivity. Custom arrowhead glyphs give directional buttons their own personality. A startup `CLONKER / READY!` greeting now confirms application initialization, especially useful when running untethered. Updates are event-driven rather than continuously rendered.

### Still on the Workbench

- Audible CLONK feedback.
- Final enclosure finishing and mechanical inspection.
- Battery-runtime characterization and charging validation.
- Additional reliability testing, including the intermittent CONFIG HTTP send stall.
- Future hardware deep sleep.

The previously considered Grayhill volume encoder was set aside in favor of the Bourns units.

The Pico 2 W is the active firmware platform. An earlier ESP32-S3 Feather was part of the initial exploration, not the current implementation.

For component selection, GPIO assignments, wiring, and physical design, see [Hardware Design](docs/HARDWARE_DESIGN.md). For exact part numbers and verified mounting-hole sizes, see the [Hardware Parts List](docs/HARDWARE_PARTS_LIST.md).

---

## A Peek at the Software

The Clonker already has a browser-based configuration interface running directly on the Pico.

<p align="left">
  <img src="images/clonker_config_sample.png"
       height="300"
       alt="Clonker Configuration Interface"
       style="vertical-align: top;">
</p>

There's also a browser Test Remote that exercises the same fundamental actions used by the physical controls.

It can run custom actions, test equipment commands, and help verify configuration before everything is permanently mounted in the enclosure.

The browser interface is primarily a configuration and development tool.

**The objective is to use the physical remote without needing the browser at all.**

---

## Software Architecture

<p align="center">
  <img src="images/clonker_brain.jpeg"
       alt="The Clonker 10000 Brain"
       width="600">
  <br>
  <sub>
    <b>The Clonker Brain</b> — A Raspberry Pi Pico 2 W,
    a little CircuitPython, and an unreasonable amount of ambition.
  </sub>
</p>

The software architecture is intentionally straightforward.

```text
       PHYSICAL CONTROLS       BROWSER TEST REMOTE
                |                      |
                v                      |
       Physical Coordinator            |
                |                      |
                +-----------+----------+
                            |
                            v
                     Action Dispatcher
                            |
                            v
                       DUMB QUEUE
                            |
                            v
                    Device Adapter Router
                            |
          +---------+-------+--------+---------+
          |         |                |         |
          v         v                v         v
       Denon      Roku            LG webOS   Generic
        TCP       ECP              Adapter     HTTP
          |         |                |         |
          |         |                +---- LG Pairing
          |         |                |       Helper
          |         |                v
          |         |           Shared WS/WSS
          |         |             Transport
          |         |                |
          |         +----------------|---------+
          |         |                |
          |         v                |
          |    Shared HTTP           |
          |     Transport            |
          |         |                |
          +---------+----------------+
                            |
                            v
                  CircuitPython Networking
                            |
                            v
                     Network Equipment
```

**Both input paths converge on the same action dispatcher and Dumb Queue™.**

Physical controls generate generic actions. The selected room's configuration determines which equipment receives them.

The queue schedules work, preserves applicable ordering, handles custom-action waits, and cancels pending commands after execution failures.

Device adapters handle the equipment-specific details.

- **Denon volume:** Discrete commands over persistent TCP, with cooperative command pacing, independent readiness-based receive maintenance, and explicit socket and poller retirement.
- **Roku volume:** Stateful ECP keydown/keyup over persistent HTTP, turning encoder detents into temporary held keys.
- **Roku navigation and skip:** Persistent HTTP for immediate taps and sustained physical keydown/keyup, with paced release recovery and flight-recorder transport diagnostics.
- **Roku ordinary taps:** Recognized Home, Back, Select, Play/Pause, and Mute commands use persistent HTTP without native hold behavior.
- **LG webOS:** Authenticated SSAP and pointer commands over shared WS/WSS transport, with a dedicated pairing helper.
- **Other HTTP commands:** One-shot HTTP, including Roku Power and configurable HTTP Custom Action steps.
- **Wake-on-LAN:** Configurable UDP magic packets.

That means the same physical volume knob can operate two very different volume interfaces without knowing anything about either protocol.

**One knob. Two protocols. The same satisfying CLONK.**

The adapters handle device-specific behavior and connection management. The Dumb Queue™ remains blissfully unaware of the underlying protocol.

Roku held-key cleanup continues cooperatively even after the last queued command finishes.

The Clonker does not claim to know the actual state of every connected device. It tracks commands, not reality.

And yes, the queue really is called the **Dumb Queue™**.

Because sometimes the smartest design decision is knowing when not to be clever.

For the engineering details, see [System Architecture](docs/ARCHITECTURE.md) and [Firmware & Network](docs/FIRMWARE_NETWORK.md).

### Configuration

The current **Clonker Config v5** system supports:

- One to three independently configured rooms.
- Three built-in device destinations per room, organized as TV, AVR, and Streaming.
- Explicit device types and device-specific attributes.
- Fourteen fundamental actions per room.
- Protocol-aware command definitions.
- Independent ON and OFF commands for power and mute.
- Named Custom Actions with stable identifiers, ordered steps, and waits.
- Browser-based room creation and removal.
- Configuration recipe import.
- Revision checking and stale-edit protection.
- Validated saves, backups, and recovery.
- Intentional blank commands for ordinary actions.

Configuration is stored as JSON and edited through the browser.

The TV, AVR, and Streaming labels are organizational conveniences, not restrictions. A volume command can target a television, receiver, or streaming device according to the room's configuration.

A centralized device-type registry supplies capabilities to both the firmware and browser editor.

Config v5 supports operational LG webOS SSAP commands, structured JSON payloads, pointer commands, and configuration-owned client keys.

Wake-on-LAN commands can be assigned to either direction of a fundamental Power Toggle or to individual Custom Action steps. They support configurable MAC addresses, IPv4 broadcast destinations, and UDP ports.

LG client keys can be entered manually or obtained using the integrated Pair button. Pairing populates the editable client-key field only when requested; the existing Save Configuration operation remains responsible for validation, persistence, and activation.

The current Room 3 placeholder has blank equipment commands. Unconfigured controls safely do nothing rather than silently redirecting commands to another room.

See [Configuration & Recovery](docs/CONFIGURATION.md) for the implemented schema and [Configuration Redesign](docs/CONFIGURATION_REDESIGN.md) for the architectural decisions behind it.

**Configure the device. Configure the intent. Let the adapter speak the protocol.**

### Management Interface

The Pico hosts its management interface on port `9090` while CONFIG mode is enabled.

The interface provides configuration editing, Test Remote operation, custom-action execution, and clock synchronization.

The management service is intended for a trusted local network. It does not currently provide application-level authentication.

The firmware's CONFIG/RUN switch enables or disables the management interface without rebooting.

The separate SERVICE/DEVICE switch controls filesystem write ownership at boot.

See [Operating Modes](docs/OPERATING_MODES.md).

---

## Where the Monster Stands

**December 3, 2026 — Chapter 17: The Monster Gets a Tune-Up. Transport improvements, adaptive rotary controls, native failure diagnostics, and cooperative connection research.**

The Clonker 10000 is still in extreme beta.

But it's no longer just a collection of ambitious electronics, colorful wires, and questionable design decisions.

**The Monster actually controls things now.**

### What's Alive ⚡

- **Three room positions:** Den, Sunroom, and an unused Room 3 placeholder.
- **Power at your fingertips:** Physical Power Toggle works in Den and Sunroom.
- **Jason Bourne has entered the building:** The Bourns volume encoder controls both rooms. Press to mute.
- **Two protocols, one knob:** Denon uses persistent TCP; Roku uses ECP held-volume.
- **Actual navigation:** Up, Down, Left, Right, Select, Back, and Home are integrated.
- **Playback controls:** Play/Pause and Skip Back/Forward are integrated.
- **Buttons that understand holding:** Six Roku navigation and skip buttons support explicit press/release behavior.
- **Custom actions at your fingertips:** Rotate the second Bourns encoder to choose an action, then press to execute it. The OLED inverts to acknowledge the CLONK.
- **A screen that speaks:** The OLED identifies rooms, displays selected actions, reports volume direction and mute feedback, and sleeps after inactivity. All without constantly redrawing itself.
- **A more organized brain:** Wi-Fi, Config v5, explicitly typed devices, a redesigned browser editor, fourteen fundamental actions, Custom Actions, and the same beloved Dumb Queue™.
- **The Monster speaks webOS:** Native LG television control through authenticated WebSockets, SSAP commands, and pointer buttons.
- **The Clonker Assisted Paste Utility™:** Integrated WS/WSS device pairing, live television responses, and optional client-key insertion directly into the configuration editor. 
- **Wake up, sleepy television:** Configurable Wake-on-LAN commands for power management and Custom Actions.
- **A different kind of picture show:** The Den and Sunroom Picture Cycle Custom Actions advance the LG picture mode with a single press of the Custom Action knob, using generation-specific command sequences over WSS and WS respectively.
- **One queue, many languages:** Roku, Denon, LG webOS, generic HTTP, and Wake-on-LAN commands share the same execution architecture. 
- **A reusable network nervous system:** Shared WS/WSS transport machinery handles connection establishment, framing, readiness-based receive polling, protocol maintenance, and explicit resource retirement.
- **The Clonker Transport Failure & Recovery Laboratory:** Controlled network fault injection, native TLS cleanup experiments, socket-capacity measurements, and successful reconnection testing provide an experimental foundation for future device adapters.
- **The Monster gets a tune-up:** Readiness-based Denon TCP receive maintenance eliminates unnecessary socket reads, improves volume knob responsiveness, and provides explicitly qualified connection replacement and failure recovery.
- **The Monster learns to reuse:** Shared one-shot and persistent HTTP transport machinery supports efficient Roku ECP commands, bounded response processing, explicit connection retirement, and defensive failure recovery.
- **More buttons, fewer connections:** Recognized Roku Home, Back, Select, Play/Pause, and Mute commands now benefit from persistent HTTP alongside navigation, skip, and volume controls.
- **A tidier pairing department:** LG pairing has its own device-specific helper module, preserving the existing Assisted Paste Utility™ interface and shared connection machinery.
- **The Attack Zone™:** Nonlinear adaptive rotary volume behavior gives Roku and Denon their own device-specific responses to slow, precise movements and rapid knob rotation.
- **Fast to Adapt. Fast to Forget:** Bounded gesture history lets the volume adapters respond to the current interaction without carrying unnecessary momentum into the next one.
- **The Monster stops contemplating its navel:** Inactive scheduler paths avoid unnecessary allocations and processing.
- **The Native Failure Fingerprinter™:** Important native network failure evidence survives ordinary rolling log overwrite and remains available through the Flight Recorder.
- **A second chance at conversation:** Bounded LG runtime session recovery can reconstruct dependent connections following eligible establishment failures without automatically replaying uncertain application commands.
- **A more responsive workshop:** CONFIG-mode browser improvements and Chapter 8 physical polling optimizations are operational.
- **The Monster goes cordless — and gets sleepy:** Chapter 9 delivered a permanently installed rechargeable power system with two 18650 cells, a DFRobot module, and external USB-C charging. Software-managed sleep/wake is operational, while Chapter 10 investigates battery endurance and power-system behavior.

These are working firmware and physical-control capabilities, not just plans on a drawing board.

### The Clonker Meets Physics 🔋

Building a ridiculously overengineered remote control has led us into some surprisingly serious engineering territory.

What started as a few switches, a Raspberry Pi Pico, and a Wi-Fi connection eventually became a lesson in battery chemistry, voltage conversion, charging efficiency, power management, and the delicate art of persuading electronics to go to sleep—and wake up again.

Apple has entire engineering teams working to squeeze every possible minute from an iPhone battery while keeping the device thin, cool, responsive, and reliable. The Clonker faces a much smaller version of the same fundamental problem, with one additional complication: we're combining components designed independently, each with its own assumptions about how the others behave.

We discovered that reducing the Pico's current consumption doesn't necessarily maximize usable battery runtime. The DFRobot power module has its own efficiency characteristics and possible minimum-load behavior. A sleeping microcontroller might actually be a less cooperative customer for its power supply than an awake one.

Our experiments with sound uncovered another inconvenient law of physics: making a satisfying noise requires moving enough air to convince an actual human eardrum that something happened. That generally takes speaker size, electrical power, and amplification—none of which come free in a battery-powered device. The Clonker, regrettably, does not run on a car battery.

Perhaps that’s why most remote controls limit their acoustic ambitions to an occasional “Help! I’m lost in the couch cushions!” chirp.

Of course, nobody is going to lose the Clonker in the couch cushions.

**Optimizing individual components doesn't necessarily optimize the whole system.**

And sometimes the best engineering decision is recognizing that a device which runs reliably for days, responds instantly, and charges conveniently might already be good enough.

Of course, that won't stop us from wanting to know *why* it works.

**Less sleek. More CLONK. More physics.**

### What's Still on the Operating Table 🔧

- Add satisfying audible CLONK feedback.
- Finish enclosure details and final mechanical inspection.
- Characterize practical battery runtime, charging behavior, and DFRobot power-management efficiency.
- Continue reliability and failure-recovery testing, including the intermittent CONFIG HTTP send stall.
- Investigate hardware deep sleep when supported.
- Continue expanding the typed-device architecture as new protocols are integrated.
- Explore native LG button hold/release behavior.
- Continue investigating intermittent native TCP establishment failures affecting secure LG webOS connections.
- Explore production integration of cooperative TCP establishment, initially targeting LG WSS.
- Investigate residual native TLS blocking and its effect on physical-control responsiveness.
- Complete extended mixed-adapter battery qualification.
- Expand future compatibility, including Apple TV and Amazon Fire TV.
- Explore additional OLED feedback where it provides real value.

### What's Next?

The physical controls are assembled and operational. The rechargeable power system has demonstrated more than 29 hours of continuous awake-mode operation.

Chapter 11 ventured into new territory: direct control of LG webOS televisions using WebSockets, authenticated connections, and reusable client keys.

Chapter 12 reorganized the Clonker's configuration architecture to accommodate new protocols without disrupting its existing Roku and Denon capabilities.

Chapter 13 put that architecture to work. Native LG webOS control is now operational on the Sunroom LG G1, including SSAP commands, pointer navigation, persistent WebSocket connections, and asynchronous response handling.

The Monster also learned Wake-on-LAN, allowing it to wake compatible equipment even after its ordinary network control service becomes unavailable.

The Picture Cycle Custom Actions in both the Den and Sunroom demonstrate native television control alongside the existing Roku and Denon commands, without changing the fundamental physical controls. The two LG generations use different Quick Settings navigation sequences, illustrating how device-specific behavior can be accommodated entirely through configuration.

Six focused automated regression suites now pass a combined **548 assertions with zero failures**, supplemented by successful live equipment testing.

And all of this still runs through the same beloved Dumb Queue™.

See the [Configuration Redesign](docs/CONFIGURATION_REDESIGN.md) for the architectural journey and the [Clonker Recipes](recipes/) for complete example configurations.

**The Monster Learns Another Language.**

Chapter 14 extended native LG control to the newer Den LG C6H using secure WebSockets (WSS), while retaining ordinary WebSocket (WS) compatibility with the Sunroom LG G1.

Chapter 15 introduced the **Clonker Assisted Paste Utility™** -- integrated device pairing directly from the configuration editor.

Click Pair, approve the request on the television, inspect the television's actual response, and optionally copy the returned client key into the configuration field. Nothing is saved or activated until the user explicitly saves the configuration.

The same pairing dialog works with both tested LG generations, using the appropriate WS or WSS transport. Successful pairing, credential activation, cancellation, rejection, timeout, and abandoned browser session recovery have all been hardware-tested.

Chapter 16 took a closer look at what happens when the Monster's network conversations go wrong.

The LG webOS adapter was defensively hardened, and its reusable WebSocket machinery was extracted into a shared [WS/WSS transport module](firmware/clonker/net/websocket.py). Device-specific commands, authentication, pairing, and connection-retention policy remain the responsibility of the LG adapter.

Readiness-based receive polling substantially reduces unnecessary socket operations without slowing the physical controls or changing the Dumb Queue™.

The Clonker Transport Failure & Recovery Laboratory deliberately exercised TCP failures, malformed TLS handshakes, stalled handshakes, certificate verification failures, WebSocket upgrade failures, and unexpected peer disconnections.

A comparative experiment confirmed a specific native TLS cleanup omission in CircuitPython 10.3.1. Following a failed TLS handshake, closing the SSL wrapper alone can leave the underlying raw socket allocated while references to it remain alive.

Three deliberately induced failures reduced available socket capacity from seven to four. Explicit retirement of both the SSL wrapper and the raw socket preserved all seven available sockets. Garbage collection also recovered the resources when the references were released under the controlled test conditions.

The production transport now explicitly retires both resources rather than depending on eventual garbage collection.

Integrated hardware testing and controlled failure-recovery experiments have been successful. Extended everyday reliability testing continues.

**The Monster doesn't just speak another language. It's learning how to recover when the conversation goes badly.**

**Chapter 17 -- The Monster Gets a Tune-Up.**

Having learned some valuable lessons from its most complicated device adapter, the Monster turned its attention to one of its simplest: the already-working Denon TCP volume adapter.

A comparative receive-maintenance laboratory evaluated five polling strategies. Readiness-based receive maintenance at cooperative 50 ms intervals reduced measured idle maintenance overhead by approximately 71%, eliminated empty receive exceptions during testing, and reduced active receive attempts by approximately 98%.

The production Denon adapter now separates command transmission from receive maintenance, explicitly owns and retires its socket and readiness poller, and reuses preallocated command payloads.

The initial transport tune-up retained the existing persistent connection behavior and 50 ms command pacing. Subsequent adaptive rotary development extended command pacing toward a 25 ms minimum during rapid encoder rotation, while receive maintenance retained its independent 50 ms interval.

Two successful battery-powered regression sessions demonstrated noticeably improved volume knob responsiveness, with representative main-loop execution measurements approximately 25% lower than the original baseline.

A separate connection lifecycle qualification passed all 12 tests, including receiver switching, connection reuse, command pacing, deliberately induced transport failures, resource retirement, and successful reconnection without rebooting or automatically replaying failed commands.

Perhaps the most satisfying part of this exercise was applying the architectural lessons learned from the LG webOS adapter without unnecessarily complicating the Denon adapter or introducing another shared transport module.

**Reuse the lessons. Share the code when it makes sense. Don't make the Monster do unnecessary work.**

The Monster then turned its attention to the Roku adapter, another already-working component with room for improvement.

The Roku's outbound HTTP machinery was extracted into a shared [HTTP transport module](firmware/clonker/net/http_transport.py), providing both one-shot requests and reusable persistent connections. Buffered response processing, bounded deadlines, explicit resource ownership, and defensive connection retirement provide a common foundation for HTTP-capable device adapters.

The Roku adapter retains responsibility for ECP command selection, encoder-driven volume holds, physical-button holds, and bounded release recovery. Transport mechanics and device behavior are now more clearly separated.

Persistent HTTP eligibility was subsequently expanded to include recognized Home, Back, Select, Play/Pause, and Mute commands, in addition to the existing navigation, skip, and volume controls. Power and HTTP Custom Action steps retain their established one-shot behavior.

The expanded typed-adapter regression passed all 162 assertions with zero failures and no net change in free heap. An initial battery-powered qualification recorded 58 successful persistent HTTP transactions, including 36 connection reuses, with no transport failures or connection cleanup errors.

Reusing an established Roku connection typically avoids approximately 100 ms of connection-establishment overhead. The physical controls feel noticeably responsive, without changing their established gestures or the Dumb Queue™.

Meanwhile, the LG adapter's pairing implementation was reorganized into a dedicated [pairing helper](firmware/clonker/devices/lg_webos_pairing.py), retaining the existing adapter interface and shared connection machinery. Successful pairing approvals were reconfirmed on both tested LG televisions.

But the Monster wasn't quite finished with its volume knob.

The Roku and Denon adapters now independently adapt their behavior to the speed of human rotary gestures.

Turn the knob slowly and the Monster favors precision. Turn it rapidly and it enters the nonlinear **Attack Zone™**, progressively adapting its behavior to match the user's intent.

Roku adjusts the duration of its equipment-native volume holds. Denon adjusts the pacing of individual volume commands, preserving one command per accepted encoder detent.

Different protocols. Different algorithms. Same magnificent metallic knob.

**Fast to Adapt. Fast to Forget.**

**Designed for human gestures, not laboratory rotation.**

The Monster also learned to spend less time thinking about absolutely nothing. Several frequently executed scheduler paths now avoid unnecessary allocations and processing when their respective subsystems are inactive.

Meanwhile, intermittent WSS connection failures on the newer LG television prompted another round of network detective work.

Bounded LG runtime session recovery can reconstruct the control and pointer connections following eligible establishment failures. Successful recovery has been observed during battery-powered operation, although not every failure can be recovered.

Unfortunately, the most interesting evidence sometimes disappeared from the rolling diagnostic log before we could capture it.

Enter the **Native Failure Fingerprinter™**.

The [shared failure diagnostics module](firmware/clonker/net/failure_diagnostics.py) preserves bounded native transport failure evidence independently of ordinary logging, including associated recovery outcomes. The Flight Recorder can now retain that evidence even after subsequent activity has overwritten the original log entries.

Three focused diagnostic and recovery laboratories completed **68 deterministic checks with zero failures**.

And then things got particularly interesting.

Investigating the intermittent WSS failures led us deep into CircuitPython's native TCP and TLS implementation. We discovered an experimentally viable alternative to the conventional connection establishment mechanism.

The Monster can initiate a TCP connection without waiting for it to complete, observe its progress through short native calls, and subsequently wrap the original established socket for encrypted communication.

No replacement connection. No modified CircuitPython firmware. No additional SSL connect call.

The final **Cooperative Transport Qualification Laboratory™** completed all 17 functional cases, including fourteen validated WebSocket upgrades and three controlled termination cases.

All seventeen cases reported successful resource retirement. Overall collected free heap changed by just 16 bytes.

There was, naturally, a catch.

Nonblocking SSL operations can still spend considerable time inside native code. None of the fourteen complete connection cases satisfied our experimental individual-call timing target.

**Nonblocking SSL does not necessarily mean cooperative SSL.**

Nevertheless, separating TCP establishment from TLS negotiation offers a potentially valuable way to reduce prolonged dispatcher blocking, improve failure classification, and defer allocation of TLS resources.

The technique remains experimental. Production integration is a future development objective, and the original intermittent TCP establishment failure remains unresolved.

Apparently, investigating one particularly stubborn network gremlin may have uncovered a better way for the entire Monster to establish network connections.

Not bad for a remote control with lunchbox-latch aspirations.

**Standardize the plumbing. Personalize the behavior.**

See the [Transport Failure & Recovery Laboratory](firmware/tests/TRANSPORT_FAILURE_LAB.md) for the experiments, measurements, and important qualification limitations.

**One Monster. One Dumb Queue. Less unnecessary networking. More CLONK.**

Future adventures include LG navigation button holds, emergency flight-recorder persistence under critical memory pressure, and further defensive hardening of the management web server.

Of course, we still haven't entirely evicted the CONFIG HTTP gremlin. Apparently, it has a ten-second lease.

**The software talks to the equipment.**

**The switches talk to the software.**

**And Jason Bourne is now licensed to mute.**

*Less sleek. More CLONK.*

---

## Documentation

The project is documented as it develops, including architectural decisions, implementation details, testing, and the occasional embarrassing experiment.

| Document | Purpose |
|---|---|
| [Architecture](docs/ARCHITECTURE.md) | System design, component responsibilities, and boundaries |
| [Hardware Design](docs/HARDWARE_DESIGN.md) | Components, GPIO, wiring, and physical design |
| [Configuration](docs/CONFIGURATION.md) | Config v5 schema, typed devices, validation, and recovery |
| [Configuration Redesign](docs/CONFIGURATION_REDESIGN.md) | Chapter 12 design record, implementation results, and future protocol foundation |
| [Hardware Parts List](docs/HARDWARE_PARTS_LIST.md) | Actual components, part numbers, and verified mounting/drill sizes |
| [Firmware & Network](docs/FIRMWARE_NETWORK.md) | Networking, adapters, scheduler, and diagnostics |
| [Device Adapter Design](docs/DEVICE_ADAPTER_DESIGN.md) | Protocol encapsulation, resource ownership, defensive cleanup, and adapter qualification |
| [Transport Failure & Recovery Laboratory](firmware/tests/TRANSPORT_FAILURE_LAB.md) | Controlled network experiments, native failure analysis, and transport qualification |
| [Operating Modes](docs/OPERATING_MODES.md) | SERVICE/DEVICE and CONFIG/RUN |
| [Development](docs/DEVELOPMENT.md) | Development and deployment workflow |
| [Development History](docs/DEVELOPMENT_HISTORY.md) | Chronological milestones and test evidence |
| [Chapter 2 Handoff](docs/CHAPTER_2_HANDOFF.md) | Historical development baseline |

This is a personal, experimental maker project, not a finished commercial product.

The documentation distinguishes implemented features from planned work and historical experiments.

---

## The Grand Objective

Build a remote that combines the best of the shamefully forgotten past with the carefully curated best of the present.

Keep the beautiful controls.

Keep the modern electronics.

Keep the software flexibility.

Throw away the button farms, the rubber chiclets, the programming rituals, the sealed plastic, and the sponsored nonsense.

And maybe install a couple of lunchbox latches.

---

## The Clonker Will Never Be Finished 🏎️

<p align="center">
  <img src="images/custom-vette.jpeg"
       height="300"
       alt="Custom Corvette in the garage">
</p>

Every great garage project eventually reaches that wonderful stage where everything works.

And yet, the owner still rolls his custom Corvette into the garage, opens the hood, and starts tinkering.

Not because anything is wrong with it.

**Just because he likes to.**

That's The Clonker 10000.

There will always be another obscure Roku or Apple TV API command to investigate, another performance number to chase, or another ridiculous idea worth trying.

Some experiments will become improvements. Others will never leave the workbench.

**Clonker no longer needs to be broken to justify opening the hood.**

It's a working remote control. It's also a hobby that may never be completely finished.

And that's exactly the point.

**THE CLONKER 10000**

**Less sleek. More CLONK.**

**CLONK! ⚡🔩**

*Designed by David Jacobson. Marketing department not consulted.*
