# 0065 — Diffusio: a second, cold flavour of the firmware

**Status:** Accepted, 3 Dec 2026 (the owner's answers). Low end picked 3 Dec (below). No SPEC change yet: the flavour ships only once it has a release.

**Context:**
- **The request:** a Modwiggler player (2 Dec 2026) asked to "replace WEAR with DIFFUSE": "I prefer ice cold reverbs… a nice DIFFUSE on a reverb is hard to come by".
- **What's built:** a cold build where WEAR's knob is a live DIFFUSE and WEAR's chain and the Neve are compiled out (`COLD_DIFFUSE=1` / `IV_COLD_DIFFUSE`, `proto/diffuse-fw` `bec5c54`). It lapped clean (`docs/research/m3-diffuse-test-bec5c54-lap.log`), and the owner is playing it at the rack.
- **A newer low end:** melting echoes (`proto/diffuse-echo`, `renders/diffuse3` and `renders/diffuse4`). The owner is "really enjoying" it. As built it is ~1.4 KB over the flash budget.
- **The owner's question:** how to offer several flavours of the firmware as public releases.

**Decision:**
- **One codebase, a build switch.** The cold flavour merges into `main` behind `COLD_DIFFUSE`. The normal build stays byte-identical, so every fix reaches both flavours, and there is no long-lived second branch.
- **The name is Diffusio** (Latin, "a spreading out"), beside Sublustris. Its `.bin` would be named in the `sublustris_versio-diffusio_v<version>.bin` style. Whether it's styled "Sublustris Versio Diffusio" or "Diffusio Versio" is still to settle.
- **Its own release schedule:** the owner's pick over releasing with every main version.
  - It is released when it is ready or changed, with its own notes, not with every `main` release.
  - It goes out first as a beta pre-release (ADR 0046) from a `beta/diffusio` branch, with a PR into `main`.
- **The plugin gets a flavour switch inside:** one plugin, WEAR or DIFFUSE.
  - Parameter keys stay unchanged (memory "plugin identity"), so saved sets still open.
  - The switch is an added parameter.
- **The low end is the melting echoes (v3)**, picked on `renders/diffuse4` (3 Dec): SIZE fully left gives repeats 25 ms apart ("a different flavor than the flam-like slower times"), rising to about 300 ms fully right (the owner preferred longer than the pages' 190 ms; the echo line is stored more compactly or moved to SDRAM to fit). Fully left, the repeats are a bit louder and last longer than on the pages; no ping-pong for now (it doubles the echo memory). v2's stone-room taps drop out.

**Consequences:**
- **Every Core change is checked in both flavours:**
  - flash for both: the cold build has 212 B left today, and v3 needs ~1.4 KB found first;
  - the desktop SAME, with the cold path's renders added to the goldens;
  - a lap for each flavour that a release carries.
- **Shared version numbers:** a Diffusio release names the `main` version it's built on, for example "Diffusio, on v1.0.86". So the schedule is its own, but the code isn't.
- **Tooling to do:**
  - `make_release.sh` builds and names the Diffusio `.bin`, and gets a Diffusio read-me;
  - the site gets a second download and a demo or two;
  - the plugin gets its switch.
- **Not decided here:** the name's styling, and whether Diffusio keeps MOTION's radio and tape sides (the test build does).
