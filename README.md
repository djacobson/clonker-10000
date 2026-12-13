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
    <b>Controller:</b> Raspberry Pi Pico 2 W · CircuitPython<br>
    <b>Streaming:</b> Roku Ultra (working) · Apple TV (planned) · Amazon Fire TV (planned)<br>
    <b>Audio:</b> Denon AVRs (working) · Other network-capable AVRs (future)<br>
    <b>Televisions:</b> LG webOS (tested G1 and C6H, WS/WSS, integrated pairing) · Samsung, TCL, and others (future possibilities)<br>
    <b>Power management:</b> Wake-on-LAN · Configurable power commands<br>
    <b>Configuration:</b> Browser editor · Typed devices · Custom Actions<br>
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

The design uses network commands and readable configuration.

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

## What Does the Clonker Actually Do?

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

The physical room selector chooses among independently configured room entries. Unconfigured actions safely do nothing.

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

Supported device families and protocols include:

- **Denon AV receivers** — network control and persistent TCP volume commands.
- **Roku streaming devices** — ECP over HTTP, including native held-key behavior.
- **LG webOS televisions** — authenticated SSAP and pointer control over WS/WSS, with integrated pairing. Tested on LG G1 and C6H televisions.
- **Generic HTTP devices** — configurable GET and POST commands.
- **Wake-on-LAN-compatible equipment** — configurable UDP magic packets.

**Pairing is an assisted paste operation, not an automatic configuration change.**

Apple TV, Amazon Fire TV and other network-controllable equipment remain potential future additions. Compatibility and reliability vary by device and firmware.

The goal is simple:

**The physical controls shouldn't care whether they're talking to a Denon, Roku, or something we haven't added yet.**

---

## A Peek at the Hardware

The Clonker 10000 is still very much a work in progress.

The knobs, switches, buttons, and assorted electronic organs have assembled into something resembling a remote control.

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

The controller is a **Raspberry Pi Pico 2 W (RP2350)** running **CircuitPython**. See [Development](docs/DEVELOPMENT.md) for the current firmware baseline.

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
| OLED status display | Operational |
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

Navigation and playback controls support equipment-appropriate gestures, including native Roku key holds. The second encoder selects and executes room-specific Custom Actions, with OLED feedback.

The OLED identifies rooms, acknowledges actions and turns off after inactivity.

The hardware remains open to further mechanical refinement, acoustic feedback and power-system experimentation.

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

It can run custom actions, test equipment commands, and help verify configuration before using the physical remote.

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
 Physical Controls       Browser Test Remote
         |                       |
         +-----------+-----------+
                     |
             Action Dispatcher
                     |
                 Dumb Queue
                     |
              Device Adapters
                     |
          Shared Network Transports
                     |
             Network Equipment
```

**Both input paths converge on the same action dispatcher and Dumb Queue™.**

Physical controls generate generic actions. Room configuration determines which equipment receives them. The queue schedules work, handles waits and cancels pending commands after execution failures. Device adapters own protocol-specific behavior, while shared networking machinery handles reusable transport mechanics.

Denon uses discrete volume commands; Roku uses equipment-native held keys. LG uses authenticated SSAP and pointer commands. Generic HTTP and Wake-on-LAN provide additional control options.

That means the same physical volume knob can operate two very different volume interfaces without knowing anything about either protocol.

**One knob. Two protocols. The same satisfying CLONK.**

The adapters handle device-specific behavior and connection management. The Dumb Queue™ remains blissfully unaware of the underlying protocol.

Roku held-key cleanup continues cooperatively even after the last queued command finishes.

The Clonker does not claim to know the actual state of every connected device. It tracks commands, not reality.

And yes, the queue really is called the **Dumb Queue™**.

Because sometimes the smartest design decision is knowing when not to be clever.

For the engineering details, see [System Architecture](docs/ARCHITECTURE.md) and [Firmware & Network](docs/FIRMWARE_NETWORK.md).

### Configuration

The configuration system supports independently configured rooms, typed devices, fundamental actions, named Custom Actions, recipe import, validated saves and recovery.

Configuration is stored as JSON and edited through the browser. Device destinations are organizational conveniences rather than restrictions: a volume command can target a television, receiver or streaming device.

Integrated LG pairing assists credential entry without automatically saving or activating configuration.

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

The Clonker is still in extreme beta, but it is no longer just a collection of ambitious electronics, colorful wires, and questionable design decisions.

**The Monster actually controls things now.**

The physical remote operates multiple home theater systems, with rechargeable power, room selection, tactile navigation and playback controls, device-specific volume behavior, OLED feedback and configurable Custom Actions.

Native Roku, Denon and LG webOS control coexist with generic HTTP and Wake-on-LAN commands through the same beloved Dumb Queue™.

Shared cooperative transports, defensive resource management, the Flight Recorder and Native Failure Fingerprinter support ongoing reliability work. Network failures remain an active engineering concern.

**Standardize the plumbing. Personalize the behavior.**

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

### What's Next?

The Monster remains a working experimental remote. Reliability, battery performance, tactile feedback and additional device compatibility are continuing areas of development.

For active work, see [Current Investigation](docs/CURRENT_INVESTIGATION.md). For the story of how we got here, see [Development History](docs/DEVELOPMENT_HISTORY.md).

**The software talks to the equipment.**

**The switches talk to the software.**

**And Jason Bourne is now licensed to mute.**

---

## Documentation

| Document | Purpose |
|---|---|
| [Architecture](docs/ARCHITECTURE.md) | System design and boundaries |
| [Hardware Design](docs/HARDWARE_DESIGN.md) | Components, GPIO and wiring |
| [Hardware Parts List](docs/HARDWARE_PARTS_LIST.md) | Parts and mounting dimensions |
| [Configuration](docs/CONFIGURATION.md) | Schema, editor and recovery |
| [Configuration Redesign](docs/CONFIGURATION_REDESIGN.md) | Architectural design record |
| [Recipes](recipes/) | Example configurations |
| [Firmware & Network](docs/FIRMWARE_NETWORK.md) | Networking and diagnostics |
| [Device Adapter Design](docs/DEVICE_ADAPTER_DESIGN.md) | Protocol encapsulation and resource ownership |
| [Operating Modes](docs/OPERATING_MODES.md) | Physical mode switches |
| [Development](docs/DEVELOPMENT.md) | Platform baseline and development workflow |
| [Current Investigation](docs/CURRENT_INVESTIGATION.md) | Rolling engineering checkpoint |
| [Development History](docs/DEVELOPMENT_HISTORY.md) | Historical milestones and test evidence |
| [CircuitPython Platform Tuning](docs/CIRCUITPYTHON_PLATFORM_TUNING.md) | Platform resources and settings |
| [TCP Gremlin Investigation](docs/TCP_GREMLIN_INVESTIGATION.md) | Native networking failure investigation |
| [Python Execution Context Investigation](docs/PYTHON_EXECUTION_CONTEXT_INVESTIGATION.md) | Interpreter resource experiments |
| [Transport Failure Laboratory](firmware/tests/TRANSPORT_FAILURE_LAB.md) | Controlled transport experiments |

This is a personal, experimental maker project, not a finished commercial product. The technical documents distinguish implemented features, experimental findings and planned work.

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
