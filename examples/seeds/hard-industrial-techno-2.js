setcpm(150/4)

// kick
$: s("bd*4").bank("RolandTR909").shape(0.6).gain(0.75)

// offbeat clank
$: s("~ cb ~ cb ~ cb ~ cb").bank("RolandTR808").speed(0.6).distort(1).hpf(800).gain(0.25)

// snare roll
$: s("~ ~ ~ ~ ~ ~ ~ [sd sd sd sd]").bank("RolandTR909").gain(0.45).room(0.4)

// drone
$: note("f1").s("sawtooth").lpf(sine.range(120, 500).slow(16)).lpq(10).gain(0.45)

// acid line
$: note("f2 f2 gb2 f2 ~ f3 f2 eb2").s("sawtooth").lpf(sine.range(400, 2200).slow(4)).lpq(12).decay(0.1).sustain(0).distort(0.8).gain(0.35)
