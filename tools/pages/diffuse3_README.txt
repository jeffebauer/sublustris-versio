DIFFUSE, third try: echoes that melt. On the test firmware you asked why you hear only one clear repeat at low DIFFUSE, and said you hoped the echoes would slowly diffuse into the reverb. This version replaces the fixed set of early echoes with a real repeating echo (a delay with feedback) whose every repeat is a little blurrier than the one before, and which pours each repeat into the reverb as it goes. Noon and everything above it are exactly the test firmware's.

How it works, in plain words
- Each repeat goes round a loop: a delay, then a small "smearing" stage (a diffuser, the same kind of part a reverb uses to turn a click into a wash), then a gentle tone filter, and back. Every trip round smears it a bit more and darkens it a little, so the first repeat is crisp, the next softer, the next a cloud.
- Every repeat also feeds the reverb itself, so as the echoes fade and blur they hand over into the tail: delay into reverb.
- SIZE sets how far apart the repeats are: about 75 ms at small SIZE (a quick flutter, still separate), about 160 ms at big SIZE (slow, countable bounces). Turning SIZE glides the spacing like a tape delay's time knob, so the repeats bend in pitch a little while it moves (under a semitone), never a click.
- DIFFUSE sets how fast they melt: fully left, three to five clear repeats that blur slowly; towards noon, fewer and softer, smeared from the first one; at noon the echo is gone and it is today's sound.

The versions
A_today     Sublustris v1.0.86 as it is (WEAR fully left).
B_test_0    The test firmware on your module now, DIFFUSE fully left: Moorer's fixed early echoes (the "one clear repeat").
C_echo_0    New, DIFFUSE fully left: the clearest repeats, melting slowly.
D_echo_15   New, about 8:30: the repeats soften sooner.
E_echo_30   New, about 10 o'clock: one or two clear repeats, then a smear.
F_echo_45   New, just before noon: a soft blur behind each note, barely an echo.
G_echo_50   New, noon: should sound exactly like the test firmware at noon (checked to the bit).

Every version on a card is matched to the others' middle loudness, so you're hearing texture, not level.

What to listen for
- Count the repeats after each sound. On B you should hear one slap; on C three to five.
- Listen to each repeat compared with the one before: is it softer, smeared, darker? That's the "melting".
- Compare small and big SIZE on the same sound (01 with 02, 03 with 04, 05 with 06): flutter versus slow bounces.
- Going C, D, E, F, G is the knob's journey from echo to wash; ask whether the steps feel even.

The cards
01  Click and snare, HALL, small SIZE: the clearest view. The lone click at the start shows each repeat on its own; the snare hits get a quick flutter behind them.
02  Click and snare, HALL, big SIZE: the same with slow, countable bounces. Listen for the third and fourth repeats blurring.
03  Dub stabs (site demo 03), HALL, small SIZE: a tight slap-back on every stab.
04  Dub stabs, HALL, big SIZE: the dub delay in a hall: do the stabs' repeats melt into the reverb the way you hoped?
05  Picked guitar (site demo 07, no WEAR automation), HALL, small SIZE: a short shimmer of repeats on each pluck.
06  Picked guitar, HALL, big SIZE: longer repeats; listen for whether they clutter the playing or float behind it.
07  Dub stabs, PLATE, SIZE noon: the plate's brighter, denser answer with the echoes.
08  Picked guitar, CANYON, SIZE noon: CANYON swells in slowly, so the repeats arrive before the swell and lead into it.
