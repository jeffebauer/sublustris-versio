SUBLUSTRIS VERSIO DIFFUSIO {{VERSION}}: a cold, clear flavour of Sublustris
By Jesse Bauer (Ombra Audio), https://jessebauer.xyz

Sublustris Versio is firmware for the Noise Engineering Versio. Not affiliated with or endorsed by Noise Engineering.

Diffusio is a second flavour of Sublustris for players who like their reverbs ice cold. It is the same reverb with one knob changed: WEAR becomes DIFFUSE. Turned down, you get clear repeats that melt one by one into the reverb; at noon, Sublustris's own diffusion; turned up, a blooming cloud. WEAR's tape, bucket-brigade and grit textures and its warm Neve colour are gone, so the sound stays clean all the way. Everything else plays as in Sublustris.

This is a beta: it runs well on my module, but it's new. Firmware only for now (the plugin will get a WEAR / DIFFUSE switch later).
{{NOTES}}


FIRMWARE FOR THE VERSIO

File: {{FIRMWARE}}
Diffusio replaces the module's firmware entirely, and you can go back just as easily.

!! NEVER CONNECT USB AND EURORACK POWER AT THE SAME TIME.

1. Power off your case. Take the Versio out and unplug the Eurorack power cable from the module.
2. Plug a micro-USB cable that carries data into the Daisy Seed on the back of the module, and the other end into your computer.
3. In Chrome, open Noise Engineering's Firmware Swap app (https://noiseengineering.us/portal/firmware) and choose your Versio.
4. Choose "Select Custom File" and pick {{FIRMWARE}}. Click "Connect", then "Change Firmware", and wait until it reports that it's done.
5. Unplug USB, put the module back in the case, reconnect the Eurorack power and power on. The four LEDs play a short sweep (blue, violet, white) to show it has loaded.
To go back to Sublustris, flash its firmware the same way (https://github.com/jeffebauer/sublustris-versio/releases/latest). To go back to Noise Engineering's firmware, pick any from the app's list.

The Versio's printed labels don't match. Knobs counted top to bottom, left to right:
  Top left knob BLEND · top right DECAY · centre upper TONE · left middle DIFFUSE · right middle SIZE · centre lower MOTION · right lowest DEPTH
  Top switch SPACE · bottom switch ONSET · button FREEZE / PAINT
  Jacks: CV for BLEND, TONE, DECAY, DEPTH (top row); DIFFUSE, MOTION, SIZE and the FREEZE gate (second row); In L, In R, Out L, Out R (bottom row)
  Four LEDs, left to right: input L, input R, output L, output R
The CV inputs take 0 to 5 V, added to the knob. The FREEZE gate needs about 2 V. For mono, patch In L only.


WHAT'S DIFFERENT FROM SUBLUSTRIS

DIFFUSE (WEAR's knob and its CV jack):
  Fully left: clear repeats that melt. Each repeat goes round a loop with a small diffuser in it, so every pass comes back a little softer, darker and more smeared than the last, until the echoes melt into the reverb. They're mono: they don't bounce left and right, and they widen as they blur.
  Towards noon: the repeats blur sooner and fade, and the reverb's own diffusion comes in.
  Noon: Sublustris's diffusion exactly, without the warm colour.
  Fully right: the blooming cloud. Attacks smear into a soft swell, and the tail is denser and smoother.
  It's a live knob: turn it while you play or while a tail holds.

SIZE, with DIFFUSE below noon, also sets the gap between the repeats: about 25 ms fully left (a fast, buzzy flutter), about 87 ms at noon, about 300 ms fully right (slow, separate echoes). Turning it works like a digital delay's time knob: the repeats at the old gap fade out while repeats at the new gap fade in, so the pitch never bends. It still sets the size of the space as in Sublustris.

DEPTH with the echoes:
  NATURAL: the echoes start at once, and DEPTH holds back only the reverb (up to 250 ms), so it sets how long the repeats play alone before the space comes in.
  BLOOM: the reverb swells in over DEPTH's time (0.1 to 4 s), and a longer swell keeps the repeats clear for longer before they melt.
  SHIMMER: as in Sublustris, how much octave-up shimmer you hear.

A little air: a gentle exciter above the reverb adds back the sparkle WEAR used to give the top end, and PLATE and HALL ring a little brighter at TONE noon.

Everything else (BLEND, DECAY and the endless setting, TONE, MOTION's cassette and radio sides, SPACE, ONSET, FREEZE / PAINT, the LEDs) plays as in Sublustris; its read-me describes them: https://github.com/jeffebauer/sublustris-versio/releases/latest


THINGS TO TRY

- Melting echoes: HALL, DIFFUSE fully left, SIZE at noon, DECAY at 1 o'clock. Play short plucks or stabs and listen to each repeat soften into the tail.
- Flutter: PLATE, DIFFUSE fully left, SIZE fully left. A fast buzz of repeats with its own colour.
- Slow echoes into a cloud: CANYON, SIZE fully right, DIFFUSE at 10 o'clock, BLOOM with DEPTH at 2 o'clock.
- Ice cloud: HALL, DIFFUSE fully right, DECAY just into endless, TONE at 1 o'clock.


FEEDBACK

This is a beta, and your ears are what shape it. Bugs and sound ideas are welcome on GitHub Issues (https://github.com/jeffebauer/sublustris-versio/issues) or in the Modwiggler thread:
- How the repeats and the melt feel, and whether 25 ms to 300 ms is the right range.
- Any knob that feels dead, too touchy, or doesn't do what its name suggests.
- Anything that clicks, crackles or sounds broken, with the settings in panel names and what you were doing (a fast switch or knob move while frozen, say), and a short recording if you can.


LICENCE

Version {{VERSION}}, built from commit {{COMMIT}}. Source: {{SOURCE}}
Sublustris's own code is MIT (LICENSE). The firmware uses libDaisy (MIT), the STM32 HAL (BSD-3-Clause) and CMSIS (Apache-2.0), and no JUCE. Notices: NOTICE.

Versio is a trademark of Noise Engineering.

Thanks!
