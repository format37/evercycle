setcpm(60/4)

// pad
$: note("<[f3,a3,c4,e4] [a3,c4,e4,g4] [d3,f3,a3,e4] [c3,e3,g3,b3]>").s("supersaw").attack(1.5).release(3).lpf(1200).gain(0.22).room(0.9).roomsize(10)

// sub
$: note("<f1 a1 d1 c1>").s("sine").attack(0.5).release(1.5).gain(0.45)

// glass
$: n("<[0 ~ 4 ~] [~ 2 ~ 7] [4 ~ ~ 1] [~ 6 2 ~]>").scale("C5:major").s("sine").fm(2).fmh(3.01).fmdecay(0.4).fmsustain(0).decay(1.2).sustain(0).gain(0.2).delay(0.5).delaytime(0.5).delayfeedback(0.55).pan(sine.slow(7))

// pulse
$: note("c3*4").s("triangle").decay(0.25).sustain(0).lpf(600).gain(sine.range(0.05, 0.18).slow(12))
