setcpm(174/4)

// break
$: s("bd ~ ~ ~ sd ~ ~ ~ ~ ~ bd ~ sd ~ ~ ~").bank("RolandTR909").gain(0.9)

// hats
$: s("hh*8").bank("RolandTR909").gain("0.4 0.25")

// ghost snares
$: s("~ ~ ~ sd ~ ~ ~ ~ ~ sd ~ ~ ~ ~ ~ sd").bank("RolandTR909").gain(0.25)

// reese bass
$: note("<f1 f1 ab1 eb1>").s("sawtooth").lpf(sine.range(250, 900).slow(4)).lpq(4).gain(0.6)

// pad
$: note("<[f3,ab3,c4] [eb3,g3,bb3]>/2").s("triangle").attack(0.4).release(1.5).gain(0.25).room(0.5)
