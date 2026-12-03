Diffusio: fixes for your rack notes. On the test firmware (B+D, 5d0c072) you heard three things: it felt quieter, at SIZE and DIFFUSE low a resonance spiked with plucks and stabs and the output LEDs went red, and the top end sounded muted. The measures (docs/research/diffusio-rack-fixes-2026-12-03.md) found the spike real and the dull top real; "quieter" was mostly the missing top. Each fix below is its own version; everything else is the test firmware exactly.

The versions
A_today         The test firmware on your module (5d0c072).
B_spike_fix     Fully left, the echoes sit 3 dB lower in the wet (they still repeat as long), and at the shorter gaps (SIZE under about 1 o'clock: under 110 ms) the loop also eases back towards fewer, quieter repeats, most of all at the fastest flutter. Over the measures' 896 hot plucks and stabs the limiter now takes at most 2.6 dB (was 5.4) and the red LEDs light on about 1 block in 1,200 on average (was 1 in 40); on card 01 they go from 38 % of the time to none. Fully left the reverb is about 1.5 dB quieter than A (still 2-3 dB louder than v1.0.86 there). It only changes the echoes, so DIFFUSE noon and up sound exactly like A.
C_brighter      The repeats lose less top each time round (their filter opened from 6 kHz to 10 kHz fully left, 3 to 5 kHz at noon), and PLATE's and HALL's tails keep a bit more of their highs at TONE noon (TONE's ends unchanged; CANYON already keeps its highs, so at DIFFUSE noon CANYON's C is A). On its own it makes the spike a touch worse (brighter repeats peak higher): it's meant to go with B.
D_brighter_air  C, plus a little "air" after the reverb: a tiny exciter (the Aphex idea) that makes new shimmer above 12 kHz from the reverb's own top, where HALL and CANYON have almost none. It's roughly the air WEAR at noon used to add, without the tape.
E_all           B and D together.

Every version on a card is matched to the others' middle loudness, so you hear the colour, not a level jump. (The level on its own is a separate question below.)

On cards at DIFFUSE noon the echoes aren't running, so B is the same as A there and E the same as D (checked to the bit); those cards carry A, C and D only (the two CANYON cards A and D, since C is A there too).

What to listen for
- B against A on cards 01-03: does the ringing build-up on the low notes go away, and do the repeats still feel like the melting echoes you picked? At the fastest gaps B has fewer repeats (a shorter flutter); fully left at longer gaps they last as long as A's, just quieter.
- C against A: is the top more open without the repeats turning harsh or the tail turning thin?
- D against C: does the air bring back the sparkle you missed, or is it too fizzy? (It's added on the reverb only, never the dry.)
- E: the whole set, the one to try on the module if B and D both win.

The cards
01  Hot dub stabs, HALL NATURAL, SIZE fully left (25 ms repeats), DIFFUSE fully left: B2 then F2 and E2, the worst pitches the measures found. Where the spike lives.
02  Hot plucks, HALL, SIZE 0.1 (32 ms), DIFFUSE fully left: four each of F2, E2, B2, F#3.
03  The site's dub stabs on their send, HALL, SIZE 0.1, DIFFUSE 9 o'clock, BLEND 10:30: the spike in a mix.
04  Picked guitar, HALL, DIFFUSE noon, full wet: the top end of the tail.
05  Picked guitar, CANYON, DIFFUSE noon, BLEND noon: the top end in a mix.
06  A slow pad, CANYON, DIFFUSE noon, full wet: air on a long wash.
07  A drum loop, PLATE, SIZE noon (87 ms repeats), DIFFUSE 0.25: the repeats' top and PLATE once.
08  Picked guitar, HALL BLOOM, a long swell (DEPTH 0.85, D holding the melt), DIFFUSE 0.3, BLEND noon.

The questions
1. The spike: B or A? If B, are the fastest flutters now too short, or just right?
2. The top: A, C or D? If D, more air, less, or about right?
3. Level: with the page level-matched, does the reverb still feel small next to v1.0.86? (Measured on music: at DIFFUSE noon every version is within 0.2 dB of v1.0.86 with WEAR at noon; fully left A is 3-5 dB louder than v1.0.86 and E 2-3 dB; _verify.txt has the numbers.) If it still feels small on the module, a fixed 1-2 dB lift on the wet is easy to add.
