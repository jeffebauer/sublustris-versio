The low shadow under a long tail: on a long PLATE or HALL, a lead or a high part with no bass of its own grows a faint low hum underneath it in the reverb. It isn't the tank ringing low: the warmth inside the loop (the always-on Neve colour, a little x²) makes soft difference tones between the notes on every trip round the loop, and a long tail keeps more trips of them. Music that already has bass hides it (it sits 18-40 dB under there). It was what made our long tails measure "bassier" than Plateau. Which version should the reverb keep? Listen on headphones or a subwoofer, level-matched, and pick card by card.

A_today       v1.0.83, as on the beta.
B1_mean_200   The warmth's own lows are filtered out: everything the loop's saturation adds (the warmth, and the soft clip if it's ever reached) loses what's under 200 Hz before it goes back into the loop, so its difference tones can't settle in the bass. The notes' own lows are never filtered. The shadow drops about 8-9 dB at 63 Hz and 5 dB at 125 Hz; nothing above 250 Hz moves.
B2_x2_hp_200  The same idea, applied to the warmth alone (the soft clip keeps working at every frequency, which is the safer build). Sounds like B1: the shadow 9-10 dB lower at 63 Hz.
C1_gentle     The warmth eases off as the tail gets longer: past a 2.3 s tail it shrinks in proportion (half as much at 4.6 s, a fifth at 12 s). The shadow drops about 15-20 dB on the long cards; on long HALL the warmth's slight brightening of 1-2 kHz (about 2 dB) goes too.
C2_matched    The warmth eases off faster (with the square of the tail's length), so a long tail carries as much warmth colour as a 2.3 s one does: the shadow drops 28-34 dB, as good as gone, and so does that slight 1-2 kHz sheen on long HALL. Short tails keep their warmth as today.

What to listen for: under the lead on cards 1, 2 and 4, a soft low murmur or hum that follows the notes (A) against a cleaner, lighter bottom (B, then C1, then C2 the cleanest). And whether the tail keeps its warmth: does C2's long HALL sound thinner or plainer than A, or just cleaner? Cards 5-7 are controls: they should sound the same in every version (on 6 and 7 most of them are A bit for bit).

1  A bass-less lead on a long PLATE (DECAY 0.7, about 12 s).
2  The same lead on a long HALL (DECAY 0.8): where the shadow is strongest today.
3  Keys in HALL (DECAY 0.7): the one case with bass where the warmth moves the lows (63 Hz, about 1 dB).
4  A demo 06-like lead: HALL, SHIMMER, DECAY 0.75, the lead peaking at -6 dBFS.
5  Control: the real piano (VCSL's Steinway B) with its own bass on a long PLATE. Its low notes should stay as full in every version.
6  Control: your usual endless CANYON (WEAR about 10 o'clock, MOTION 9 o'clock), a pad in the green. At endless the warmth is already resting, so every version here is A.
7  Control: a short PLATE (DECAY 0.3). C changes nothing under a 2.3 s tail (C1 and C2 are A here); B only a hair.

Flash and CPU, the measurement numbers and the safety checks are in _verify.txt and docs/research/bass-buildup-2026-11-29.md.
