The ear pressure: you felt a subtle pressure in your ears on the site's Shimmer melody demo. It's real, and it's below hearing: the wet carries a slow rumble under 20 Hz (mostly 1-10 Hz, and a slow drift under 1 Hz that builds over the clip) that the dry lead doesn't have. Headphones turn that into pressure on the eardrum rather than sound. Which version should the reverb keep? Listen on the headphones you heard it with, at the level you heard it at, and pick card by card.

Where it comes from (measured against the dry and with each stage switched off in turn): the tank's own warmth. The always-on Neve saturation in the loop adds a little x² (its even harmonics), which tips the wave to one side; when the tank runs hot (SHIMMER and a long DECAY push it), the soft clip then shaves one side more than the other. Each trip round the loop leaves a tiny offset, and the loop holds what it makes, so it builds into a slow swell under the music. SHIMMER itself isn't the cause: it only makes the tank hotter. On the dark drone (card 5), WEAR's own stages make some too. On the two piano cards (3, 4) most of the rumble is already in the piano recording, dry as well as wet.

A_today       v1.0.82.
B_at_source   The tank's warmth keeps its offset out: the saturation's own added part loses its slow drift (a 40 Hz filter on what it adds, never on the sound itself), so nothing builds up in the loop. The lows of the sound and endless tails are untouched. Saves 320 B of flash.
C_low_cut     A gentle low cut on the wet only, at 20 Hz (2nd order), before TONE and the limiter: what any rumble filter does. Catches every source, WEAR's and the recording's too. Costs 232 B (it doesn't fit alone).
D_both        B and C. Fits in flash (88 B smaller than today).

What doesn't change: the bass. On the two bass-line cards (6, 7) every version keeps 40-80 Hz within 0.1 dB, and the dry is never filtered. On the shimmer cards B and D are 1.6 dB lower at 40-80 Hz: that's the saturation's own low hum (difference tones of the lead's notes; the dry lead has nothing there), not the music's bass. The numbers per card are in _verify.txt.

1  Shimmer melody (demo 06), at the demo's BLEND (1 o'clock): what you heard on the site.
2  The same, 100 % wet: the rumble at its plainest.
3  Freeze, then paint (demo 02), HALL.
4  Bloom swell (demo 05), CANYON.
5  Dark drone, WEAR's whole range (demo 10), CANYON at BLEND 4 o'clock. Its DECAY is endless, where the loop's warmth already rests, so B is the same as A here (and D as C): what's left is WEAR's, which only the low cut takes.
6  HALL over keys and a bass line, 100 % wet: do the lows stay as full?
7  CANYON over the same, 100 % wet.

Things to listen for: on headphones, does the pressure in your ears go away (B, C, D) while the shimmer stays as wide and warm? On cards 6 and 7, does the bass sound the same in every version? Small speakers can't play any of this; the differences live only on headphones or a subwoofer.
