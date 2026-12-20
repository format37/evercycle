setcpm(118/4)

// kick
$: s("bd ~ ~ ~ ~ ~ bd ~ ~ bd ~ ~ ~ ~ ~ ~").bank("RolandTR808").gain(0.95)

// clap
$: s("~ ~ ~ ~ cp ~ ~ ~ ~ ~ ~ ~ cp ~ ~ ~").bank("RolandTR808").gain(0.6).room(0.2)

// cowbell
$: s("~ ~ cb ~ ~ ~ ~ cb ~ ~ cb ~ ~ ~ ~ ~").bank("RolandTR808").gain(0.3)

// hats
$: s("hh hh oh hh hh hh oh hh").bank("RolandTR808").gain(0.3).cut(1)

// bass
$: note("e1 ~ e2 ~ e1 e1 ~ g1 ~ ~ e2 ~ a1 ~ b1 ~").s("sawtooth").lpf(700).lpq(8).decay(0.14).sustain(0).gain(0.6)
