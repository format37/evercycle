setcpm(124/4)

// kick
$: s("bd*4").bank("RolandTR909").gain(0.85)

// open hat on the offbeat
$: s("~ oh ~ oh ~ oh ~ oh").bank("RolandTR909").gain(0.35).cut(1)

// rim
$: s("~ ~ rim ~ ~ rim ~ [~ rim]").bank("RolandTR909").gain(0.4).delay(0.3).delaytime(0.375).delayfeedback(0.4)

// dub chord
$: note("~ [a3,c4,e4] ~ ~ ~ ~ [a3,c4,e4] ~").s("sawtooth").lpf(sine.range(500, 1600).slow(8)).decay(0.25).sustain(0).gain(0.4).room(0.5).delay(0.5).delaytime(0.375).delayfeedback(0.55)

// sub bass
$: note("a1 ~ ~ a1 ~ ~ a1 ~").s("sine").decay(0.3).sustain(0.2).gain(0.7)
