setcpm(72/4)

// pad
$: note("<[d3,a3,f4] [bb2,f3,d4] [g2,d3,bb3] [a2,e3,c4]>").s("sawtooth").attack(1.2).release(2.5).lpf(sine.range(500, 1400).slow(16)).gain(0.3).room(0.8).roomsize(8)

// drone
$: note("d2").s("sine").attack(0.8).release(2).gain(0.4)

// bells
$: n("0 ~ 4 ~ ~ 7 ~ <2 9>").scale("D4:minor").s("triangle").decay(0.6).sustain(0).gain(0.25).delay(0.6).delaytime(0.42).delayfeedback(0.6).room(0.6)

// texture
$: s("pink").gain(sine.range(0.02, 0.07).slow(8)).lpf(1800).hpf(300)
