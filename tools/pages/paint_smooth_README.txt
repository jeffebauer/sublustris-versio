Letting go of a frozen pad: on demo 02 ("Freeze, then paint") the pad is smooth while it's held, then wavers like a chorus within half a second of the last tap. It's the hall's slow movement (the modulation floor, what keeps a long HALL tail from ringing as hard lines). FREEZE takes it out so a pad stays still; letting go brings it back in one second, all at once, and the painted high A, the purest line in the pad, starts to wobble (about 1.3 cents held, 8-12 cents half a second after the tap). Which way should letting go sound? Each card starts about 4 s before the tap that lets go (card 8: before the new playing) and runs 10 s past it. The versions are level-matched over the 6 s after that moment. Pick card by card; Blind hides and shuffles the versions.

T_today                 v1.0.84, as on the beta: the movement comes back in 1 s, a straight line.
A_eases_back            The movement eases back in over about 8 s, gently at the start and at the end, while the pad fades as today. On demo 02 the painted A wobbles 2.7-4 cents in the first two seconds instead of 8-12, and reaches today's movement by about 6 s. PLATE and HALL only. Its cost: the same slower return when you play into a held endless HALL or PLATE tail (card 8). +24 bytes of flash (12 are free today, so it needs a saving first).
B_still_until_you_play  A released pad fades as still as it was held; the next thing you play brings the movement back, as today. On demo 02 the painted A stays at 1-1.6 cents to the end (and sits about 0.4 dB louder: its lines aren't smeared). PLATE and HALL only. Its cost: a let-go pad's tail rings as clear lines, which HALL's deeper movement was picked to avoid on long tails. +40 bytes of flash (needs a saving first).

What to listen for: in the second after the tap, does the pad (and the painted high A) suddenly go seasick (today), drift gently into movement (A), or stay a still, clear fade (B)? On cards 3, 4 and 6 the difference is small: a pad frozen from a played chord already carries the movement it had before the freeze. It shows most where something pure was painted in (cards 1 and 2) or a clean piano chord was frozen (card 5).

1  Demo 02 as on the site: BLEND 1 o'clock, the dry piano under it. The tap is at 4 s into the clip.
2  Demo 02, fully wet: the clearest view of the moment.
3  A held chord in HALL, long DECAY (2:30), frozen and let go with nothing playing.
4  A sustained pad in HALL, short DECAY (10:30): the tail is gone in a few seconds, so the change is small.
5  The piano chord from demo 02 frozen alone, bright (TONE 2:30, SIZE 1 o'clock, DECAY 1 o'clock).
6  PLATE, long DECAY: A and B act here too (PLATE's chorus and wander come back with the same timing), but PLATE's movement is gentler, so the change is small.
7  CANYON, long DECAY: A and B don't act in CANYON (they ride on the endless calm, which CANYON doesn't have), so all three versions are today, bit for bit. Listen only to check.
8  A's cost: an endless HALL tail (DECAY fully right) held still after the playing stops, then new keys at 4 s into the clip. Today and B bring its movement back in 1 s (B is today here, bit for bit); A takes about 8 s.

The measurements per card and the click check across each release are in _verify.txt; the 5-minute endless holds and freezes (at your level and 6 dB hotter: every version within 0.2 dB of today, nothing growing) in _checks.txt; the rest in docs/research/paint-wavering-2026-11-30.md.

Since v1.0.85 (ADR 0063) A is the Core's sound and the IV_UNFREEZE_MOTION hook is gone: rebuild this page from
proto/paint-smooth (5d951eb), where the hook lives; on v1.0.85 every version renders as A.
