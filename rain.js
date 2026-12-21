// 20261221-013150, versions 16 to 50: 35 versions, 752 cycles, 170 bpm, about 17.7 minutes.
// Made by evercycle.cylinder. Paste into https://strudel.cc and press play: each section plays one version
// for as long as it played in the session, then the whole set repeats.

setcpm(170/4)

// version 16, cycle 0 for 12: Sink the city into a slow F# pedal, stretch the harmony into dark orchestral swells and let a distant wordless choir replace the high replies. Leave j
const v16 = stack(
  // skyline — broad analog horn climbing out of the night
  note("<[c#4@3 f#4@5] [e4@5 ~@3] [a3@3 c#4@5] [b3@4 ~@4] [f#3@3 a3@2 c#4@3] [e4@4 d4@4] [c#4@6 ~@2] [g#3@3 b3@3 ~@2]>").slow(2)
    .s("supersaw").unison(7).detune(0.38).spread(0.84)
    .penv(-1.65).pdecay(0.86).vib(3.4).vibmod(0.16)
    .adsr("0.78:1.65:0.58:3.6")
    .hpf(125).lpf(sine.range(520,1850).slow(16)).lpq(1.65)
    .lpenv(1.65).lpattack(0.92).lpdecay(1.45).lpsustain(0.12)
    .pan(sine.range(0.34,0.66).slow(16))
    .room(0.84).roomsize(8).delay(0.32).delaysync(3/8).delayfeedback(0.48)
    .gain(sine.range(0.24,0.36).slow(12)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // smog — low orchestral chords unfolding behind the brass
  note("<[f#2,c#3,a3,e4] [f#2,c#3,g#3,b3] [d3,a3,c#4,e4] [c#3,g#3,b3,d4] [f#2,c#3,a3,c#4] [f#2,b2,e3,a3] [e3,b3,d4,f#4] [c#3,g#3,b3,e4]>").slow(2)
    .s("supersaw").unison(7).detune(0.46).spread(0.95)
    .adsr("1.65:2.2:0.46:3.8")
    .hpf(105).lpf(sine.range(390,1380).slow(16)).lpq(1.15)
    .lpenv(1.1).lpattack(2.4).lpdecay(1.9).lpsustain(0.08)
    .phaser(0.08).phaserdepth(0.46)
    .room(0.78).roomsize(8).delay(0.16).delaysync(3/8).delayfeedback(0.36)
    .gain(sine.range(0.16,0.24).slow(12)).orbit(3),
  // rain — a fine metallic wash drifting between distant buildings
  s("<pink [pink@3 ~] pink [~ pink@3]>").slow(2)
    .adsr("1.35:1.8:0.42:3.2")
    .hpf(1700).bpf(sine.range(2200,4800).slow(16)).bpq(0.85)
    .pan(sine.range(0.24,0.76).slow(12))
    .phaser(0.12).phaserdepth(0.35)
    .room(0.78).roomsize(7).delay(0.18).delaysync(3/8).delayfeedback(0.36)
    .gain(sine.range(0.035,0.095).slow(8)).orbit(4),
  // voices — a wordless transmission surfacing beyond the towers
  note("<~ [a3,e4] ~ [g#3,b3] ~ [a3,c#4] [b3,f#4] ~>").slow(2)
    .s("gm_choir_aahs").vib(2.7).vibmod(0.12)
    .adsr("1.85:1.6:0.38:4.5")
    .hpf(240).lpf(sine.range(680,1950).slow(16)).lpq(0.9)
    .pan(sine.range(0.32,0.68).slow(16))
    .room(0.91).roomsize(9).delay(0.28).delaysync(5/8).delayfeedback(0.45)
    .gain(sine.range(0.14,0.23).slow(12)).orbit(7)
)

// version 17, cycle 12 for 8: Let a huge bending brass call hang over darker suspended strings, bring the choir closer, and sound one lonely glass bell through the rain.
const v17 = stack(
  // skyline — a great descending brass call with a slow pitch scoop
  note("<[c#4@5 a3@3] [f#3@6 ~@2] [~@3 e4@5] [d4@3 c#4@5] [a3@4 c#4@4] [f#4@6 e4@2] [b3@5 ~@3] [g#3@3 c#4@5]>").slow(2)
    .s("supersaw").unison(7).detune(0.52).spread(0.92)
    .penv(-2.8).pdecay(1.18).vib(3.1).vibmod(0.19)
    .adsr("0.92:1.85:0.55:4.2")
    .hpf(115).lpf(sine.range(460,1550).slow(16)).lpq(1.8)
    .lpenv(2.15).lpattack(1.25).lpdecay(1.65).lpsustain(0.08)
    .pan(sine.range(0.38,0.62).slow(12))
    .room(0.87).roomsize(9).delay(0.34).delaysync(5/8).delayfeedback(0.46)
    .gain(sine.range(0.23,0.34).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // smog — suspended string harmonics slowly changing colour over the pedal
  note("<[f#2,c#3,e3,g#3] [f#2,b2,c#3,a3] [d3,a3,e4,f#4] [c#3,g#3,b3,f#4] [f#2,c#3,g#3,a3] [f#2,b2,e3,c#4] [e3,b3,f#4,g#4] [c#3,g#3,b3,d4]>").slow(2)
    .s("supersaw").unison(7).detune(0.58).spread(0.98)
    .adsr("2.1:2.8:0.42:4.6")
    .hpf(125).lpf(cosine.range(340,1120).slow(16)).lpq(1.25)
    .lpenv(1.35).lpattack(2.65).lpdecay(2.4).lpsustain(0.06)
    .phaser(0.065).phaserdepth(0.52)
    .room(0.82).roomsize(9).delay(0.19).delaysync(5/8).delayfeedback(0.38)
    .gain(sine.range(0.14,0.22).slow(16)).orbit(3),
  // rain — a fine metallic wash drifting between distant buildings
  s("<pink [pink@3 ~] pink [~ pink@3]>").slow(2)
    .adsr("1.35:1.8:0.42:3.2")
    .hpf(1700).bpf(sine.range(2200,4800).slow(16)).bpq(0.85)
    .pan(sine.range(0.24,0.76).slow(12))
    .phaser(0.12).phaserdepth(0.35)
    .room(0.78).roomsize(7).delay(0.18).delaysync(3/8).delayfeedback(0.36)
    .gain(sine.range(0.035,0.095).slow(8)).orbit(4),
  // voices — high wordless swells answering the falling horn
  note("<[a3,c#4] ~ [a3,e4] [g#3,b3] ~ [c#4,e4] [b3,f#4] [g#3,c#4]>").slow(2)
    .s("gm_choir_aahs").vib(2.4).vibmod(0.16)
    .adsr("1.55:2.1:0.44:4.8")
    .hpf(280).lpf(cosine.range(720,2100).slow(12)).lpq(0.95)
    .pan(sine.range(0.26,0.74).slow(16))
    .room(0.88).roomsize(9).delay(0.24).delaysync(3/4).delayfeedback(0.42)
    .gain(sine.range(0.15,0.24).slow(16)).orbit(7),
  // beacon — one glass bell dissolving into the wet neon distance
  note("<~ ~ [~ c#5] ~ ~ ~ ~ ~>").slow(2)
    .s("sine").fm(3.4).fmh(3.01).fmdecay(1.25).fmsustain(0.06)
    .adsr("0.12:2.8:0:5.2")
    .hpf(420).lpf(sine.range(1800,3800).slow(12))
    .pan(sine.range(0.28,0.72).slow(16))
    .room(0.94).roomsize(10).delay(0.43).delaysync(5/8).delayfeedback(0.56)
    .gain(0.23).orbit(6)
)

// version 18, cycle 20 for 12: Fade the choir out into the rain; let a low, bending analog horn rise through a darker string drone, with two distant electric-piano notes hanging in 
const v18 = stack(
  // horizon — solitary analog horn swelling up from below the skyline
  note("<[~@3 c#4@5] [a3@6 ~@2] ~ [e4@3 d4@5] [c#4@6 ~@2] ~ [b3@5 a3@3] [g#3@3 f#3@5]>").slow(2)
    .s("supersaw").unison(7).detune(0.37).spread(0.88)
    .penv(-4.5).pdecay(1.65).vib(3.7).vibmod(0.13)
    .adsr("1.38:2.6:0.48:5.6")
    .hpf(105).lpf(sine.range(350,1050).slow(16)).lpq(2.2)
    .lpenv(2.4).lpattack(1.85).lpdecay(2.2).lpsustain(0.04)
    .pan(sine.range(0.42,0.58).slow(16))
    .room(0.91).roomsize(10).delay(0.31).delaysync(7/8).delayfeedback(0.48)
    .gain(cosine.range(0.19,0.29).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // nightfall — dark suspended strings opening slowly above the city
  note("<[f#2,c#3,g#3] [d3,a3,c#4] [f#2,e3,a3] [c#3,g#3,d4]>").slow(4)
    .s("supersaw").unison(6).detune(0.46).spread(0.96)
    .adsr("3.6:3.2:0.51:6.4")
    .hpf(118).lpf(sine.range(270,830).slow(16)).lpq(1.45)
    .lpenv(1.1).lpattack(3.8).lpdecay(3.6).lpsustain(0.12)
    .phaser(0.045).phaserdepth(0.62)
    .room(0.88).roomsize(10).delay(0.16).delaysync(7/8).delayfeedback(0.32)
    .gain(cosine.range(0.13,0.2).slow(16)).orbit(3),
  // rain — a fine metallic wash drifting between distant buildings
  s("<pink [pink@3 ~] pink [~ pink@3]>").slow(2)
    .adsr("1.35:1.8:0.42:3.2")
    .hpf(1700).bpf(sine.range(2200,4800).slow(16)).bpq(0.85)
    .pan(sine.range(0.24,0.76).slow(12))
    .phaser(0.12).phaserdepth(0.35)
    .room(0.78).roomsize(7).delay(0.18).delaysync(3/8).delayfeedback(0.36)
    .gain(sine.range(0.035,0.095).slow(8)).orbit(4),
  // reflections — isolated electric-piano droplets trailing across the stereo field
  note("<~ [~@3 c#5] ~ [~ a4] ~ ~ [~@3 e5] [~@3 b4]>").slow(2)
    .s("gm_epiano1").vib(3.2).vibmod(0.09)
    .adsr("0.24:2.5:0.08:5.8")
    .hpf(320).lpf(cosine.range(1050,2350).slow(16))
    .pan("<0.28 0.72 0.38 0.64>")
    .room(0.94).roomsize(10).delay(0.46).delaysync(5/8).delayfeedback(0.53)
    .gain(sine.range(0.14,0.22).slow(12)).orbit(6)
)

// version 19, cycle 32 for 8: Let the skyline open into a vast, descending synth-brass lament, with a dark minor-ninth string swell, a distant glass chime and a faint wordless choi
const v19 = stack(
  // skyline — immense portamento brass sinking into the night
  note("<[~@2 f#4@6] [e4@3 c#4@5] ~ [~@3 a3@5] [c#4@5 b3@3] [a3@6 ~@2] ~ [g#3@3 f#3@5]>").slow(2)
    .s("supersaw").unison(8).detune(0.48).spread(0.94)
    .penv("<-5 -2 2 -4 -3 2 1 3>").pdecay(1.95).vib(4.1).vibmod(0.16)
    .adsr("1.65:2.8:0.46:6.8")
    .hpf(125).lpf(cosine.range(320,920).slow(16)).lpq(2.5)
    .lpenv(2.8).lpattack(2.1).lpdecay(2.8).lpsustain(0.06)
    .pan(sine.range(0.39,0.61).slow(16))
    .room(0.94).roomsize(10).delay(0.35).delaysync(7/8).delayfeedback(0.52)
    .gain(sine.range(0.18,0.28).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // monolith — low minor ninths blooming in slow orchestral waves
  note("<[f#2,a2,c#3,g#3] [d2,a2,e3,f#3] [f#2,c#3,e3,a3] [c#2,g#2,b2,e3]>").slow(4)
    .s("supersaw").unison(7).detune(0.38).spread(0.98)
    .adsr("4.2:3.8:0.48:7.5")
    .hpf(102).lpf(cosine.range(230,720).slow(16)).lpq(1.7)
    .lpenv(1.45).lpattack(4.5).lpdecay(3.4).lpsustain(0.08)
    .phaser(0.035).phaserdepth(0.72)
    .room(0.92).roomsize(10).delay(0.19).delaysync(7/8).delayfeedback(0.36)
    .gain(sine.range(0.105,0.165).slow(16)).orbit(3),
  // rain — a fine metallic wash drifting between distant buildings
  s("<pink [pink@3 ~] pink [~ pink@3]>").slow(2)
    .adsr("1.35:1.8:0.42:3.2")
    .hpf(1700).bpf(sine.range(2200,4800).slow(16)).bpq(0.85)
    .pan(sine.range(0.24,0.76).slow(12))
    .phaser(0.12).phaserdepth(0.35)
    .room(0.78).roomsize(7).delay(0.18).delaysync(3/8).delayfeedback(0.36)
    .gain(sine.range(0.035,0.095).slow(8)).orbit(4),
  // neon — a single glass tone and its distant falling answer
  note("<~ ~ [~@3 g#5] ~ ~ [~@3 e5] ~ ~>").slow(2)
    .s("sine").fm(2.3).fmh(3.01).fmdecay(0.85).fmsustain(0.04)
    .adsr("0.12:2.8:0.025:6.5")
    .hpf(460).lpf(sine.range(1450,3100).slow(16))
    .pan(cosine.range(0.24,0.76).slow(12))
    .room(0.96).roomsize(10).delay(0.49).delaysync(5/8).delayfeedback(0.57)
    .gain(cosine.range(0.09,0.155).slow(16)).orbit(6),
  // ghosts — faraway human voices surfacing behind the brass
  note("<~ [a3,c#4] [g#3,b3] ~>").slow(4)
    .s("gm_choir_aahs").vib(3.1).vibmod(0.12)
    .adsr("3.9:3.2:0.38:7.2")
    .hpf(245).lpf(sine.range(520,1380).slow(16)).lpq(1.3)
    .pan(cosine.range(0.36,0.64).slow(16))
    .room(0.96).roomsize(10).delay(0.24).delaysync(3/4).delayfeedback(0.42)
    .gain(cosine.range(0.065,0.125).slow(12)).orbit(7)
)

// version 20, cycle 40 for 16: Let the choir vanish into the city haze. A low detuned horn bends up out of the F# drone, answered by a handful of lonely electric-piano notes over wi
const v20 = stack(
  // skyline — solitary analog horn bending up through the fog
  note("<[~@3 c#3@5] [f#3@7 ~] ~ [~@5 e3@3] [a3@5 g#3@3] [f#3@6 ~@2] ~ ~>").slow(2)
    .s("supersaw").unison(7).detune(0.32).spread(0.86)
    .penv("<-7 -4 -2 -5 -3 2 3 -2>").pdecay(1.35).vib(3.7).vibmod(0.19)
    .adsr("1.1:2.6:0.52:7.4")
    .hpf(92).lpf(sine.range(280,760).slow(16)).lpq(2.8)
    .lpenv(2.4).lpattack(1.65).lpdecay(2.5).lpsustain(0.12)
    .pan(cosine.range(0.4,0.6).slow(12))
    .room(0.95).roomsize(10).delay(0.32).delaysync(7/8).delayfeedback(0.48)
    .gain(cosine.range(0.17,0.265).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — suspended strings opening above the dark pedal
  note("<[f#2,c#3,g#3,a3] [d2,a2,c#3,e3] [f#2,b2,c#3,e3] [c#2,g#2,b2,f#3]>").slow(4)
    .s("supersaw").unison(8).detune(0.29).spread(0.98)
    .adsr("4.8:3.6:0.42:8.2")
    .hpf(115).lpf(sine.range(210,610).slow(16)).lpq(1.5)
    .lpenv(1.3).lpattack(4.8).lpdecay(3.6).lpsustain(0.1)
    .phaser(0.048).phaserdepth(0.58)
    .room(0.94).roomsize(10).delay(0.16).delaysync(7/8).delayfeedback(0.32)
    .gain(cosine.range(0.095,0.155).slow(16)).orbit(3),
  // rain — a fine metallic wash drifting between distant buildings
  s("<pink [pink@3 ~] pink [~ pink@3]>").slow(2)
    .adsr("1.35:1.8:0.42:3.2")
    .hpf(1700).bpf(sine.range(2200,4800).slow(16)).bpq(0.85)
    .pan(sine.range(0.24,0.76).slow(12))
    .phaser(0.12).phaserdepth(0.35)
    .room(0.78).roomsize(7).delay(0.18).delaysync(3/8).delayfeedback(0.36)
    .gain(sine.range(0.035,0.095).slow(8)).orbit(4),
  // memories — distant electric piano reflected in wet glass
  note("<~ [~@5 c#5@3] [~@2 a4@3 g#4@3] ~ ~ [~@3 e4@5] [~@5 f#4@3] ~>").slow(2)
    .s("gm_epiano1").speed(0.94)
    .adsr("0.18:2.9:0.08:6.8")
    .hpf(260).lpf(cosine.range(980,2250).slow(16)).lpq(1.2)
    .pan(sine.range(0.3,0.7).slow(12))
    .room(0.96).roomsize(10).delay(0.44).delaysync(5/8).delayfeedback(0.52)
    .gain(sine.range(0.14,0.22).slow(16)).orbit(6)
)

// version 21, cycle 56 for 8: Let a distant, aching synth-brass melody descend through the neon haze, with a single glassy chime echoing across the rain.
const v21 = stack(
  // skyline — wide analog brass falling slowly through the haze
  note("<[~@3 c#4@5] [b3@5 a3@3] [g#3@7 ~] ~ [~@2 e4@6] [c#4@5 b3@3] [f#3@7 ~] ~>").slow(2)
    .s("supersaw").unison(8).detune(0.38).spread(0.94)
    .penv("<-5 1 2 -2 -4 1 3 -2>").pdecay(1.65).vib(3.4).vibmod(0.23)
    .adsr("1.35:2.8:0.46:7.8")
    .hpf(145).lpf(cosine.range(320,850).slow(16)).lpq(2.2)
    .lpenv(2.1).lpattack(1.85).lpdecay(3.2).lpsustain(0.08)
    .pan(sine.range(0.36,0.64).slow(16))
    .room(0.96).roomsize(10).delay(0.36).delaysync(7/8).delayfeedback(0.46)
    .gain(sine.range(0.15,0.235).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — suspended strings opening above the dark pedal
  note("<[f#2,c#3,g#3,a3] [d2,a2,c#3,e3] [f#2,b2,c#3,e3] [c#2,g#2,b2,f#3]>").slow(4)
    .s("supersaw").unison(8).detune(0.29).spread(0.98)
    .adsr("4.8:3.6:0.42:8.2")
    .hpf(115).lpf(sine.range(210,610).slow(16)).lpq(1.5)
    .lpenv(1.3).lpattack(4.8).lpdecay(3.6).lpsustain(0.1)
    .phaser(0.048).phaserdepth(0.58)
    .room(0.94).roomsize(10).delay(0.16).delaysync(7/8).delayfeedback(0.32)
    .gain(cosine.range(0.095,0.155).slow(16)).orbit(3),
  // rain — a fine metallic wash drifting between distant buildings
  s("<pink [pink@3 ~] pink [~ pink@3]>").slow(2)
    .adsr("1.35:1.8:0.42:3.2")
    .hpf(1700).bpf(sine.range(2200,4800).slow(16)).bpq(0.85)
    .pan(sine.range(0.24,0.76).slow(12))
    .phaser(0.12).phaserdepth(0.35)
    .room(0.78).roomsize(7).delay(0.18).delaysync(3/8).delayfeedback(0.36)
    .gain(sine.range(0.035,0.095).slow(8)).orbit(4),
  // beacon — a solitary FM glass chime high above the rain
  note("<~ ~ ~ [~@3 c#5@5] ~ ~ ~ [~@5 g#4@3]>").slow(2)
    .s("sine").fm(2.8).fmh(3.01).fmdecay(1.25).fmsustain(0.06)
    .adsr("0.12:3.8:0.025:7.5")
    .hpf(350).lpf(sine.range(1250,3200).slow(16))
    .pan(cosine.range(0.25,0.75).slow(16))
    .room(0.98).roomsize(10).delay(0.48).delaysync(5/8).delayfeedback(0.56)
    .gain(cosine.range(0.105,0.165).slow(12)).orbit(6)
)

// version 22, cycle 64 for 8: Raise a vast, pitch-bending brass horn from the F# drone and let a distant wordless choir bloom behind its final notes.
const v22 = stack(
  // skyline — monumental analog horn bending up through the rain
  note("<[~@2 f#3@6] [c#4@7 b3] [a3@5 g#3@3] f#3 ~ [~@3 a3@5] [e4@5 c#4@3] [b3@3 g#3@5]>").slow(2)
    .s("supersaw").unison(8).detune(0.46).spread(0.96)
    .penv("<-7 -3 1 -2 -5 -4 -2 2>").pattack(0.04).pdecay(1.85)
    .vib(3.8).vibmod(0.28).noise(0.035)
    .adsr("1.1:3.2:0.52:7.6")
    .hpf(120).lpf(sine.range(380,1050).slow(16)).lpq(2.6)
    .lpenv(2.35).lpattack(1.65).lpdecay(2.8).lpsustain(0.12)
    .pan(cosine.range(0.39,0.61).slow(16))
    .room(0.94).roomsize(10).delay(0.32).delaysync(7/8).delayfeedback(0.48)
    .gain(sine.range(0.18,0.27).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — suspended strings opening above the dark pedal
  note("<[f#2,c#3,g#3,a3] [d2,a2,c#3,e3] [f#2,b2,c#3,e3] [c#2,g#2,b2,f#3]>").slow(4)
    .s("supersaw").unison(8).detune(0.29).spread(0.98)
    .adsr("4.8:3.6:0.42:8.2")
    .hpf(115).lpf(sine.range(210,610).slow(16)).lpq(1.5)
    .lpenv(1.3).lpattack(4.8).lpdecay(3.6).lpsustain(0.1)
    .phaser(0.048).phaserdepth(0.58)
    .room(0.94).roomsize(10).delay(0.16).delaysync(7/8).delayfeedback(0.32)
    .gain(cosine.range(0.095,0.155).slow(16)).orbit(3),
  // rain — a fine metallic wash drifting between distant buildings
  s("<pink [pink@3 ~] pink [~ pink@3]>").slow(2)
    .adsr("1.35:1.8:0.42:3.2")
    .hpf(1700).bpf(sine.range(2200,4800).slow(16)).bpq(0.85)
    .pan(sine.range(0.24,0.76).slow(12))
    .phaser(0.12).phaserdepth(0.35)
    .room(0.78).roomsize(7).delay(0.18).delaysync(3/8).delayfeedback(0.36)
    .gain(sine.range(0.035,0.095).slow(8)).orbit(4),
  // beacon — a solitary FM glass chime high above the rain
  note("<~ ~ ~ [~@3 c#5@5] ~ ~ ~ [~@5 g#4@3]>").slow(2)
    .s("sine").fm(2.8).fmh(3.01).fmdecay(1.25).fmsustain(0.06)
    .adsr("0.12:3.8:0.025:7.5")
    .hpf(350).lpf(sine.range(1250,3200).slow(16))
    .pan(cosine.range(0.25,0.75).slow(16))
    .room(0.98).roomsize(10).delay(0.48).delaysync(5/8).delayfeedback(0.56)
    .gain(cosine.range(0.105,0.165).slow(12)).orbit(6),
  // apparition — distant human voices swelling in the horn's wake
  note("<~ [a3,c#4,e4] [g#3,b3,c#4] [f#3,a3,c#4]>").slow(4)
    .s("gm_choir_aahs").vib(3.1).vibmod(0.13)
    .adsr("3.8:3.2:0.38:8.5")
    .hpf(260).lpf(cosine.range(650,1850).slow(16)).lpq(1.2)
    .lpenv(0.9).lpattack(3.6).lpdecay(3.2).lpsustain(0.12)
    .pan(sine.range(0.32,0.68).slow(16))
    .room(0.98).roomsize(10).delay(0.25).delaysync(3/4).delayfeedback(0.38)
    .gain(sine.range(0.075,0.145).slow(12)).orbit(7)
)

// version 23, cycle 72 for 8: Let the choir recede into a low, slowly sweeping analog haze while a lonely electric piano traces a descending minor-ninth melody through the rain.
const v23 = stack(
  // skyline — monumental analog horn bending up through the rain
  note("<[~@2 f#3@6] [c#4@7 b3] [a3@5 g#3@3] f#3 ~ [~@3 a3@5] [e4@5 c#4@3] [b3@3 g#3@5]>").slow(2)
    .s("supersaw").unison(8).detune(0.46).spread(0.96)
    .penv("<-7 -3 1 -2 -5 -4 -2 2>").pattack(0.04).pdecay(1.85)
    .vib(3.8).vibmod(0.28).noise(0.035)
    .adsr("1.1:3.2:0.52:7.6")
    .hpf(120).lpf(sine.range(380,1050).slow(16)).lpq(2.6)
    .lpenv(2.35).lpattack(1.65).lpdecay(2.8).lpsustain(0.12)
    .pan(cosine.range(0.39,0.61).slow(16))
    .room(0.94).roomsize(10).delay(0.32).delaysync(7/8).delayfeedback(0.48)
    .gain(sine.range(0.18,0.27).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — suspended strings opening above the dark pedal
  note("<[f#2,c#3,g#3,a3] [d2,a2,c#3,e3] [f#2,b2,c#3,e3] [c#2,g#2,b2,f#3]>").slow(4)
    .s("supersaw").unison(8).detune(0.29).spread(0.98)
    .adsr("4.8:3.6:0.42:8.2")
    .hpf(115).lpf(sine.range(210,610).slow(16)).lpq(1.5)
    .lpenv(1.3).lpattack(4.8).lpdecay(3.6).lpsustain(0.1)
    .phaser(0.048).phaserdepth(0.58)
    .room(0.94).roomsize(10).delay(0.16).delaysync(7/8).delayfeedback(0.32)
    .gain(cosine.range(0.095,0.155).slow(16)).orbit(3),
  // rain — a fine metallic wash drifting between distant buildings
  s("<pink [pink@3 ~] pink [~ pink@3]>").slow(2)
    .adsr("1.35:1.8:0.42:3.2")
    .hpf(1700).bpf(sine.range(2200,4800).slow(16)).bpq(0.85)
    .pan(sine.range(0.24,0.76).slow(12))
    .phaser(0.12).phaserdepth(0.35)
    .room(0.78).roomsize(7).delay(0.18).delaysync(3/8).delayfeedback(0.36)
    .gain(sine.range(0.035,0.095).slow(8)).orbit(4),
  // reflections — rain-streaked electric piano hanging in the gaps between horns
  note("<[~@5 c#5@3] [b4@3 ~@5] ~ [~@2 a4@3 g#4@3] [f#4@5 ~@3] ~ [~@5 e4@3] [g#4@3 f#4@5]>").slow(2)
    .s("gm_epiano1").vib(3.2).vibmod(0.09)
    .adsr("0.16:2.8:0.12:6.8")
    .hpf(220).lpf(sine.range(950,2600).slow(16)).lpq(1.3)
    .pan(cosine.range(0.3,0.7).slow(12))
    .room(0.94).roomsize(10).delay(0.42).delaysync(3/4).delayfeedback(0.51)
    .gain(cosine.range(0.19,0.29).slow(16)).orbit(6),
  // undercity — dark analog swells moving beneath the skyline
  note("<[f#2,a2,e3,g#3] [d2,a2,e3,f#3] [e2,b2,f#3,g#3] [c#2,g#2,b2,e3]>").slow(4)
    .s("pulse").pw(0.34).pwrate(0.09).pwsweep(0.22)
    .adsr("4.2:3.5:0.36:8.4")
    .hpf(105).lpf(cosine.range(180,520).slow(16)).lpq(2.2)
    .lpenv(1.65).lpattack(4.6).lpdecay(3.8).lpsustain(0.08)
    .phaser(0.065).phaserdepth(0.52)
    .pan(sine.range(0.38,0.62).slow(16))
    .room(0.92).roomsize(10).delay(0.18).delaysync(7/8).delayfeedback(0.34)
    .gain(sine.range(0.045,0.095).slow(16)).orbit(7)
)

// version 24, cycle 80 for 16: Let a vast, bending synth-brass cry fall across the skyline, answered by distant glass bells in the rain.
const v24 = stack(
  // skyline — soaring brass falling away into the neon fog
  note("<[~@3 c#4@5] [e4@3 c#4@5] [b3@6 a3@2] [g#3@3 f#3@5] ~ [~@4 a3@4] [c#4@5 b3@3] [g#3@2 f#3@6]>").slow(2)
    .s("supersaw").unison(8).detune(0.52).spread(0.98)
    .penv("<-5 2 -2 1 -4 -5 2 -2>").pattack(0.08).pdecay(1.45)
    .vib(4.1).vibmod(0.32).noise(0.025)
    .adsr("0.85:2.8:0.48:7.2")
    .hpf(145).lpf(sine.range(460,1450).slow(16)).lpq(2.2)
    .lpenv(2.1).lpattack(1.35).lpdecay(2.6).lpsustain(0.08)
    .pan(cosine.range(0.36,0.64).slow(16))
    .room(0.95).roomsize(10).delay(0.36).delaysync(7/8).delayfeedback(0.46)
    .gain(sine.range(0.17,0.265).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — suspended strings opening above the dark pedal
  note("<[f#2,c#3,g#3,a3] [d2,a2,c#3,e3] [f#2,b2,c#3,e3] [c#2,g#2,b2,f#3]>").slow(4)
    .s("supersaw").unison(8).detune(0.29).spread(0.98)
    .adsr("4.8:3.6:0.42:8.2")
    .hpf(115).lpf(sine.range(210,610).slow(16)).lpq(1.5)
    .lpenv(1.3).lpattack(4.8).lpdecay(3.6).lpsustain(0.1)
    .phaser(0.048).phaserdepth(0.58)
    .room(0.94).roomsize(10).delay(0.16).delaysync(7/8).delayfeedback(0.32)
    .gain(cosine.range(0.095,0.155).slow(16)).orbit(3),
  // rain — a fine metallic wash drifting between distant buildings
  s("<pink [pink@3 ~] pink [~ pink@3]>").slow(2)
    .adsr("1.35:1.8:0.42:3.2")
    .hpf(1700).bpf(sine.range(2200,4800).slow(16)).bpq(0.85)
    .pan(sine.range(0.24,0.76).slow(12))
    .phaser(0.12).phaserdepth(0.35)
    .room(0.78).roomsize(7).delay(0.18).delaysync(3/8).delayfeedback(0.36)
    .gain(sine.range(0.035,0.095).slow(8)).orbit(4),
  // glass — isolated FM chimes answering the brass across the city
  note("<~ [~@7 g#5] ~ [~@5 e5@3] [~@2 c#5@4 a4@2] ~ ~ [~@6 f#5@2]>").slow(2)
    .s("sine").fm(2.8).fmh(3.01).fmdecay(1.2).fmsustain(0.04)
    .adsr("0.065:2.5:0.025:6.4")
    .hpf(420).lpf(cosine.range(1800,4200).slow(16))
    .pan(sine.range(0.2,0.8).slow(12))
    .room(0.96).roomsize(10).delay(0.48).delaysync(5/8).delayfeedback(0.54)
    .gain(cosine.range(0.12,0.21).slow(16)).orbit(6),
  // undercity — dark analog swells moving beneath the skyline
  note("<[f#2,a2,e3,g#3] [d2,a2,e3,f#3] [e2,b2,f#3,g#3] [c#2,g#2,b2,e3]>").slow(4)
    .s("pulse").pw(0.34).pwrate(0.09).pwsweep(0.22)
    .adsr("4.2:3.5:0.36:8.4")
    .hpf(105).lpf(cosine.range(180,520).slow(16)).lpq(2.2)
    .lpenv(1.65).lpattack(4.6).lpdecay(3.8).lpsustain(0.08)
    .phaser(0.065).phaserdepth(0.52)
    .pan(sine.range(0.38,0.62).slow(16))
    .room(0.92).roomsize(10).delay(0.18).delaysync(7/8).delayfeedback(0.34)
    .gain(sine.range(0.045,0.095).slow(16)).orbit(7)
)

// version 25, cycle 96 for 8: Bring a low, pitch-bending hovercraft rumble through the rain and let a distant wordless choir rise in the wake of the brass.
const v25 = stack(
  // skyline — soaring brass falling away into the neon fog
  note("<[~@3 c#4@5] [e4@3 c#4@5] [b3@6 a3@2] [g#3@3 f#3@5] ~ [~@4 a3@4] [c#4@5 b3@3] [g#3@2 f#3@6]>").slow(2)
    .s("supersaw").unison(8).detune(0.52).spread(0.98)
    .penv("<-5 2 -2 1 -4 -5 2 -2>").pattack(0.08).pdecay(1.45)
    .vib(4.1).vibmod(0.32).noise(0.025)
    .adsr("0.85:2.8:0.48:7.2")
    .hpf(145).lpf(sine.range(460,1450).slow(16)).lpq(2.2)
    .lpenv(2.1).lpattack(1.35).lpdecay(2.6).lpsustain(0.08)
    .pan(cosine.range(0.36,0.64).slow(16))
    .room(0.95).roomsize(10).delay(0.36).delaysync(7/8).delayfeedback(0.46)
    .gain(sine.range(0.17,0.265).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — suspended strings opening above the dark pedal
  note("<[f#2,c#3,g#3,a3] [d2,a2,c#3,e3] [f#2,b2,c#3,e3] [c#2,g#2,b2,f#3]>").slow(4)
    .s("supersaw").unison(8).detune(0.29).spread(0.98)
    .adsr("4.8:3.6:0.42:8.2")
    .hpf(115).lpf(sine.range(210,610).slow(16)).lpq(1.5)
    .lpenv(1.3).lpattack(4.8).lpdecay(3.6).lpsustain(0.1)
    .phaser(0.048).phaserdepth(0.58)
    .room(0.94).roomsize(10).delay(0.16).delaysync(7/8).delayfeedback(0.32)
    .gain(cosine.range(0.095,0.155).slow(16)).orbit(3),
  // rain — a fine metallic wash drifting between distant buildings
  s("<pink [pink@3 ~] pink [~ pink@3]>").slow(2)
    .adsr("1.35:1.8:0.42:3.2")
    .hpf(1700).bpf(sine.range(2200,4800).slow(16)).bpq(0.85)
    .pan(sine.range(0.24,0.76).slow(12))
    .phaser(0.12).phaserdepth(0.35)
    .room(0.78).roomsize(7).delay(0.18).delaysync(3/8).delayfeedback(0.36)
    .gain(sine.range(0.035,0.095).slow(8)).orbit(4),
  // voices — distant human harmonies suspended after the brass call
  note("<~ [a3,c#4,e4] [g#3,b3,f#4] [~ [f#3,c#4,e4]@3]>").slow(4)
    .s("gm_choir_aahs").vib(3.6).vibmod(0.14)
    .adsr("3.2:2.8:0.46:7.8")
    .hpf(240).lpf(cosine.range(680,2100).slow(16)).lpq(1.4)
    .lpenv(0.85).lpattack(3.4).lpdecay(3.2).lpsustain(0.12)
    .pan(sine.range(0.35,0.65).slow(16))
    .room(0.97).roomsize(10).delay(0.29).delaysync(7/8).delayfeedback(0.44)
    .gain(sine.range(0.085,0.16).slow(12)).orbit(6),
  // flyover — a vast descending engine passing beneath the skyline
  note("<[~ f#2@3] c#2 ~ [~ e2@3]>").slow(4)
    .s("sawtooth").detune(0.42).noise(0.13)
    .penv(7).pattack(0.35).pdecay(5.6)
    .adsr("2.8:3.6:0.28:6.5")
    .hpf(72).lpf(sine.range(145,480).slow(16)).lpq(3.2)
    .lpenv(1.8).lpattack(2.8).lpdecay(3.5).lpsustain(0.06)
    .pan(cosine.range(0.12,0.88).slow(16))
    .room(0.86).roomsize(9).delay(0.19).delaysync(5/8).delayfeedback(0.32)
    .gain(sine.range(0.09,0.18).slow(16)).orbit(7)
)

// version 26, cycle 104 for 8: Let the hovercraft disappear into the rain. A lonely electric piano answers the brass in descending fragments, with a high glass tone lingering over t
const v26 = stack(
  // skyline — soaring brass falling away into the neon fog
  note("<[~@3 c#4@5] [e4@3 c#4@5] [b3@6 a3@2] [g#3@3 f#3@5] ~ [~@4 a3@4] [c#4@5 b3@3] [g#3@2 f#3@6]>").slow(2)
    .s("supersaw").unison(8).detune(0.52).spread(0.98)
    .penv("<-5 2 -2 1 -4 -5 2 -2>").pattack(0.08).pdecay(1.45)
    .vib(4.1).vibmod(0.32).noise(0.025)
    .adsr("0.85:2.8:0.48:7.2")
    .hpf(145).lpf(sine.range(460,1450).slow(16)).lpq(2.2)
    .lpenv(2.1).lpattack(1.35).lpdecay(2.6).lpsustain(0.08)
    .pan(cosine.range(0.36,0.64).slow(16))
    .room(0.95).roomsize(10).delay(0.36).delaysync(7/8).delayfeedback(0.46)
    .gain(sine.range(0.17,0.265).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — suspended strings opening above the dark pedal
  note("<[f#2,c#3,g#3,a3] [d2,a2,c#3,e3] [f#2,b2,c#3,e3] [c#2,g#2,b2,f#3]>").slow(4)
    .s("supersaw").unison(8).detune(0.29).spread(0.98)
    .adsr("4.8:3.6:0.42:8.2")
    .hpf(115).lpf(sine.range(210,610).slow(16)).lpq(1.5)
    .lpenv(1.3).lpattack(4.8).lpdecay(3.6).lpsustain(0.1)
    .phaser(0.048).phaserdepth(0.58)
    .room(0.94).roomsize(10).delay(0.16).delaysync(7/8).delayfeedback(0.32)
    .gain(cosine.range(0.095,0.155).slow(16)).orbit(3),
  // rain — a fine metallic wash drifting between distant buildings
  s("<pink [pink@3 ~] pink [~ pink@3]>").slow(2)
    .adsr("1.35:1.8:0.42:3.2")
    .hpf(1700).bpf(sine.range(2200,4800).slow(16)).bpq(0.85)
    .pan(sine.range(0.24,0.76).slow(12))
    .phaser(0.12).phaserdepth(0.35)
    .room(0.78).roomsize(7).delay(0.18).delaysync(3/8).delayfeedback(0.36)
    .gain(sine.range(0.035,0.095).slow(8)).orbit(4),
  // afterglow — solitary electric piano answering the distant horn
  note("<~ [~@3 c#5@3 b4@2] [a4@5 ~@3] [~@5 e4@3] [f#4@3 g#4@2 c#4@3] ~ [~@4 b3@2 e4@2] [c#4@5 ~@3]>").slow(2)
    .s("gm_epiano1").vib(3.4).vibmod(0.09)
    .adsr("0.12:2.6:0.16:5.8")
    .hpf(185).lpf(sine.range(1100,2900).slow(16)).lpq(1.3)
    .pan(cosine.range(0.32,0.68).slow(12))
    .room(0.92).roomsize(9).delay(0.38).delaysync(5/8).delayfeedback(0.48)
    .gain(sine.range(0.22,0.32).slow(16)).orbit(6),
  // beacon — a glass signal hanging far above the rain
  note("<~ ~ [~@3 g#5] ~ ~ [~ c#5] ~ [~@3 f#5]>").slow(2)
    .s("sine").fm(2.8).fmh(3.01).fmdecay(0.85).fmsustain(0.04)
    .adsr("0.16:2.4:0.045:6.8")
    .hpf(480).lpf(cosine.range(1500,3800).slow(16))
    .pan(sine.range(0.18,0.82).slow(16))
    .room(0.97).roomsize(10).delay(0.42).delaysync(7/8).delayfeedback(0.53)
    .gain(cosine.range(0.085,0.15).slow(16)).orbit(7)
)

// version 27, cycle 112 for 8: Bend a colossal low brass call up through the rain, then let a distant wordless choir swell into the silence behind it.
const v27 = stack(
  // skyline — immense analog brass rising from the city floor
  note("<[~@2 f#3@6] [c#4@6 b3@2] [a3@3 g#3@5] [f#3@6 ~@2] ~ [~@3 e3@5] [a3@4 c#4@4] [b3@2 f#3@6]>").slow(2)
    .s("supersaw").unison(8).detune(0.62).spread(0.96)
    .penv("<-12 -5 2 -3 -7 -9 -4 2>").pattack(0.04).pdecay(1.85)
    .vib(3.8).vibmod(0.38).noise(0.035)
    .adsr("1.05:3.2:0.58:7.8")
    .hpf(105).lpf(sine.range(380,1250).slow(16)).lpq(2.6)
    .lpenv(2.8).lpattack(1.65).lpdecay(3.1).lpsustain(0.12)
    .pan(cosine.range(0.39,0.61).slow(16))
    .room(0.96).roomsize(10).delay(0.34).delaysync(7/8).delayfeedback(0.48)
    .gain(sine.range(0.19,0.295).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — suspended strings opening above the dark pedal
  note("<[f#2,c#3,g#3,a3] [d2,a2,c#3,e3] [f#2,b2,c#3,e3] [c#2,g#2,b2,f#3]>").slow(4)
    .s("supersaw").unison(8).detune(0.29).spread(0.98)
    .adsr("4.8:3.6:0.42:8.2")
    .hpf(115).lpf(sine.range(210,610).slow(16)).lpq(1.5)
    .lpenv(1.3).lpattack(4.8).lpdecay(3.6).lpsustain(0.1)
    .phaser(0.048).phaserdepth(0.58)
    .room(0.94).roomsize(10).delay(0.16).delaysync(7/8).delayfeedback(0.32)
    .gain(cosine.range(0.095,0.155).slow(16)).orbit(3),
  // rain — a fine metallic wash drifting between distant buildings
  s("<pink [pink@3 ~] pink [~ pink@3]>").slow(2)
    .adsr("1.35:1.8:0.42:3.2")
    .hpf(1700).bpf(sine.range(2200,4800).slow(16)).bpq(0.85)
    .pan(sine.range(0.24,0.76).slow(12))
    .phaser(0.12).phaserdepth(0.35)
    .room(0.78).roomsize(7).delay(0.18).delaysync(3/8).delayfeedback(0.36)
    .gain(sine.range(0.035,0.095).slow(8)).orbit(4),
  // apparitions — wordless voices suspended behind the fading horn
  note("<~ [~@2 [a3,c#4,e4]@2] [[g#3,b3,c#4]@3 [f#3,a3,c#4]] [~@2 [e3,g#3,b3]@2]>").slow(4)
    .s("gm_choir_aahs").vib(3.2).vibmod(0.16)
    .adsr("2.9:3.8:0.46:8.4")
    .hpf(230).lpf(cosine.range(650,2300).slow(16)).lpq(1.4)
    .lpenv(1.2).lpattack(2.8).lpdecay(3.5).lpsustain(0.12)
    .pan(sine.range(0.33,0.67).slow(16))
    .room(0.97).roomsize(10).delay(0.27).delaysync(5/8).delayfeedback(0.42)
    .gain(cosine.range(0.105,0.18).slow(12)).orbit(6),
  // beacon — a glass signal hanging far above the rain
  note("<~ ~ [~@3 g#5] ~ ~ [~ c#5] ~ [~@3 f#5]>").slow(2)
    .s("sine").fm(2.8).fmh(3.01).fmdecay(0.85).fmsustain(0.04)
    .adsr("0.16:2.4:0.045:6.8")
    .hpf(480).lpf(cosine.range(1500,3800).slow(16))
    .pan(sine.range(0.18,0.82).slow(16))
    .room(0.97).roomsize(10).delay(0.42).delaysync(7/8).delayfeedback(0.53)
    .gain(cosine.range(0.085,0.15).slow(16)).orbit(7)
)

// version 28, cycle 120 for 16: Let the choir dissolve into a slow, detuned neon shimmer; replace the glass beacon with a lonely electric-piano melody drifting across the rain.
const v28 = stack(
  // skyline — immense analog brass rising from the city floor
  note("<[~@2 f#3@6] [c#4@6 b3@2] [a3@3 g#3@5] [f#3@6 ~@2] ~ [~@3 e3@5] [a3@4 c#4@4] [b3@2 f#3@6]>").slow(2)
    .s("supersaw").unison(8).detune(0.62).spread(0.96)
    .penv("<-12 -5 2 -3 -7 -9 -4 2>").pattack(0.04).pdecay(1.85)
    .vib(3.8).vibmod(0.38).noise(0.035)
    .adsr("1.05:3.2:0.58:7.8")
    .hpf(105).lpf(sine.range(380,1250).slow(16)).lpq(2.6)
    .lpenv(2.8).lpattack(1.65).lpdecay(3.1).lpsustain(0.12)
    .pan(cosine.range(0.39,0.61).slow(16))
    .room(0.96).roomsize(10).delay(0.34).delaysync(7/8).delayfeedback(0.48)
    .gain(sine.range(0.19,0.295).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — suspended strings opening above the dark pedal
  note("<[f#2,c#3,g#3,a3] [d2,a2,c#3,e3] [f#2,b2,c#3,e3] [c#2,g#2,b2,f#3]>").slow(4)
    .s("supersaw").unison(8).detune(0.29).spread(0.98)
    .adsr("4.8:3.6:0.42:8.2")
    .hpf(115).lpf(sine.range(210,610).slow(16)).lpq(1.5)
    .lpenv(1.3).lpattack(4.8).lpdecay(3.6).lpsustain(0.1)
    .phaser(0.048).phaserdepth(0.58)
    .room(0.94).roomsize(10).delay(0.16).delaysync(7/8).delayfeedback(0.32)
    .gain(cosine.range(0.095,0.155).slow(16)).orbit(3),
  // rain — a fine metallic wash drifting between distant buildings
  s("<pink [pink@3 ~] pink [~ pink@3]>").slow(2)
    .adsr("1.35:1.8:0.42:3.2")
    .hpf(1700).bpf(sine.range(2200,4800).slow(16)).bpq(0.85)
    .pan(sine.range(0.24,0.76).slow(12))
    .phaser(0.12).phaserdepth(0.35)
    .room(0.78).roomsize(7).delay(0.18).delaysync(3/8).delayfeedback(0.36)
    .gain(sine.range(0.035,0.095).slow(8)).orbit(4),
  // neon — luminous suspended harmonics slowly crossing the skyline
  note("<[c#4,e4,g#4] [a3,c#4,e4] [b3,e4,f#4] [g#3,b3,c#4]>").slow(4)
    .s("supersaw").unison(6).detune(0.38).spread(0.98)
    .adsr("3.8:3.2:0.36:7.6")
    .hpf(290).lpf(cosine.range(580,1850).slow(16)).lpq(1.7)
    .lpenv(1.4).lpattack(3.6).lpdecay(4.2).lpsustain(0.08)
    .phaser(0.075).phaserdepth(0.64)
    .pan(sine.range(0.31,0.69).slow(16))
    .room(0.96).roomsize(10).delay(0.24).delaysync(5/8).delayfeedback(0.38)
    .gain(sine.range(0.075,0.135).slow(12)).orbit(6),
  // memories — solitary electric piano answering the brass through the rain
  note("<[~@3 c#5] [b4@2 a4@2] [~@3 g#4] [f#4@3 ~] ~ [~@2 e5@2] [c#5@3 b4] [g#4@2 f#4@2]>").slow(2)
    .s("gm_epiano1").vib(3.1).vibmod(0.12)
    .adsr("0.095:2.8:0.12:5.6")
    .hpf(240).lpf(sine.range(1300,3400).slow(16)).lpq(1.25)
    .pan(cosine.range(0.32,0.68).slow(12))
    .room(0.92).roomsize(9).delay(0.38).delaysync(3/4).delayfeedback(0.46)
    .gain(cosine.range(0.22,0.34).slow(16)).orbit(7)
)

// version 29, cycle 136 for 8: Send a slow, Doppler-bending engine across the city beneath a high, aching analog horn that hangs in the rain.
const v29 = stack(
  // skyline — a solitary analog horn climbing into the clouds
  note("<[~@3 c#4@5] [e4@5 f#4@3] [g#4@6 e4@2] [c#4@6 ~@2] ~ [~@2 b3@6] [c#4@3 a3@5] [f#3@7 ~]>").slow(2)
    .s("supersaw").unison(8).detune(0.48).spread(0.94)
    .penv("<-7 -2 -4 2 -5 -9 -3 2>").pattack(0.08).pdecay(1.38)
    .vib(4.2).vibmod(0.29).noise(0.025)
    .adsr("0.86:2.9:0.54:7.2")
    .hpf(150).lpf(sine.range(520,1750).slow(16)).lpq(2.4)
    .lpenv(2.3).lpattack(1.35).lpdecay(3.4).lpsustain(0.16)
    .pan(cosine.range(0.35,0.65).slow(16))
    .room(0.96).roomsize(10).delay(0.32).delaysync(7/8).delayfeedback(0.46)
    .gain(sine.range(0.17,0.265).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — suspended strings opening above the dark pedal
  note("<[f#2,c#3,g#3,a3] [d2,a2,c#3,e3] [f#2,b2,c#3,e3] [c#2,g#2,b2,f#3]>").slow(4)
    .s("supersaw").unison(8).detune(0.29).spread(0.98)
    .adsr("4.8:3.6:0.42:8.2")
    .hpf(115).lpf(sine.range(210,610).slow(16)).lpq(1.5)
    .lpenv(1.3).lpattack(4.8).lpdecay(3.6).lpsustain(0.1)
    .phaser(0.048).phaserdepth(0.58)
    .room(0.94).roomsize(10).delay(0.16).delaysync(7/8).delayfeedback(0.32)
    .gain(cosine.range(0.095,0.155).slow(16)).orbit(3),
  // rain — a fine metallic wash drifting between distant buildings
  s("<pink [pink@3 ~] pink [~ pink@3]>").slow(2)
    .adsr("1.35:1.8:0.42:3.2")
    .hpf(1700).bpf(sine.range(2200,4800).slow(16)).bpq(0.85)
    .pan(sine.range(0.24,0.76).slow(12))
    .phaser(0.12).phaserdepth(0.35)
    .room(0.78).roomsize(7).delay(0.18).delaysync(3/8).delayfeedback(0.36)
    .gain(sine.range(0.035,0.095).slow(8)).orbit(4),
  // transit — a distant turbine banking slowly through the rain
  note("<[~ f#2@3] [c#3@3 ~] ~ [e2@3 f#2]>").slow(4)
    .s("sawtooth").noise(0.18).fm(0.65).fmh(2)
    .penv("<7 -5 3 -7>").pattack(0.12).pdecay(4.6)
    .adsr("2.8:3.6:0.32:5.8")
    .hpf(78).lpf(cosine.range(145,680).slow(12)).lpq(3.2)
    .lpenv(1.6).lpattack(2.9).lpdecay(3.2).lpsustain(0.08)
    .phaser(0.16).phaserdepth(0.72)
    .pan(sine.range(0.08,0.92).slow(8))
    .room(0.88).roomsize(9).delay(0.21).delaysync(5/8).delayfeedback(0.35)
    .gain(cosine.range(0.09,0.18).slow(16)).orbit(6),
  // memories — solitary electric piano answering the brass through the rain
  note("<[~@3 c#5] [b4@2 a4@2] [~@3 g#4] [f#4@3 ~] ~ [~@2 e5@2] [c#5@3 b4] [g#4@2 f#4@2]>").slow(2)
    .s("gm_epiano1").vib(3.1).vibmod(0.12)
    .adsr("0.095:2.8:0.12:5.6")
    .hpf(240).lpf(sine.range(1300,3400).slow(16)).lpq(1.25)
    .pan(cosine.range(0.32,0.68).slow(12))
    .room(0.92).roomsize(9).delay(0.38).delaysync(3/4).delayfeedback(0.46)
    .gain(cosine.range(0.22,0.34).slow(16)).orbit(7)
)

// version 30, cycle 144 for 8: Let the turbine fade into a vast, slowly breathing wordless choir; scatter soft, crystalline FM notes above the brass like lights emerging through the
const v30 = stack(
  // skyline — a solitary analog horn climbing into the clouds
  note("<[~@3 c#4@5] [e4@5 f#4@3] [g#4@6 e4@2] [c#4@6 ~@2] ~ [~@2 b3@6] [c#4@3 a3@5] [f#3@7 ~]>").slow(2)
    .s("supersaw").unison(8).detune(0.48).spread(0.94)
    .penv("<-7 -2 -4 2 -5 -9 -3 2>").pattack(0.08).pdecay(1.38)
    .vib(4.2).vibmod(0.29).noise(0.025)
    .adsr("0.86:2.9:0.54:7.2")
    .hpf(150).lpf(sine.range(520,1750).slow(16)).lpq(2.4)
    .lpenv(2.3).lpattack(1.35).lpdecay(3.4).lpsustain(0.16)
    .pan(cosine.range(0.35,0.65).slow(16))
    .room(0.96).roomsize(10).delay(0.32).delaysync(7/8).delayfeedback(0.46)
    .gain(sine.range(0.17,0.265).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — suspended strings opening above the dark pedal
  note("<[f#2,c#3,g#3,a3] [d2,a2,c#3,e3] [f#2,b2,c#3,e3] [c#2,g#2,b2,f#3]>").slow(4)
    .s("supersaw").unison(8).detune(0.29).spread(0.98)
    .adsr("4.8:3.6:0.42:8.2")
    .hpf(115).lpf(sine.range(210,610).slow(16)).lpq(1.5)
    .lpenv(1.3).lpattack(4.8).lpdecay(3.6).lpsustain(0.1)
    .phaser(0.048).phaserdepth(0.58)
    .room(0.94).roomsize(10).delay(0.16).delaysync(7/8).delayfeedback(0.32)
    .gain(cosine.range(0.095,0.155).slow(16)).orbit(3),
  // rain — a fine metallic wash drifting between distant buildings
  s("<pink [pink@3 ~] pink [~ pink@3]>").slow(2)
    .adsr("1.35:1.8:0.42:3.2")
    .hpf(1700).bpf(sine.range(2200,4800).slow(16)).bpq(0.85)
    .pan(sine.range(0.24,0.76).slow(12))
    .phaser(0.12).phaserdepth(0.35)
    .room(0.78).roomsize(7).delay(0.18).delaysync(3/8).delayfeedback(0.36)
    .gain(sine.range(0.035,0.095).slow(8)).orbit(4),
  // apparition — distant voices swelling out of the engine haze
  note("<~ [a3,c#4,e4] [g#3,b3,e4] [f#3,a3,c#4]>").slow(4)
    .s("gm_choir_aahs").vib(3.6).vibmod(0.16)
    .adsr("3.6:3.2:0.48:7.4")
    .hpf(220).lpf(sine.range(680,1950).slow(16)).lpq(1.4)
    .lpenv(0.9).lpattack(3.4).lpdecay(3.8).lpsustain(0.12)
    .pan(cosine.range(0.38,0.62).slow(16))
    .room(0.97).roomsize(10).delay(0.22).delaysync(7/8).delayfeedback(0.38)
    .gain(sine.range(0.105,0.185).slow(12)).orbit(6),
  // reflections — glass droplets tracing the ninth above the city
  note("<[~@3 g#5] [e5@2 c#5@2] ~ [~@3 a4] [c#5@3 e5] [~@2 b4@2] [g#4@3 ~] [~@3 f#5]>").slow(2)
    .s("sine").fm(sine.range(1.4,3.6).slow(12)).fmh(3.01)
    .fmdecay(0.48).fmsustain(0.045)
    .adsr("0.065:1.9:0.055:4.8")
    .hpf(350).lpf(cosine.range(2100,4900).slow(16)).lpq(1.2)
    .pan(sine.range(0.19,0.81).slow(8))
    .room(0.94).roomsize(9).delay(0.42).delaysync(5/8).delayfeedback(0.48)
    .gain(cosine.range(0.17,0.26).slow(16)).orbit(7)
)

// version 31, cycle 152 for 16: Drop the skyline horn an octave into a slow, bending foghorn call; let a lonely electric piano answer across the rain.
const v31 = stack(
  // skyline — immense low brass bending out of the rain
  note("<[f#3@7 ~] [~@2 c#4@6] [b3@5 a3@3] [g#3@6 ~@2] ~ [~@3 e3@5] [f#3@7 ~] ~>").slow(2)
    .s("supersaw").unison(8).detune(0.42).spread(0.93)
    .penv("<-9 -5 2 -3 -7 -8 -5 2>").pattack(0.12).pdecay(1.65)
    .vib(3.8).vibmod(0.23).noise(0.035)
    .adsr("0.72:3.2:0.62:6.8")
    .hpf(92).lpf(sine.range(380,1250).slow(16)).lpq(2.1)
    .lpenv(2.8).lpattack(1.55).lpdecay(3.1).lpsustain(0.12)
    .pan(cosine.range(0.39,0.61).slow(16))
    .room(0.96).roomsize(10).delay(0.28).delaysync(7/8).delayfeedback(0.42)
    .gain(sine.range(0.22,0.32).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — suspended strings opening above the dark pedal
  note("<[f#2,c#3,g#3,a3] [d2,a2,c#3,e3] [f#2,b2,c#3,e3] [c#2,g#2,b2,f#3]>").slow(4)
    .s("supersaw").unison(8).detune(0.29).spread(0.98)
    .adsr("4.8:3.6:0.42:8.2")
    .hpf(115).lpf(sine.range(210,610).slow(16)).lpq(1.5)
    .lpenv(1.3).lpattack(4.8).lpdecay(3.6).lpsustain(0.1)
    .phaser(0.048).phaserdepth(0.58)
    .room(0.94).roomsize(10).delay(0.16).delaysync(7/8).delayfeedback(0.32)
    .gain(cosine.range(0.095,0.155).slow(16)).orbit(3),
  // rain — a fine metallic wash drifting between distant buildings
  s("<pink [pink@3 ~] pink [~ pink@3]>").slow(2)
    .adsr("1.35:1.8:0.42:3.2")
    .hpf(1700).bpf(sine.range(2200,4800).slow(16)).bpq(0.85)
    .pan(sine.range(0.24,0.76).slow(12))
    .phaser(0.12).phaserdepth(0.35)
    .room(0.78).roomsize(7).delay(0.18).delaysync(3/8).delayfeedback(0.36)
    .gain(sine.range(0.035,0.095).slow(8)).orbit(4),
  // apparition — distant voices swelling out of the engine haze
  note("<~ [a3,c#4,e4] [g#3,b3,e4] [f#3,a3,c#4]>").slow(4)
    .s("gm_choir_aahs").vib(3.6).vibmod(0.16)
    .adsr("3.6:3.2:0.48:7.4")
    .hpf(220).lpf(sine.range(680,1950).slow(16)).lpq(1.4)
    .lpenv(0.9).lpattack(3.4).lpdecay(3.8).lpsustain(0.12)
    .pan(cosine.range(0.38,0.62).slow(16))
    .room(0.97).roomsize(10).delay(0.22).delaysync(7/8).delayfeedback(0.38)
    .gain(sine.range(0.105,0.185).slow(12)).orbit(6),
  // windows — solitary electric piano answering the low brass
  note("<[~@3 c#5] ~ [~@2 e5 c#5] [b4@3 ~] [a4@2 g#4 f#4] [~@3 c#5] ~ [e5@2 c#5 g#4]>").slow(2)
    .s("gm_epiano1").vib(4.1).vibmod(0.09)
    .adsr("0.045:2.6:0.12:5.4")
    .hpf(240).lpf(cosine.range(1250,3400).slow(16)).lpq(1.35)
    .tremolosync(3).tremolodepth(0.18)
    .pan(sine.range(0.28,0.72).slow(12))
    .room(0.92).roomsize(9).delay(0.38).delaysync(5/8).delayfeedback(0.46)
    .gain(cosine.range(0.24,0.35).slow(16)).orbit(7)
)

// version 32, cycle 168 for 8: Bring the rain close in sweeping sheets, with scattered glassy droplets ringing above the distant foghorn.
const v32 = stack(
  // skyline — immense low brass bending out of the rain
  note("<[f#3@7 ~] [~@2 c#4@6] [b3@5 a3@3] [g#3@6 ~@2] ~ [~@3 e3@5] [f#3@7 ~] ~>").slow(2)
    .s("supersaw").unison(8).detune(0.42).spread(0.93)
    .penv("<-9 -5 2 -3 -7 -8 -5 2>").pattack(0.12).pdecay(1.65)
    .vib(3.8).vibmod(0.23).noise(0.035)
    .adsr("0.72:3.2:0.62:6.8")
    .hpf(92).lpf(sine.range(380,1250).slow(16)).lpq(2.1)
    .lpenv(2.8).lpattack(1.55).lpdecay(3.1).lpsustain(0.12)
    .pan(cosine.range(0.39,0.61).slow(16))
    .room(0.96).roomsize(10).delay(0.28).delaysync(7/8).delayfeedback(0.42)
    .gain(sine.range(0.22,0.32).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — suspended strings opening above the dark pedal
  note("<[f#2,c#3,g#3,a3] [d2,a2,c#3,e3] [f#2,b2,c#3,e3] [c#2,g#2,b2,f#3]>").slow(4)
    .s("supersaw").unison(8).detune(0.29).spread(0.98)
    .adsr("4.8:3.6:0.42:8.2")
    .hpf(115).lpf(sine.range(210,610).slow(16)).lpq(1.5)
    .lpenv(1.3).lpattack(4.8).lpdecay(3.6).lpsustain(0.1)
    .phaser(0.048).phaserdepth(0.58)
    .room(0.94).roomsize(10).delay(0.16).delaysync(7/8).delayfeedback(0.32)
    .gain(cosine.range(0.095,0.155).slow(16)).orbit(3),
  // downpour — wind-blown sheets of rain sweeping across the street
  s("[pink@3 pink] [pink pink@3]")
    .adsr("0.38:1.4:0.58:2.8")
    .hpf(1250).bpf(perlin.range(2100,5600).slow(8)).bpq(0.72)
    .pan(sine.range(0.18,0.82).slow(8))
    .phaser(0.17).phaserdepth(0.42)
    .room(0.82).roomsize(8).delay(0.14).delaysync(3/8).delayfeedback(0.28)
    .gain(sine.range(0.075,0.15).slow(12)).orbit(4),
  // apparition — distant voices swelling out of the engine haze
  note("<~ [a3,c#4,e4] [g#3,b3,e4] [f#3,a3,c#4]>").slow(4)
    .s("gm_choir_aahs").vib(3.6).vibmod(0.16)
    .adsr("3.6:3.2:0.48:7.4")
    .hpf(220).lpf(sine.range(680,1950).slow(16)).lpq(1.4)
    .lpenv(0.9).lpattack(3.4).lpdecay(3.8).lpsustain(0.12)
    .pan(cosine.range(0.38,0.62).slow(16))
    .room(0.97).roomsize(10).delay(0.22).delaysync(7/8).delayfeedback(0.38)
    .gain(sine.range(0.105,0.185).slow(12)).orbit(6),
  // droplets — tiny resonant impacts on glass above the city
  note("<[~ c#6 ~ ~ e6 ~ g#5 ~] [~ ~ b5 ~ ~ f#5 ~ ~] [a5 ~ ~ c#6 ~ ~ ~ e5] [~ g#5 ~ ~ ~ ~ c#6 ~]>")
    .degradeBy(0.24).s("sine")
    .fm(perlin.range(1.2,3.8).slow(8)).fmh(3.01).fmdecay(0.085).fmsustain(0)
    .adsr("0.012:0.42:0:1.9")
    .hpf(650).lpf(sine.range(2100,5200).slow(12)).lpq(1.6)
    .pan(rand.range(0.12,0.88))
    .room(0.94).roomsize(9).delay(0.34).delaysync(5/16).delayfeedback(0.43)
    .gain(perlin.range(0.12,0.26).slow(4)).orbit(7)
)

// version 33, cycle 176 for 16: Let the choir fade into a passing turbine drone, with a lonely electric piano answering the foghorn through the rain.
const v33 = stack(
  // skyline — immense low brass bending out of the rain
  note("<[f#3@7 ~] [~@2 c#4@6] [b3@5 a3@3] [g#3@6 ~@2] ~ [~@3 e3@5] [f#3@7 ~] ~>").slow(2)
    .s("supersaw").unison(8).detune(0.42).spread(0.93)
    .penv("<-9 -5 2 -3 -7 -8 -5 2>").pattack(0.12).pdecay(1.65)
    .vib(3.8).vibmod(0.23).noise(0.035)
    .adsr("0.72:3.2:0.62:6.8")
    .hpf(92).lpf(sine.range(380,1250).slow(16)).lpq(2.1)
    .lpenv(2.8).lpattack(1.55).lpdecay(3.1).lpsustain(0.12)
    .pan(cosine.range(0.39,0.61).slow(16))
    .room(0.96).roomsize(10).delay(0.28).delaysync(7/8).delayfeedback(0.42)
    .gain(sine.range(0.22,0.32).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — suspended strings opening above the dark pedal
  note("<[f#2,c#3,g#3,a3] [d2,a2,c#3,e3] [f#2,b2,c#3,e3] [c#2,g#2,b2,f#3]>").slow(4)
    .s("supersaw").unison(8).detune(0.29).spread(0.98)
    .adsr("4.8:3.6:0.42:8.2")
    .hpf(115).lpf(sine.range(210,610).slow(16)).lpq(1.5)
    .lpenv(1.3).lpattack(4.8).lpdecay(3.6).lpsustain(0.1)
    .phaser(0.048).phaserdepth(0.58)
    .room(0.94).roomsize(10).delay(0.16).delaysync(7/8).delayfeedback(0.32)
    .gain(cosine.range(0.095,0.155).slow(16)).orbit(3),
  // downpour — wind-blown sheets of rain sweeping across the street
  s("[pink@3 pink] [pink pink@3]")
    .adsr("0.38:1.4:0.58:2.8")
    .hpf(1250).bpf(perlin.range(2100,5600).slow(8)).bpq(0.72)
    .pan(sine.range(0.18,0.82).slow(8))
    .phaser(0.17).phaserdepth(0.42)
    .room(0.82).roomsize(8).delay(0.14).delaysync(3/8).delayfeedback(0.28)
    .gain(sine.range(0.075,0.15).slow(12)).orbit(4),
  // transit — a distant turbine gliding between the towers
  note("<~ [c#3@7 ~] [b2@5 f#2@3] ~>").slow(4)
    .s("supersaw").unison(6).detune(0.38).spread(0.78)
    .penv(5).pattack(0.8).pdecay(4.6).noise(0.16)
    .adsr("2.8:3.2:0.42:5.8")
    .hpf(105).lpf(sine.range(220,920).slow(16)).lpq(2.4)
    .lpenv(1.6).lpattack(2.7).lpdecay(3.6).lpsustain(0.08)
    .pan(cosine.range(0.1,0.9).slow(16))
    .phaser(0.12).phaserdepth(0.58)
    .room(0.88).roomsize(9).delay(0.18).delaysync(5/8).delayfeedback(0.32)
    .gain(sine.range(0.13,0.22).slow(12)).orbit(6),
  // window — solitary electric piano falling through the rain
  note("<[~@5 c#5@2 b4] [a4@3 ~@3 e4@2] [~@4 g#4@3 f#4] [~@8] [~@2 e5@3 c#5@2 b4] [a4@4 ~@2 f#4@2] [~@3 g#4@2 e4@3] [f#4@5 ~@3]>").slow(2)
    .s("gm_epiano1").velocity("<0.78 0.64 0.87 0.68>")
    .adsr("0.055:1.8:0.12:4.2")
    .hpf(190).lpf(sine.range(1250,3400).slow(16)).lpq(1.3)
    .vib(3.2).vibmod(0.09)
    .pan(perlin.range(0.32,0.68).slow(6))
    .room(0.91).roomsize(10).delay(0.38).delaysync(3/8).delayfeedback(0.46)
    .gain(sine.range(0.29,0.39).slow(12)).orbit(7)
)

// version 34, cycle 192 for 16: Bring the rain right up to the glass, with a high, wavering neon synth singing long notes above the electric piano.
const v34 = stack(
  // skyline — immense low brass bending out of the rain
  note("<[f#3@7 ~] [~@2 c#4@6] [b3@5 a3@3] [g#3@6 ~@2] ~ [~@3 e3@5] [f#3@7 ~] ~>").slow(2)
    .s("supersaw").unison(8).detune(0.42).spread(0.93)
    .penv("<-9 -5 2 -3 -7 -8 -5 2>").pattack(0.12).pdecay(1.65)
    .vib(3.8).vibmod(0.23).noise(0.035)
    .adsr("0.72:3.2:0.62:6.8")
    .hpf(92).lpf(sine.range(380,1250).slow(16)).lpq(2.1)
    .lpenv(2.8).lpattack(1.55).lpdecay(3.1).lpsustain(0.12)
    .pan(cosine.range(0.39,0.61).slow(16))
    .room(0.96).roomsize(10).delay(0.28).delaysync(7/8).delayfeedback(0.42)
    .gain(sine.range(0.22,0.32).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — suspended strings opening above the dark pedal
  note("<[f#2,c#3,g#3,a3] [d2,a2,c#3,e3] [f#2,b2,c#3,e3] [c#2,g#2,b2,f#3]>").slow(4)
    .s("supersaw").unison(8).detune(0.29).spread(0.98)
    .adsr("4.8:3.6:0.42:8.2")
    .hpf(115).lpf(sine.range(210,610).slow(16)).lpq(1.5)
    .lpenv(1.3).lpattack(4.8).lpdecay(3.6).lpsustain(0.1)
    .phaser(0.048).phaserdepth(0.58)
    .room(0.94).roomsize(10).delay(0.16).delaysync(7/8).delayfeedback(0.32)
    .gain(cosine.range(0.095,0.155).slow(16)).orbit(3),
  // rainfall — close silver spray over rolling sheets of rain
  stack(s("pink*2").adsr("0.48:1.2:0.72:2.4").hpf(980)
      .bpf(perlin.range(1800,4200).slow(8)).bpq(0.65)
      .pan(sine.range(0.24,0.76).slow(8)).gain(0.14),
    s("white*16").degradeBy(0.32).adsr("0.012:0.065:0:0.14")
      .bpf(rand.range(3600,9200)).bpq(2.8)
      .pan(rand.range(0.04,0.96)).gain(rand.range(0.018,0.072)))
    .room(0.68).roomsize(7).delay(0.09).delaysync(3/16).delayfeedback(0.22)
    .orbit(4),
  // neon — a high analog lament hanging over the wet rooftops
  note("<[~@3 c#5@5] [b4@3 a4@5] [~@4 e5@4] [c#5@6 ~@2] ~ [~@2 a4@6] [g#4@5 f#4@3] [f#4@4 ~@4]>").slow(2)
    .s("pulse").pw(0.36).pwrate(0.19).pwsweep(0.15)
    .penv("<-2 -1 1 -2>").pattack(0.06).pdecay(0.72)
    .vib(4.1).vibmod(0.19)
    .adsr("0.82:2.1:0.48:5.4")
    .hpf(280).lpf(sine.range(820,2350).slow(16)).lpq(1.8)
    .lpenv(1.2).lpattack(1.1).lpdecay(2.4).lpsustain(0.12)
    .pan(cosine.range(0.29,0.71).slow(12))
    .room(0.95).roomsize(10).delay(0.32).delaysync(5/8).delayfeedback(0.44)
    .gain(sine.range(0.115,0.19).slow(16)).orbit(6),
  // window — solitary electric piano falling through the rain
  note("<[~@5 c#5@2 b4] [a4@3 ~@3 e4@2] [~@4 g#4@3 f#4] [~@8] [~@2 e5@3 c#5@2 b4] [a4@4 ~@2 f#4@2] [~@3 g#4@2 e4@3] [f#4@5 ~@3]>").slow(2)
    .s("gm_epiano1").velocity("<0.78 0.64 0.87 0.68>")
    .adsr("0.055:1.8:0.12:4.2")
    .hpf(190).lpf(sine.range(1250,3400).slow(16)).lpq(1.3)
    .vib(3.2).vibmod(0.09)
    .pan(perlin.range(0.32,0.68).slow(6))
    .room(0.91).roomsize(10).delay(0.38).delaysync(3/8).delayfeedback(0.46)
    .gain(sine.range(0.29,0.39).slow(12)).orbit(7)
)

// version 35, cycle 208 for 16: Sink the neon lead into a distant, swelling choir; let sparse glass chimes answer the brass through the close rain.
const v35 = stack(
  // skyline — immense low brass bending out of the rain
  note("<[f#3@7 ~] [~@2 c#4@6] [b3@5 a3@3] [g#3@6 ~@2] ~ [~@3 e3@5] [f#3@7 ~] ~>").slow(2)
    .s("supersaw").unison(8).detune(0.42).spread(0.93)
    .penv("<-9 -5 2 -3 -7 -8 -5 2>").pattack(0.12).pdecay(1.65)
    .vib(3.8).vibmod(0.23).noise(0.035)
    .adsr("0.72:3.2:0.62:6.8")
    .hpf(92).lpf(sine.range(380,1250).slow(16)).lpq(2.1)
    .lpenv(2.8).lpattack(1.55).lpdecay(3.1).lpsustain(0.12)
    .pan(cosine.range(0.39,0.61).slow(16))
    .room(0.96).roomsize(10).delay(0.28).delaysync(7/8).delayfeedback(0.42)
    .gain(sine.range(0.22,0.32).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — suspended strings opening above the dark pedal
  note("<[f#2,c#3,g#3,a3] [d2,a2,c#3,e3] [f#2,b2,c#3,e3] [c#2,g#2,b2,f#3]>").slow(4)
    .s("supersaw").unison(8).detune(0.29).spread(0.98)
    .adsr("4.8:3.6:0.42:8.2")
    .hpf(115).lpf(sine.range(210,610).slow(16)).lpq(1.5)
    .lpenv(1.3).lpattack(4.8).lpdecay(3.6).lpsustain(0.1)
    .phaser(0.048).phaserdepth(0.58)
    .room(0.94).roomsize(10).delay(0.16).delaysync(7/8).delayfeedback(0.32)
    .gain(cosine.range(0.095,0.155).slow(16)).orbit(3),
  // rainfall — close silver spray over rolling sheets of rain
  stack(s("pink*2").adsr("0.48:1.2:0.72:2.4").hpf(980)
      .bpf(perlin.range(1800,4200).slow(8)).bpq(0.65)
      .pan(sine.range(0.24,0.76).slow(8)).gain(0.14),
    s("white*16").degradeBy(0.32).adsr("0.012:0.065:0:0.14")
      .bpf(rand.range(3600,9200)).bpq(2.8)
      .pan(rand.range(0.04,0.96)).gain(rand.range(0.018,0.072)))
    .room(0.68).roomsize(7).delay(0.09).delaysync(3/16).delayfeedback(0.22)
    .orbit(4),
  // afterglow — distant voices swelling between the brass calls
  note("<~ [a3,c#4,e4] [g#3,b3,f#4] ~ [a3,c#4,g#4] [b3,e4,f#4] [g#3,b3,e4] [f#3,a3,c#4]>").slow(2)
    .s("gm_choir_aahs").vib(3.1).vibmod(0.12)
    .adsr("2.4:2.8:0.54:7.6")
    .hpf(240).lpf(sine.range(620,2050).slow(16)).lpq(1.4)
    .lpenv(0.9).lpattack(2.6).lpdecay(3.4).lpsustain(0.15)
    .pan(cosine.range(0.32,0.68).slow(16))
    .room(0.97).roomsize(10).delay(0.21).delaysync(7/8).delayfeedback(0.36)
    .gain(sine.range(0.105,0.165).slow(12)).orbit(6),
  // glass — isolated bright droplets ringing across the rooftops
  note("<[~@5 c#6@2 g#5] [~@3 e5@2 ~@3] ~ [~@4 b5@2 a5@2] [~@6 f#5@2] [~@3 c#6@3 e6@2] [~@5 b5@2 g#5] [f#5@3 ~@5]>").slow(2)
    .s("sine").fm(sine.range(1.2,3.6).slow(12)).fmh(3.01)
    .fmdecay(0.38).fmsustain(0.035)
    .adsr("0.045:1.65:0.045:4.8")
    .hpf(460).lpf(cosine.range(2200,5400).slow(16))
    .pan(perlin.range(0.14,0.86).slow(4))
    .room(0.94).roomsize(10).delay(0.39).delaysync(5/16).delayfeedback(0.48)
    .gain(sine.range(0.17,0.26).slow(12)).orbit(7)
)

// version 36, cycle 224 for 12: Sweep a low, falling engine through the downpour and let a lonely electric piano pick out a descending answer in its wake.
const v36 = stack(
  // skyline — immense low brass bending out of the rain
  note("<[f#3@7 ~] [~@2 c#4@6] [b3@5 a3@3] [g#3@6 ~@2] ~ [~@3 e3@5] [f#3@7 ~] ~>").slow(2)
    .s("supersaw").unison(8).detune(0.42).spread(0.93)
    .penv("<-9 -5 2 -3 -7 -8 -5 2>").pattack(0.12).pdecay(1.65)
    .vib(3.8).vibmod(0.23).noise(0.035)
    .adsr("0.72:3.2:0.62:6.8")
    .hpf(92).lpf(sine.range(380,1250).slow(16)).lpq(2.1)
    .lpenv(2.8).lpattack(1.55).lpdecay(3.1).lpsustain(0.12)
    .pan(cosine.range(0.39,0.61).slow(16))
    .room(0.96).roomsize(10).delay(0.28).delaysync(7/8).delayfeedback(0.42)
    .gain(sine.range(0.22,0.32).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — suspended strings opening above the dark pedal
  note("<[f#2,c#3,g#3,a3] [d2,a2,c#3,e3] [f#2,b2,c#3,e3] [c#2,g#2,b2,f#3]>").slow(4)
    .s("supersaw").unison(8).detune(0.29).spread(0.98)
    .adsr("4.8:3.6:0.42:8.2")
    .hpf(115).lpf(sine.range(210,610).slow(16)).lpq(1.5)
    .lpenv(1.3).lpattack(4.8).lpdecay(3.6).lpsustain(0.1)
    .phaser(0.048).phaserdepth(0.58)
    .room(0.94).roomsize(10).delay(0.16).delaysync(7/8).delayfeedback(0.32)
    .gain(cosine.range(0.095,0.155).slow(16)).orbit(3),
  // rainfall — close silver spray over rolling sheets of rain
  stack(s("pink*2").adsr("0.48:1.2:0.72:2.4").hpf(980)
      .bpf(perlin.range(1800,4200).slow(8)).bpq(0.65)
      .pan(sine.range(0.24,0.76).slow(8)).gain(0.14),
    s("white*16").degradeBy(0.32).adsr("0.012:0.065:0:0.14")
      .bpf(rand.range(3600,9200)).bpq(2.8)
      .pan(rand.range(0.04,0.96)).gain(rand.range(0.018,0.072)))
    .room(0.68).roomsize(7).delay(0.09).delaysync(3/16).delayfeedback(0.22)
    .orbit(4),
  // flyover — a heavy turbine passing behind the towers
  note("<[~@2 c#3@6] [b2@5 ~@3] ~ ~ [~@3 e3@5] [c#3@6 ~@2] ~ ~>").slow(2)
    .s("sawtooth").detune(0.32).noise(0.19)
    .penv("<5 2 0 0 7 3 0 0>").pattack(0.23).pdecay(3.6)
    .adsr("1.65:2.3:0.48:5.4")
    .hpf(105).lpf(sine.range(240,810).slow(8)).lpq(2.4)
    .lpenv(1.6).lpattack(1.45).lpdecay(2.7).lpsustain(0.08)
    .pan(cosine.range(0.12,0.88).slow(8))
    .room(0.87).roomsize(9).delay(0.14).delaysync(7/8).delayfeedback(0.26)
    .gain(sine.range(0.115,0.21).slow(8)).orbit(6),
  // windows — soft electric piano falling through the rain
  note("<~ [~@5 c#5@2 b4] [a4@3 ~ e4@3 ~] [~@4 g#4@3 ~] ~ [~@4 e5@2 c#5@2] [b4@3 a4@2 ~@3] [g#4@2 f#4@4 ~@2]>").slow(2)
    .s("gm_epiano1").vib(3.6).vibmod(0.09)
    .adsr("0.085:2.2:0.12:5.6")
    .hpf(205).lpf(cosine.range(1250,3100).slow(16)).lpq(1.3)
    .pan(sine.range(0.34,0.66).slow(12))
    .room(0.91).roomsize(10).delay(0.34).delaysync(3/8).delayfeedback(0.45)
    .gain(sine.range(0.24,0.34).slow(12)).orbit(7)
)

// version 37, cycle 236 for 24: Thicken the downpour into broad, windblown sheets with bright droplets pattering against the glass.
const v37 = stack(
  // skyline — immense low brass bending out of the rain
  note("<[f#3@7 ~] [~@2 c#4@6] [b3@5 a3@3] [g#3@6 ~@2] ~ [~@3 e3@5] [f#3@7 ~] ~>").slow(2)
    .s("supersaw").unison(8).detune(0.42).spread(0.93)
    .penv("<-9 -5 2 -3 -7 -8 -5 2>").pattack(0.12).pdecay(1.65)
    .vib(3.8).vibmod(0.23).noise(0.035)
    .adsr("0.72:3.2:0.62:6.8")
    .hpf(92).lpf(sine.range(380,1250).slow(16)).lpq(2.1)
    .lpenv(2.8).lpattack(1.55).lpdecay(3.1).lpsustain(0.12)
    .pan(cosine.range(0.39,0.61).slow(16))
    .room(0.96).roomsize(10).delay(0.28).delaysync(7/8).delayfeedback(0.42)
    .gain(sine.range(0.22,0.32).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — suspended strings opening above the dark pedal
  note("<[f#2,c#3,g#3,a3] [d2,a2,c#3,e3] [f#2,b2,c#3,e3] [c#2,g#2,b2,f#3]>").slow(4)
    .s("supersaw").unison(8).detune(0.29).spread(0.98)
    .adsr("4.8:3.6:0.42:8.2")
    .hpf(115).lpf(sine.range(210,610).slow(16)).lpq(1.5)
    .lpenv(1.3).lpattack(4.8).lpdecay(3.6).lpsustain(0.1)
    .phaser(0.048).phaserdepth(0.58)
    .room(0.94).roomsize(10).delay(0.16).delaysync(7/8).delayfeedback(0.32)
    .gain(cosine.range(0.095,0.155).slow(16)).orbit(3),
  // rainfall — wind-driven curtains and droplets on the glass
  stack(s("pink*2").adsr("0.62:1.4:0.78:2.8").hpf(520)
      .bpf(perlin.range(1050,3600).slow(6)).bpq(0.52)
      .pan(sine.range(0.18,0.82).slow(12)).gain(sine.range(0.16,0.26).slow(8)),
    s("white*32").degradeBy(0.38).adsr("0.004:0.043:0:0.095")
      .bpf(rand.range(3100,10500)).bpq(3.4)
      .pan(rand.range(0.03,0.97)).gain(rand.range(0.022,0.085)),
    s("pink*8").degradeBy(0.48).adsr("0.018:0.15:0:0.28")
      .bpf(rand.range(950,2800)).bpq(4.5).pan(rand).gain(0.085))
    .room(0.48).roomsize(5).delay(0.065).delaysync(3/16).delayfeedback(0.18)
    .orbit(4),
  // flyover — a heavy turbine passing behind the towers
  note("<[~@2 c#3@6] [b2@5 ~@3] ~ ~ [~@3 e3@5] [c#3@6 ~@2] ~ ~>").slow(2)
    .s("sawtooth").detune(0.32).noise(0.19)
    .penv("<5 2 0 0 7 3 0 0>").pattack(0.23).pdecay(3.6)
    .adsr("1.65:2.3:0.48:5.4")
    .hpf(105).lpf(sine.range(240,810).slow(8)).lpq(2.4)
    .lpenv(1.6).lpattack(1.45).lpdecay(2.7).lpsustain(0.08)
    .pan(cosine.range(0.12,0.88).slow(8))
    .room(0.87).roomsize(9).delay(0.14).delaysync(7/8).delayfeedback(0.26)
    .gain(sine.range(0.115,0.21).slow(8)).orbit(6),
  // windows — soft electric piano falling through the rain
  note("<~ [~@5 c#5@2 b4] [a4@3 ~ e4@3 ~] [~@4 g#4@3 ~] ~ [~@4 e5@2 c#5@2] [b4@3 a4@2 ~@3] [g#4@2 f#4@4 ~@2]>").slow(2)
    .s("gm_epiano1").vib(3.6).vibmod(0.09)
    .adsr("0.085:2.2:0.12:5.6")
    .hpf(205).lpf(cosine.range(1250,3100).slow(16)).lpq(1.3)
    .pan(sine.range(0.34,0.66).slow(12))
    .room(0.91).roomsize(10).delay(0.34).delaysync(3/8).delayfeedback(0.45)
    .gain(sine.range(0.24,0.34).slow(12)).orbit(7)
)

// version 38, cycle 260 for 24: Let the turbine recede into a distant, wavering choir that blooms between the foghorn calls.
const v38 = stack(
  // skyline — immense low brass bending out of the rain
  note("<[f#3@7 ~] [~@2 c#4@6] [b3@5 a3@3] [g#3@6 ~@2] ~ [~@3 e3@5] [f#3@7 ~] ~>").slow(2)
    .s("supersaw").unison(8).detune(0.42).spread(0.93)
    .penv("<-9 -5 2 -3 -7 -8 -5 2>").pattack(0.12).pdecay(1.65)
    .vib(3.8).vibmod(0.23).noise(0.035)
    .adsr("0.72:3.2:0.62:6.8")
    .hpf(92).lpf(sine.range(380,1250).slow(16)).lpq(2.1)
    .lpenv(2.8).lpattack(1.55).lpdecay(3.1).lpsustain(0.12)
    .pan(cosine.range(0.39,0.61).slow(16))
    .room(0.96).roomsize(10).delay(0.28).delaysync(7/8).delayfeedback(0.42)
    .gain(sine.range(0.22,0.32).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — suspended strings opening above the dark pedal
  note("<[f#2,c#3,g#3,a3] [d2,a2,c#3,e3] [f#2,b2,c#3,e3] [c#2,g#2,b2,f#3]>").slow(4)
    .s("supersaw").unison(8).detune(0.29).spread(0.98)
    .adsr("4.8:3.6:0.42:8.2")
    .hpf(115).lpf(sine.range(210,610).slow(16)).lpq(1.5)
    .lpenv(1.3).lpattack(4.8).lpdecay(3.6).lpsustain(0.1)
    .phaser(0.048).phaserdepth(0.58)
    .room(0.94).roomsize(10).delay(0.16).delaysync(7/8).delayfeedback(0.32)
    .gain(cosine.range(0.095,0.155).slow(16)).orbit(3),
  // rainfall — wind-driven curtains and droplets on the glass
  stack(s("pink*2").adsr("0.62:1.4:0.78:2.8").hpf(520)
      .bpf(perlin.range(1050,3600).slow(6)).bpq(0.52)
      .pan(sine.range(0.18,0.82).slow(12)).gain(sine.range(0.16,0.26).slow(8)),
    s("white*32").degradeBy(0.38).adsr("0.004:0.043:0:0.095")
      .bpf(rand.range(3100,10500)).bpq(3.4)
      .pan(rand.range(0.03,0.97)).gain(rand.range(0.022,0.085)),
    s("pink*8").degradeBy(0.48).adsr("0.018:0.15:0:0.28")
      .bpf(rand.range(950,2800)).bpq(4.5).pan(rand).gain(0.085))
    .room(0.48).roomsize(5).delay(0.065).delaysync(3/16).delayfeedback(0.18)
    .orbit(4),
  // ghosts — wordless voices suspended above the flooded streets
  note("<~ [a3,c#4] [g#3,b3] [f#3,c#4] ~ [a3,e4] [g#3,b3] [f#3,a3]>").slow(2)
    .s("gm_choir_aahs").vib(3.2).vibmod(0.14)
    .adsr("2.35:3.1:0.48:7.6")
    .hpf(235).lpf(sine.range(650,1950).slow(16)).lpq(1.4)
    .lpenv(0.85).lpattack(2.5).lpdecay(3.2).lpsustain(0.12)
    .pan(cosine.range(0.29,0.71).slow(16))
    .room(0.97).roomsize(10).delay(0.22).delaysync(7/8).delayfeedback(0.36)
    .gain(sine.range(0.115,0.19).slow(12)).orbit(6),
  // windows — soft electric piano falling through the rain
  note("<~ [~@5 c#5@2 b4] [a4@3 ~ e4@3 ~] [~@4 g#4@3 ~] ~ [~@4 e5@2 c#5@2] [b4@3 a4@2 ~@3] [g#4@2 f#4@4 ~@2]>").slow(2)
    .s("gm_epiano1").vib(3.6).vibmod(0.09)
    .adsr("0.085:2.2:0.12:5.6")
    .hpf(205).lpf(cosine.range(1250,3100).slow(16)).lpq(1.3)
    .pan(sine.range(0.34,0.66).slow(12))
    .room(0.91).roomsize(10).delay(0.34).delaysync(3/8).delayfeedback(0.45)
    .gain(sine.range(0.24,0.34).slow(12)).orbit(7)
)

// version 39, cycle 284 for 40: Turn the electric piano into a high, lonely analog whistle that bends into long notes above the rain.
const v39 = stack(
  // skyline — immense low brass bending out of the rain
  note("<[f#3@7 ~] [~@2 c#4@6] [b3@5 a3@3] [g#3@6 ~@2] ~ [~@3 e3@5] [f#3@7 ~] ~>").slow(2)
    .s("supersaw").unison(8).detune(0.42).spread(0.93)
    .penv("<-9 -5 2 -3 -7 -8 -5 2>").pattack(0.12).pdecay(1.65)
    .vib(3.8).vibmod(0.23).noise(0.035)
    .adsr("0.72:3.2:0.62:6.8")
    .hpf(92).lpf(sine.range(380,1250).slow(16)).lpq(2.1)
    .lpenv(2.8).lpattack(1.55).lpdecay(3.1).lpsustain(0.12)
    .pan(cosine.range(0.39,0.61).slow(16))
    .room(0.96).roomsize(10).delay(0.28).delaysync(7/8).delayfeedback(0.42)
    .gain(sine.range(0.22,0.32).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — suspended strings opening above the dark pedal
  note("<[f#2,c#3,g#3,a3] [d2,a2,c#3,e3] [f#2,b2,c#3,e3] [c#2,g#2,b2,f#3]>").slow(4)
    .s("supersaw").unison(8).detune(0.29).spread(0.98)
    .adsr("4.8:3.6:0.42:8.2")
    .hpf(115).lpf(sine.range(210,610).slow(16)).lpq(1.5)
    .lpenv(1.3).lpattack(4.8).lpdecay(3.6).lpsustain(0.1)
    .phaser(0.048).phaserdepth(0.58)
    .room(0.94).roomsize(10).delay(0.16).delaysync(7/8).delayfeedback(0.32)
    .gain(cosine.range(0.095,0.155).slow(16)).orbit(3),
  // rainfall — wind-driven curtains and droplets on the glass
  stack(s("pink*2").adsr("0.62:1.4:0.78:2.8").hpf(520)
      .bpf(perlin.range(1050,3600).slow(6)).bpq(0.52)
      .pan(sine.range(0.18,0.82).slow(12)).gain(sine.range(0.16,0.26).slow(8)),
    s("white*32").degradeBy(0.38).adsr("0.004:0.043:0:0.095")
      .bpf(rand.range(3100,10500)).bpq(3.4)
      .pan(rand.range(0.03,0.97)).gain(rand.range(0.022,0.085)),
    s("pink*8").degradeBy(0.48).adsr("0.018:0.15:0:0.28")
      .bpf(rand.range(950,2800)).bpq(4.5).pan(rand).gain(0.085))
    .room(0.48).roomsize(5).delay(0.065).delaysync(3/16).delayfeedback(0.18)
    .orbit(4),
  // ghosts — wordless voices suspended above the flooded streets
  note("<~ [a3,c#4] [g#3,b3] [f#3,c#4] ~ [a3,e4] [g#3,b3] [f#3,a3]>").slow(2)
    .s("gm_choir_aahs").vib(3.2).vibmod(0.14)
    .adsr("2.35:3.1:0.48:7.6")
    .hpf(235).lpf(sine.range(650,1950).slow(16)).lpq(1.4)
    .lpenv(0.85).lpattack(2.5).lpdecay(3.2).lpsustain(0.12)
    .pan(cosine.range(0.29,0.71).slow(16))
    .room(0.97).roomsize(10).delay(0.22).delaysync(7/8).delayfeedback(0.36)
    .gain(sine.range(0.115,0.19).slow(12)).orbit(6),
  // neon — a wavering analog whistle reflected in wet rooftops
  note("<~ [~@3 c#5@5] [b4@3 a4@4 ~] [~@2 g#4@5 ~] ~ [~@4 e5@4] [c#5@5 b4@3] [a4@3 f#4@4 ~]>").slow(2)
    .s("triangle").fm(0.72).fmh(2).fmdecay(1.8).fmsustain(0.16)
    .penv("<-2 -3 1 -2 -1 -4 1 -2>").pattack(0.06).pdecay(0.58)
    .vib(4.6).vibmod(sine.range(0.12,0.34).slow(8))
    .adsr("0.48:1.9:0.46:5.8")
    .hpf(310).lpf(sine.range(1050,2450).slow(16)).lpq(1.7)
    .pan(cosine.range(0.28,0.72).slow(16))
    .room(0.95).roomsize(10).delay(0.38).delaysync(5/8).delayfeedback(0.47)
    .gain(cosine.range(0.21,0.31).slow(12)).orbit(7)
)

// version 40, cycle 324 for 40: Let the skyline brass sink into a deep, slow-bending harbor horn that calls twice through the rain.
const v40 = stack(
  // skyline — distant harbor horns rolling through the downpour
  note("<[f#2@7 ~] ~ [~@2 c#3@6] [b2@5 ~@3] ~ [~@3 e2@5] [f#2@6 ~@2] ~>").slow(2)
    .s("supersaw").unison(7).detune(0.36).spread(0.82)
    .penv("<-5 -3 -7 2 -4 -6 -3 1>").pattack(0.18).pdecay(2.1)
    .vib(2.7).vibmod(0.16).noise(0.045)
    .adsr("1.18:3.6:0.58:7.4")
    .hpf(58).lpf(sine.range(260,780).slow(16)).lpq(2.4)
    .lpenv(3.1).lpattack(1.85).lpdecay(3.4).lpsustain(0.1)
    .pan(cosine.range(0.32,0.68).slow(16))
    .room(0.97).roomsize(10).delay(0.32).delaysync(7/8).delayfeedback(0.46)
    .gain(sine.range(0.24,0.34).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — suspended strings opening above the dark pedal
  note("<[f#2,c#3,g#3,a3] [d2,a2,c#3,e3] [f#2,b2,c#3,e3] [c#2,g#2,b2,f#3]>").slow(4)
    .s("supersaw").unison(8).detune(0.29).spread(0.98)
    .adsr("4.8:3.6:0.42:8.2")
    .hpf(115).lpf(sine.range(210,610).slow(16)).lpq(1.5)
    .lpenv(1.3).lpattack(4.8).lpdecay(3.6).lpsustain(0.1)
    .phaser(0.048).phaserdepth(0.58)
    .room(0.94).roomsize(10).delay(0.16).delaysync(7/8).delayfeedback(0.32)
    .gain(cosine.range(0.095,0.155).slow(16)).orbit(3),
  // rainfall — wind-driven curtains and droplets on the glass
  stack(s("pink*2").adsr("0.62:1.4:0.78:2.8").hpf(520)
      .bpf(perlin.range(1050,3600).slow(6)).bpq(0.52)
      .pan(sine.range(0.18,0.82).slow(12)).gain(sine.range(0.16,0.26).slow(8)),
    s("white*32").degradeBy(0.38).adsr("0.004:0.043:0:0.095")
      .bpf(rand.range(3100,10500)).bpq(3.4)
      .pan(rand.range(0.03,0.97)).gain(rand.range(0.022,0.085)),
    s("pink*8").degradeBy(0.48).adsr("0.018:0.15:0:0.28")
      .bpf(rand.range(950,2800)).bpq(4.5).pan(rand).gain(0.085))
    .room(0.48).roomsize(5).delay(0.065).delaysync(3/16).delayfeedback(0.18)
    .orbit(4),
  // ghosts — wordless voices suspended above the flooded streets
  note("<~ [a3,c#4] [g#3,b3] [f#3,c#4] ~ [a3,e4] [g#3,b3] [f#3,a3]>").slow(2)
    .s("gm_choir_aahs").vib(3.2).vibmod(0.14)
    .adsr("2.35:3.1:0.48:7.6")
    .hpf(235).lpf(sine.range(650,1950).slow(16)).lpq(1.4)
    .lpenv(0.85).lpattack(2.5).lpdecay(3.2).lpsustain(0.12)
    .pan(cosine.range(0.29,0.71).slow(16))
    .room(0.97).roomsize(10).delay(0.22).delaysync(7/8).delayfeedback(0.36)
    .gain(sine.range(0.115,0.19).slow(12)).orbit(6),
  // neon — a wavering analog whistle reflected in wet rooftops
  note("<~ [~@3 c#5@5] [b4@3 a4@4 ~] [~@2 g#4@5 ~] ~ [~@4 e5@4] [c#5@5 b4@3] [a4@3 f#4@4 ~]>").slow(2)
    .s("triangle").fm(0.72).fmh(2).fmdecay(1.8).fmsustain(0.16)
    .penv("<-2 -3 1 -2 -1 -4 1 -2>").pattack(0.06).pdecay(0.58)
    .vib(4.6).vibmod(sine.range(0.12,0.34).slow(8))
    .adsr("0.48:1.9:0.46:5.8")
    .hpf(310).lpf(sine.range(1050,2450).slow(16)).lpq(1.7)
    .pan(cosine.range(0.28,0.72).slow(16))
    .room(0.95).roomsize(10).delay(0.38).delaysync(5/8).delayfeedback(0.47)
    .gain(cosine.range(0.21,0.31).slow(12)).orbit(7)
)

// version 41, cycle 364 for 40: Let the choir dissolve into a low, Doppler-bending airship passing overhead through the rain.
const v41 = stack(
  // skyline — distant harbor horns rolling through the downpour
  note("<[f#2@7 ~] ~ [~@2 c#3@6] [b2@5 ~@3] ~ [~@3 e2@5] [f#2@6 ~@2] ~>").slow(2)
    .s("supersaw").unison(7).detune(0.36).spread(0.82)
    .penv("<-5 -3 -7 2 -4 -6 -3 1>").pattack(0.18).pdecay(2.1)
    .vib(2.7).vibmod(0.16).noise(0.045)
    .adsr("1.18:3.6:0.58:7.4")
    .hpf(58).lpf(sine.range(260,780).slow(16)).lpq(2.4)
    .lpenv(3.1).lpattack(1.85).lpdecay(3.4).lpsustain(0.1)
    .pan(cosine.range(0.32,0.68).slow(16))
    .room(0.97).roomsize(10).delay(0.32).delaysync(7/8).delayfeedback(0.46)
    .gain(sine.range(0.24,0.34).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — suspended strings opening above the dark pedal
  note("<[f#2,c#3,g#3,a3] [d2,a2,c#3,e3] [f#2,b2,c#3,e3] [c#2,g#2,b2,f#3]>").slow(4)
    .s("supersaw").unison(8).detune(0.29).spread(0.98)
    .adsr("4.8:3.6:0.42:8.2")
    .hpf(115).lpf(sine.range(210,610).slow(16)).lpq(1.5)
    .lpenv(1.3).lpattack(4.8).lpdecay(3.6).lpsustain(0.1)
    .phaser(0.048).phaserdepth(0.58)
    .room(0.94).roomsize(10).delay(0.16).delaysync(7/8).delayfeedback(0.32)
    .gain(cosine.range(0.095,0.155).slow(16)).orbit(3),
  // rainfall — wind-driven curtains and droplets on the glass
  stack(s("pink*2").adsr("0.62:1.4:0.78:2.8").hpf(520)
      .bpf(perlin.range(1050,3600).slow(6)).bpq(0.52)
      .pan(sine.range(0.18,0.82).slow(12)).gain(sine.range(0.16,0.26).slow(8)),
    s("white*32").degradeBy(0.38).adsr("0.004:0.043:0:0.095")
      .bpf(rand.range(3100,10500)).bpq(3.4)
      .pan(rand.range(0.03,0.97)).gain(rand.range(0.022,0.085)),
    s("pink*8").degradeBy(0.48).adsr("0.018:0.15:0:0.28")
      .bpf(rand.range(950,2800)).bpq(4.5).pan(rand).gain(0.085))
    .room(0.48).roomsize(5).delay(0.065).delaysync(3/16).delayfeedback(0.18)
    .orbit(4),
  // airship — a turbine swells overhead and falls away into the mist
  note("<[~ f#2@3] [e2@3 ~] ~ [c#3@3 ~]>").slow(4)
    .s("sawtooth").fm(sine.range(0.65,2.4).slow(12)).fmh(1.01)
    .noise(0.32).penv(7).pattack(1.6).pdecay(4.8)
    .adsr("2.8:3.4:0.46:6.8")
    .hpf(105).lpf(sine.range(280,1250).slow(12)).lpq(3.2)
    .lpenv(1.7).lpattack(2.7).lpdecay(3.9).lpsustain(0.08)
    .pan(cosine.range(0.08,0.92).slow(16))
    .room(0.88).roomsize(10).delay(0.18).delaysync(7/8).delayfeedback(0.32)
    .gain(sine.range(0.105,0.22).slow(12)).orbit(6),
  // neon — a wavering analog whistle reflected in wet rooftops
  note("<~ [~@3 c#5@5] [b4@3 a4@4 ~] [~@2 g#4@5 ~] ~ [~@4 e5@4] [c#5@5 b4@3] [a4@3 f#4@4 ~]>").slow(2)
    .s("triangle").fm(0.72).fmh(2).fmdecay(1.8).fmsustain(0.16)
    .penv("<-2 -3 1 -2 -1 -4 1 -2>").pattack(0.06).pdecay(0.58)
    .vib(4.6).vibmod(sine.range(0.12,0.34).slow(8))
    .adsr("0.48:1.9:0.46:5.8")
    .hpf(310).lpf(sine.range(1050,2450).slow(16)).lpq(1.7)
    .pan(cosine.range(0.28,0.72).slow(16))
    .room(0.95).roomsize(10).delay(0.38).delaysync(5/8).delayfeedback(0.47)
    .gain(cosine.range(0.21,0.31).slow(12)).orbit(7)
)

// version 42, cycle 404 for 40: Let the neon whistle dissolve into sparse, glassy electric piano notes echoing down the rain-soaked streets.
const v42 = stack(
  // skyline — distant harbor horns rolling through the downpour
  note("<[f#2@7 ~] ~ [~@2 c#3@6] [b2@5 ~@3] ~ [~@3 e2@5] [f#2@6 ~@2] ~>").slow(2)
    .s("supersaw").unison(7).detune(0.36).spread(0.82)
    .penv("<-5 -3 -7 2 -4 -6 -3 1>").pattack(0.18).pdecay(2.1)
    .vib(2.7).vibmod(0.16).noise(0.045)
    .adsr("1.18:3.6:0.58:7.4")
    .hpf(58).lpf(sine.range(260,780).slow(16)).lpq(2.4)
    .lpenv(3.1).lpattack(1.85).lpdecay(3.4).lpsustain(0.1)
    .pan(cosine.range(0.32,0.68).slow(16))
    .room(0.97).roomsize(10).delay(0.32).delaysync(7/8).delayfeedback(0.46)
    .gain(sine.range(0.24,0.34).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — suspended strings opening above the dark pedal
  note("<[f#2,c#3,g#3,a3] [d2,a2,c#3,e3] [f#2,b2,c#3,e3] [c#2,g#2,b2,f#3]>").slow(4)
    .s("supersaw").unison(8).detune(0.29).spread(0.98)
    .adsr("4.8:3.6:0.42:8.2")
    .hpf(115).lpf(sine.range(210,610).slow(16)).lpq(1.5)
    .lpenv(1.3).lpattack(4.8).lpdecay(3.6).lpsustain(0.1)
    .phaser(0.048).phaserdepth(0.58)
    .room(0.94).roomsize(10).delay(0.16).delaysync(7/8).delayfeedback(0.32)
    .gain(cosine.range(0.095,0.155).slow(16)).orbit(3),
  // rainfall — wind-driven curtains and droplets on the glass
  stack(s("pink*2").adsr("0.62:1.4:0.78:2.8").hpf(520)
      .bpf(perlin.range(1050,3600).slow(6)).bpq(0.52)
      .pan(sine.range(0.18,0.82).slow(12)).gain(sine.range(0.16,0.26).slow(8)),
    s("white*32").degradeBy(0.38).adsr("0.004:0.043:0:0.095")
      .bpf(rand.range(3100,10500)).bpq(3.4)
      .pan(rand.range(0.03,0.97)).gain(rand.range(0.022,0.085)),
    s("pink*8").degradeBy(0.48).adsr("0.018:0.15:0:0.28")
      .bpf(rand.range(950,2800)).bpq(4.5).pan(rand).gain(0.085))
    .room(0.48).roomsize(5).delay(0.065).delaysync(3/16).delayfeedback(0.18)
    .orbit(4),
  // airship — a turbine swells overhead and falls away into the mist
  note("<[~ f#2@3] [e2@3 ~] ~ [c#3@3 ~]>").slow(4)
    .s("sawtooth").fm(sine.range(0.65,2.4).slow(12)).fmh(1.01)
    .noise(0.32).penv(7).pattack(1.6).pdecay(4.8)
    .adsr("2.8:3.4:0.46:6.8")
    .hpf(105).lpf(sine.range(280,1250).slow(12)).lpq(3.2)
    .lpenv(1.7).lpattack(2.7).lpdecay(3.9).lpsustain(0.08)
    .pan(cosine.range(0.08,0.92).slow(16))
    .room(0.88).roomsize(10).delay(0.18).delaysync(7/8).delayfeedback(0.32)
    .gain(sine.range(0.105,0.22).slow(12)).orbit(6),
  // reflections — a solitary electric piano beneath the neon rain
  note("<[~@5 c#5@2 a4] [g#4@3 ~@5] [~@3 e4@2 f#4@3] ~ [~@4 b4@3 a4] [e4@2 ~@3 c#4@3] [~@4 g#4@2 e4@2] [f#4@5 ~@3]>").slow(2)
    .s("gm_epiano1").velocity("<0.72 0.58 0.68 0.55>")
    .adsr("0.085:1.65:0.18:5.6")
    .hpf(185).lpf(sine.range(1100,3200).slow(16)).lpq(1.35)
    .vib(3.2).vibmod(0.08)
    .pan(cosine.range(0.32,0.68).slow(12))
    .room(0.92).roomsize(10).delay(0.42).delaysync(5/8).delayfeedback(0.52)
    .gain(sine.range(0.3,0.41).slow(12)).orbit(7)
)

// version 43, cycle 444 for 40: Let distant thunder roll across the skyline beneath a heavier, gusting wash of rain.
const v43 = stack(
  // skyline — distant harbor horns rolling through the downpour
  note("<[f#2@7 ~] ~ [~@2 c#3@6] [b2@5 ~@3] ~ [~@3 e2@5] [f#2@6 ~@2] ~>").slow(2)
    .s("supersaw").unison(7).detune(0.36).spread(0.82)
    .penv("<-5 -3 -7 2 -4 -6 -3 1>").pattack(0.18).pdecay(2.1)
    .vib(2.7).vibmod(0.16).noise(0.045)
    .adsr("1.18:3.6:0.58:7.4")
    .hpf(58).lpf(sine.range(260,780).slow(16)).lpq(2.4)
    .lpenv(3.1).lpattack(1.85).lpdecay(3.4).lpsustain(0.1)
    .pan(cosine.range(0.32,0.68).slow(16))
    .room(0.97).roomsize(10).delay(0.32).delaysync(7/8).delayfeedback(0.46)
    .gain(sine.range(0.24,0.34).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — suspended strings opening above the dark pedal
  note("<[f#2,c#3,g#3,a3] [d2,a2,c#3,e3] [f#2,b2,c#3,e3] [c#2,g#2,b2,f#3]>").slow(4)
    .s("supersaw").unison(8).detune(0.29).spread(0.98)
    .adsr("4.8:3.6:0.42:8.2")
    .hpf(115).lpf(sine.range(210,610).slow(16)).lpq(1.5)
    .lpenv(1.3).lpattack(4.8).lpdecay(3.6).lpsustain(0.1)
    .phaser(0.048).phaserdepth(0.58)
    .room(0.94).roomsize(10).delay(0.16).delaysync(7/8).delayfeedback(0.32)
    .gain(cosine.range(0.095,0.155).slow(16)).orbit(3),
  // stormfront — rolling thunder behind the rain on the glass
  stack(s("pink*2").adsr("0.68:1.6:0.76:3.2").hpf(410)
      .bpf(perlin.range(850,3200).slow(8)).bpq(0.48)
      .pan(sine.range(0.16,0.84).slow(12)).gain(sine.range(0.19,0.31).slow(8)),
    s("white*32").degradeBy(0.42).adsr("0.003:0.052:0:0.12")
      .bpf(rand.range(2800,9800)).bpq(3.6)
      .pan(rand.range(0.03,0.97)).gain(rand.range(0.025,0.085)),
    s("<~ [~ brown@3] ~ ~ ~ [~@2 brown@5 ~] ~ ~>").slow(2)
      .adsr("0.38:2.8:0.22:5.8").hpf(42).lpf(145).lpq(2.2)
      .lpenv(1.8).lpattack(0.19).lpdecay(2.9).lpsustain(0)
      .pan(cosine.range(0.24,0.76).slow(16)).gain(0.38))
    .room(0.68).roomsize(8).delay(0.075).delaysync(3/16).delayfeedback(0.22).orbit(4),
  // airship — a turbine swells overhead and falls away into the mist
  note("<[~ f#2@3] [e2@3 ~] ~ [c#3@3 ~]>").slow(4)
    .s("sawtooth").fm(sine.range(0.65,2.4).slow(12)).fmh(1.01)
    .noise(0.32).penv(7).pattack(1.6).pdecay(4.8)
    .adsr("2.8:3.4:0.46:6.8")
    .hpf(105).lpf(sine.range(280,1250).slow(12)).lpq(3.2)
    .lpenv(1.7).lpattack(2.7).lpdecay(3.9).lpsustain(0.08)
    .pan(cosine.range(0.08,0.92).slow(16))
    .room(0.88).roomsize(10).delay(0.18).delaysync(7/8).delayfeedback(0.32)
    .gain(sine.range(0.105,0.22).slow(12)).orbit(6),
  // reflections — a solitary electric piano beneath the neon rain
  note("<[~@5 c#5@2 a4] [g#4@3 ~@5] [~@3 e4@2 f#4@3] ~ [~@4 b4@3 a4] [e4@2 ~@3 c#4@3] [~@4 g#4@2 e4@2] [f#4@5 ~@3]>").slow(2)
    .s("gm_epiano1").velocity("<0.72 0.58 0.68 0.55>")
    .adsr("0.085:1.65:0.18:5.6")
    .hpf(185).lpf(sine.range(1100,3200).slow(16)).lpq(1.35)
    .vib(3.2).vibmod(0.08)
    .pan(cosine.range(0.32,0.68).slow(12))
    .room(0.92).roomsize(10).delay(0.42).delaysync(5/8).delayfeedback(0.52)
    .gain(sine.range(0.3,0.41).slow(12)).orbit(7)
)

// version 44, cycle 484 for 60: Lift the dark strings into a luminous, slowly bending analog pad that blooms through the rain.
const v44 = stack(
  // skyline — distant harbor horns rolling through the downpour
  note("<[f#2@7 ~] ~ [~@2 c#3@6] [b2@5 ~@3] ~ [~@3 e2@5] [f#2@6 ~@2] ~>").slow(2)
    .s("supersaw").unison(7).detune(0.36).spread(0.82)
    .penv("<-5 -3 -7 2 -4 -6 -3 1>").pattack(0.18).pdecay(2.1)
    .vib(2.7).vibmod(0.16).noise(0.045)
    .adsr("1.18:3.6:0.58:7.4")
    .hpf(58).lpf(sine.range(260,780).slow(16)).lpq(2.4)
    .lpenv(3.1).lpattack(1.85).lpdecay(3.4).lpsustain(0.1)
    .pan(cosine.range(0.32,0.68).slow(16))
    .room(0.97).roomsize(10).delay(0.32).delaysync(7/8).delayfeedback(0.46)
    .gain(sine.range(0.24,0.34).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — silver synth strings blooming through the rain
  note("<[a3,c#4,e4,g#4] [a3,c#4,e4,f#4] [b3,c#4,e4,f#4] [g#3,b3,c#4,e4]>").slow(4)
    .s("supersaw").unison(7).detune(0.42).spread(0.98)
    .penv(-0.65).pattack(0.18).pdecay(3.2).vib(3.1).vibmod(0.12)
    .adsr("3.6:4.2:0.48:8.6")
    .hpf(210).lpf(sine.range(480,1550).slow(16)).lpq(2.1)
    .lpenv(1.6).lpattack(3.8).lpdecay(4.1).lpsustain(0.12)
    .phaser(0.072).phaserdepth(0.65)
    .room(0.96).roomsize(10).delay(0.24).delaysync(7/8).delayfeedback(0.38)
    .gain(cosine.range(0.085,0.145).slow(16)).orbit(3),
  // stormfront — rolling thunder behind the rain on the glass
  stack(s("pink*2").adsr("0.68:1.6:0.76:3.2").hpf(410)
      .bpf(perlin.range(850,3200).slow(8)).bpq(0.48)
      .pan(sine.range(0.16,0.84).slow(12)).gain(sine.range(0.19,0.31).slow(8)),
    s("white*32").degradeBy(0.42).adsr("0.003:0.052:0:0.12")
      .bpf(rand.range(2800,9800)).bpq(3.6)
      .pan(rand.range(0.03,0.97)).gain(rand.range(0.025,0.085)),
    s("<~ [~ brown@3] ~ ~ ~ [~@2 brown@5 ~] ~ ~>").slow(2)
      .adsr("0.38:2.8:0.22:5.8").hpf(42).lpf(145).lpq(2.2)
      .lpenv(1.8).lpattack(0.19).lpdecay(2.9).lpsustain(0)
      .pan(cosine.range(0.24,0.76).slow(16)).gain(0.38))
    .room(0.68).roomsize(8).delay(0.075).delaysync(3/16).delayfeedback(0.22).orbit(4),
  // airship — a turbine swells overhead and falls away into the mist
  note("<[~ f#2@3] [e2@3 ~] ~ [c#3@3 ~]>").slow(4)
    .s("sawtooth").fm(sine.range(0.65,2.4).slow(12)).fmh(1.01)
    .noise(0.32).penv(7).pattack(1.6).pdecay(4.8)
    .adsr("2.8:3.4:0.46:6.8")
    .hpf(105).lpf(sine.range(280,1250).slow(12)).lpq(3.2)
    .lpenv(1.7).lpattack(2.7).lpdecay(3.9).lpsustain(0.08)
    .pan(cosine.range(0.08,0.92).slow(16))
    .room(0.88).roomsize(10).delay(0.18).delaysync(7/8).delayfeedback(0.32)
    .gain(sine.range(0.105,0.22).slow(12)).orbit(6),
  // reflections — a solitary electric piano beneath the neon rain
  note("<[~@5 c#5@2 a4] [g#4@3 ~@5] [~@3 e4@2 f#4@3] ~ [~@4 b4@3 a4] [e4@2 ~@3 c#4@3] [~@4 g#4@2 e4@2] [f#4@5 ~@3]>").slow(2)
    .s("gm_epiano1").velocity("<0.72 0.58 0.68 0.55>")
    .adsr("0.085:1.65:0.18:5.6")
    .hpf(185).lpf(sine.range(1100,3200).slow(16)).lpq(1.35)
    .vib(3.2).vibmod(0.08)
    .pan(cosine.range(0.32,0.68).slow(12))
    .room(0.92).roomsize(10).delay(0.42).delaysync(5/8).delayfeedback(0.52)
    .gain(sine.range(0.3,0.41).slow(12)).orbit(7)
)

// version 45, cycle 544 for 32: Let the airship drift away, leaving a distant, breathy sax-like synth bending a lonely phrase above the neon rain.
const v45 = stack(
  // skyline — distant harbor horns rolling through the downpour
  note("<[f#2@7 ~] ~ [~@2 c#3@6] [b2@5 ~@3] ~ [~@3 e2@5] [f#2@6 ~@2] ~>").slow(2)
    .s("supersaw").unison(7).detune(0.36).spread(0.82)
    .penv("<-5 -3 -7 2 -4 -6 -3 1>").pattack(0.18).pdecay(2.1)
    .vib(2.7).vibmod(0.16).noise(0.045)
    .adsr("1.18:3.6:0.58:7.4")
    .hpf(58).lpf(sine.range(260,780).slow(16)).lpq(2.4)
    .lpenv(3.1).lpattack(1.85).lpdecay(3.4).lpsustain(0.1)
    .pan(cosine.range(0.32,0.68).slow(16))
    .room(0.97).roomsize(10).delay(0.32).delaysync(7/8).delayfeedback(0.46)
    .gain(sine.range(0.24,0.34).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — silver synth strings blooming through the rain
  note("<[a3,c#4,e4,g#4] [a3,c#4,e4,f#4] [b3,c#4,e4,f#4] [g#3,b3,c#4,e4]>").slow(4)
    .s("supersaw").unison(7).detune(0.42).spread(0.98)
    .penv(-0.65).pattack(0.18).pdecay(3.2).vib(3.1).vibmod(0.12)
    .adsr("3.6:4.2:0.48:8.6")
    .hpf(210).lpf(sine.range(480,1550).slow(16)).lpq(2.1)
    .lpenv(1.6).lpattack(3.8).lpdecay(4.1).lpsustain(0.12)
    .phaser(0.072).phaserdepth(0.65)
    .room(0.96).roomsize(10).delay(0.24).delaysync(7/8).delayfeedback(0.38)
    .gain(cosine.range(0.085,0.145).slow(16)).orbit(3),
  // stormfront — rolling thunder behind the rain on the glass
  stack(s("pink*2").adsr("0.68:1.6:0.76:3.2").hpf(410)
      .bpf(perlin.range(850,3200).slow(8)).bpq(0.48)
      .pan(sine.range(0.16,0.84).slow(12)).gain(sine.range(0.19,0.31).slow(8)),
    s("white*32").degradeBy(0.42).adsr("0.003:0.052:0:0.12")
      .bpf(rand.range(2800,9800)).bpq(3.6)
      .pan(rand.range(0.03,0.97)).gain(rand.range(0.025,0.085)),
    s("<~ [~ brown@3] ~ ~ ~ [~@2 brown@5 ~] ~ ~>").slow(2)
      .adsr("0.38:2.8:0.22:5.8").hpf(42).lpf(145).lpq(2.2)
      .lpenv(1.8).lpattack(0.19).lpdecay(2.9).lpsustain(0)
      .pan(cosine.range(0.24,0.76).slow(16)).gain(0.38))
    .room(0.68).roomsize(8).delay(0.075).delaysync(3/16).delayfeedback(0.22).orbit(4),
  // nightfall — a breathy analog lament from a distant rooftop
  note("<[~@3 c#5@5] [b4@3 a4@5] [g#4@5 ~@3] ~ [~@5 e5@3] [c#5@6 b4@2] [a4@3 f#4@5] ~>").slow(2)
    .s("pulse").pw(0.38).pwrate(0.32).pwsweep(0.13)
    .noise(0.065).penv(-1.6).pattack(0.08).pdecay(0.62)
    .vib(4.6).vibmod(sine.range(0.09,0.29).slow(8))
    .adsr("0.46:1.7:0.48:4.8")
    .hpf(280).lpf(sine.range(950,2100).slow(16)).lpq(2.8)
    .lpenv(1.25).lpattack(0.52).lpdecay(1.8).lpsustain(0.12)
    .pan(cosine.range(0.38,0.64).slow(16))
    .room(0.94).roomsize(10).delay(0.34).delaysync(5/8).delayfeedback(0.46)
    .gain(sine.range(0.14,0.22).slow(12)).orbit(6),
  // reflections — a solitary electric piano beneath the neon rain
  note("<[~@5 c#5@2 a4] [g#4@3 ~@5] [~@3 e4@2 f#4@3] ~ [~@4 b4@3 a4] [e4@2 ~@3 c#4@3] [~@4 g#4@2 e4@2] [f#4@5 ~@3]>").slow(2)
    .s("gm_epiano1").velocity("<0.72 0.58 0.68 0.55>")
    .adsr("0.085:1.65:0.18:5.6")
    .hpf(185).lpf(sine.range(1100,3200).slow(16)).lpq(1.35)
    .vib(3.2).vibmod(0.08)
    .pan(cosine.range(0.32,0.68).slow(12))
    .room(0.92).roomsize(10).delay(0.42).delaysync(5/8).delayfeedback(0.52)
    .gain(sine.range(0.3,0.41).slow(12)).orbit(7)
)

// version 46, cycle 576 for 40: Let the electric piano dissolve into high, resonant droplets ringing off the neon rooftops.
const v46 = stack(
  // skyline — distant harbor horns rolling through the downpour
  note("<[f#2@7 ~] ~ [~@2 c#3@6] [b2@5 ~@3] ~ [~@3 e2@5] [f#2@6 ~@2] ~>").slow(2)
    .s("supersaw").unison(7).detune(0.36).spread(0.82)
    .penv("<-5 -3 -7 2 -4 -6 -3 1>").pattack(0.18).pdecay(2.1)
    .vib(2.7).vibmod(0.16).noise(0.045)
    .adsr("1.18:3.6:0.58:7.4")
    .hpf(58).lpf(sine.range(260,780).slow(16)).lpq(2.4)
    .lpenv(3.1).lpattack(1.85).lpdecay(3.4).lpsustain(0.1)
    .pan(cosine.range(0.32,0.68).slow(16))
    .room(0.97).roomsize(10).delay(0.32).delaysync(7/8).delayfeedback(0.46)
    .gain(sine.range(0.24,0.34).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — silver synth strings blooming through the rain
  note("<[a3,c#4,e4,g#4] [a3,c#4,e4,f#4] [b3,c#4,e4,f#4] [g#3,b3,c#4,e4]>").slow(4)
    .s("supersaw").unison(7).detune(0.42).spread(0.98)
    .penv(-0.65).pattack(0.18).pdecay(3.2).vib(3.1).vibmod(0.12)
    .adsr("3.6:4.2:0.48:8.6")
    .hpf(210).lpf(sine.range(480,1550).slow(16)).lpq(2.1)
    .lpenv(1.6).lpattack(3.8).lpdecay(4.1).lpsustain(0.12)
    .phaser(0.072).phaserdepth(0.65)
    .room(0.96).roomsize(10).delay(0.24).delaysync(7/8).delayfeedback(0.38)
    .gain(cosine.range(0.085,0.145).slow(16)).orbit(3),
  // stormfront — rolling thunder behind the rain on the glass
  stack(s("pink*2").adsr("0.68:1.6:0.76:3.2").hpf(410)
      .bpf(perlin.range(850,3200).slow(8)).bpq(0.48)
      .pan(sine.range(0.16,0.84).slow(12)).gain(sine.range(0.19,0.31).slow(8)),
    s("white*32").degradeBy(0.42).adsr("0.003:0.052:0:0.12")
      .bpf(rand.range(2800,9800)).bpq(3.6)
      .pan(rand.range(0.03,0.97)).gain(rand.range(0.025,0.085)),
    s("<~ [~ brown@3] ~ ~ ~ [~@2 brown@5 ~] ~ ~>").slow(2)
      .adsr("0.38:2.8:0.22:5.8").hpf(42).lpf(145).lpq(2.2)
      .lpenv(1.8).lpattack(0.19).lpdecay(2.9).lpsustain(0)
      .pan(cosine.range(0.24,0.76).slow(16)).gain(0.38))
    .room(0.68).roomsize(8).delay(0.075).delaysync(3/16).delayfeedback(0.22).orbit(4),
  // nightfall — a breathy analog lament from a distant rooftop
  note("<[~@3 c#5@5] [b4@3 a4@5] [g#4@5 ~@3] ~ [~@5 e5@3] [c#5@6 b4@2] [a4@3 f#4@5] ~>").slow(2)
    .s("pulse").pw(0.38).pwrate(0.32).pwsweep(0.13)
    .noise(0.065).penv(-1.6).pattack(0.08).pdecay(0.62)
    .vib(4.6).vibmod(sine.range(0.09,0.29).slow(8))
    .adsr("0.46:1.7:0.48:4.8")
    .hpf(280).lpf(sine.range(950,2100).slow(16)).lpq(2.8)
    .lpenv(1.25).lpattack(0.52).lpdecay(1.8).lpsustain(0.12)
    .pan(cosine.range(0.38,0.64).slow(16))
    .room(0.94).roomsize(10).delay(0.34).delaysync(5/8).delayfeedback(0.46)
    .gain(sine.range(0.14,0.22).slow(12)).orbit(6),
  // reflections — glass droplets ringing across the rooftops
  note("<[~@5 c#6 ~@2] [~@2 a5 ~@4 e6] [~@4 g#5@2 ~@2] ~ [~@3 b5 ~@3 f#6] [e6 ~@5 c#6 ~] [~@5 a5 ~ e5] [~@2 f#5@2 ~@4]>").slow(2)
    .s("sine").fm(sine.range(1.4,3.8).slow(12)).fmh(3.01)
    .fmdecay(0.24).fmsustain(0.035)
    .adsr("0.028:0.86:0.025:3.8")
    .hpf(580).lpf(sine.range(2100,4900).slow(16)).lpq(1.4)
    .pan(rand.range(0.12,0.88))
    .room(0.94).roomsize(10).delay(0.46).delaysync(3/8).delayfeedback(0.58)
    .gain(sine.range(0.16,0.26).slow(12)).orbit(7)
)

// version 47, cycle 616 for 40: Let the harbor horns swell into a monumental, slowly falling brass chord behind the rain.
const v47 = stack(
  // skyline — vast analog brass chords descending through the rain
  note("<[f#2,c#3,a3] ~ [e2,b2,g#3] ~ [d2,a2,f#3] ~ [c#2,g#2,e3] ~>").slow(2)
    .s("supersaw").unison(7).detune(0.31).spread(0.92)
    .penv(-2.8).pattack(0.34).pdecay(2.8)
    .vib(2.4).vibmod(0.11).noise(0.035)
    .adsr("1.65:3.8:0.42:6.8")
    .hpf(68).lpf(sine.range(240,620).slow(16)).lpq(2.6)
    .lpenv(3.4).lpattack(1.72).lpdecay(3.2).lpsustain(0.08)
    .pan(cosine.range(0.4,0.6).slow(16))
    .room(0.97).roomsize(10).delay(0.26).delaysync(7/8).delayfeedback(0.38)
    .gain(sine.range(0.125,0.185).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — silver synth strings blooming through the rain
  note("<[a3,c#4,e4,g#4] [a3,c#4,e4,f#4] [b3,c#4,e4,f#4] [g#3,b3,c#4,e4]>").slow(4)
    .s("supersaw").unison(7).detune(0.42).spread(0.98)
    .penv(-0.65).pattack(0.18).pdecay(3.2).vib(3.1).vibmod(0.12)
    .adsr("3.6:4.2:0.48:8.6")
    .hpf(210).lpf(sine.range(480,1550).slow(16)).lpq(2.1)
    .lpenv(1.6).lpattack(3.8).lpdecay(4.1).lpsustain(0.12)
    .phaser(0.072).phaserdepth(0.65)
    .room(0.96).roomsize(10).delay(0.24).delaysync(7/8).delayfeedback(0.38)
    .gain(cosine.range(0.085,0.145).slow(16)).orbit(3),
  // stormfront — rolling thunder behind the rain on the glass
  stack(s("pink*2").adsr("0.68:1.6:0.76:3.2").hpf(410)
      .bpf(perlin.range(850,3200).slow(8)).bpq(0.48)
      .pan(sine.range(0.16,0.84).slow(12)).gain(sine.range(0.19,0.31).slow(8)),
    s("white*32").degradeBy(0.42).adsr("0.003:0.052:0:0.12")
      .bpf(rand.range(2800,9800)).bpq(3.6)
      .pan(rand.range(0.03,0.97)).gain(rand.range(0.025,0.085)),
    s("<~ [~ brown@3] ~ ~ ~ [~@2 brown@5 ~] ~ ~>").slow(2)
      .adsr("0.38:2.8:0.22:5.8").hpf(42).lpf(145).lpq(2.2)
      .lpenv(1.8).lpattack(0.19).lpdecay(2.9).lpsustain(0)
      .pan(cosine.range(0.24,0.76).slow(16)).gain(0.38))
    .room(0.68).roomsize(8).delay(0.075).delaysync(3/16).delayfeedback(0.22).orbit(4),
  // nightfall — a breathy analog lament from a distant rooftop
  note("<[~@3 c#5@5] [b4@3 a4@5] [g#4@5 ~@3] ~ [~@5 e5@3] [c#5@6 b4@2] [a4@3 f#4@5] ~>").slow(2)
    .s("pulse").pw(0.38).pwrate(0.32).pwsweep(0.13)
    .noise(0.065).penv(-1.6).pattack(0.08).pdecay(0.62)
    .vib(4.6).vibmod(sine.range(0.09,0.29).slow(8))
    .adsr("0.46:1.7:0.48:4.8")
    .hpf(280).lpf(sine.range(950,2100).slow(16)).lpq(2.8)
    .lpenv(1.25).lpattack(0.52).lpdecay(1.8).lpsustain(0.12)
    .pan(cosine.range(0.38,0.64).slow(16))
    .room(0.94).roomsize(10).delay(0.34).delaysync(5/8).delayfeedback(0.46)
    .gain(sine.range(0.14,0.22).slow(12)).orbit(6),
  // reflections — glass droplets ringing across the rooftops
  note("<[~@5 c#6 ~@2] [~@2 a5 ~@4 e6] [~@4 g#5@2 ~@2] ~ [~@3 b5 ~@3 f#6] [e6 ~@5 c#6 ~] [~@5 a5 ~ e5] [~@2 f#5@2 ~@4]>").slow(2)
    .s("sine").fm(sine.range(1.4,3.8).slow(12)).fmh(3.01)
    .fmdecay(0.24).fmsustain(0.035)
    .adsr("0.028:0.86:0.025:3.8")
    .hpf(580).lpf(sine.range(2100,4900).slow(16)).lpq(1.4)
    .pan(rand.range(0.12,0.88))
    .room(0.94).roomsize(10).delay(0.46).delaysync(3/8).delayfeedback(0.58)
    .gain(sine.range(0.16,0.26).slow(12)).orbit(7)
)

// version 48, cycle 656 for 40: Let the rooftop lament fade into a distant, wordless choir drifting through the neon rain.
const v48 = stack(
  // skyline — vast analog brass chords descending through the rain
  note("<[f#2,c#3,a3] ~ [e2,b2,g#3] ~ [d2,a2,f#3] ~ [c#2,g#2,e3] ~>").slow(2)
    .s("supersaw").unison(7).detune(0.31).spread(0.92)
    .penv(-2.8).pattack(0.34).pdecay(2.8)
    .vib(2.4).vibmod(0.11).noise(0.035)
    .adsr("1.65:3.8:0.42:6.8")
    .hpf(68).lpf(sine.range(240,620).slow(16)).lpq(2.6)
    .lpenv(3.4).lpattack(1.72).lpdecay(3.2).lpsustain(0.08)
    .pan(cosine.range(0.4,0.6).slow(16))
    .room(0.97).roomsize(10).delay(0.26).delaysync(7/8).delayfeedback(0.38)
    .gain(sine.range(0.125,0.185).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — silver synth strings blooming through the rain
  note("<[a3,c#4,e4,g#4] [a3,c#4,e4,f#4] [b3,c#4,e4,f#4] [g#3,b3,c#4,e4]>").slow(4)
    .s("supersaw").unison(7).detune(0.42).spread(0.98)
    .penv(-0.65).pattack(0.18).pdecay(3.2).vib(3.1).vibmod(0.12)
    .adsr("3.6:4.2:0.48:8.6")
    .hpf(210).lpf(sine.range(480,1550).slow(16)).lpq(2.1)
    .lpenv(1.6).lpattack(3.8).lpdecay(4.1).lpsustain(0.12)
    .phaser(0.072).phaserdepth(0.65)
    .room(0.96).roomsize(10).delay(0.24).delaysync(7/8).delayfeedback(0.38)
    .gain(cosine.range(0.085,0.145).slow(16)).orbit(3),
  // stormfront — rolling thunder behind the rain on the glass
  stack(s("pink*2").adsr("0.68:1.6:0.76:3.2").hpf(410)
      .bpf(perlin.range(850,3200).slow(8)).bpq(0.48)
      .pan(sine.range(0.16,0.84).slow(12)).gain(sine.range(0.19,0.31).slow(8)),
    s("white*32").degradeBy(0.42).adsr("0.003:0.052:0:0.12")
      .bpf(rand.range(2800,9800)).bpq(3.6)
      .pan(rand.range(0.03,0.97)).gain(rand.range(0.025,0.085)),
    s("<~ [~ brown@3] ~ ~ ~ [~@2 brown@5 ~] ~ ~>").slow(2)
      .adsr("0.38:2.8:0.22:5.8").hpf(42).lpf(145).lpq(2.2)
      .lpenv(1.8).lpattack(0.19).lpdecay(2.9).lpsustain(0)
      .pan(cosine.range(0.24,0.76).slow(16)).gain(0.38))
    .room(0.68).roomsize(8).delay(0.075).delaysync(3/16).delayfeedback(0.22).orbit(4),
  // ghosts — distant voices drifting between the towers
  note("<~ [c#4,g#4] [b3,e4] ~ [a3,e4] [g#3,c#4] [f#3,b3] ~>").slow(2)
    .s("gm_choir_aahs").vib(3.2).vibmod(0.16)
    .penv(-0.48).pattack(0.32).pdecay(2.6)
    .adsr("2.1:3.4:0.52:6.4")
    .hpf(240).lpf(sine.range(820,1850).slow(16)).lpq(1.6)
    .lpenv(0.85).lpattack(2.3).lpdecay(3.6).lpsustain(0.16)
    .pan(cosine.range(0.26,0.74).slow(16))
    .room(0.98).roomsize(10).delay(0.28).delaysync(7/8).delayfeedback(0.42)
    .gain(sine.range(0.17,0.26).slow(12)).orbit(6),
  // reflections — glass droplets ringing across the rooftops
  note("<[~@5 c#6 ~@2] [~@2 a5 ~@4 e6] [~@4 g#5@2 ~@2] ~ [~@3 b5 ~@3 f#6] [e6 ~@5 c#6 ~] [~@5 a5 ~ e5] [~@2 f#5@2 ~@4]>").slow(2)
    .s("sine").fm(sine.range(1.4,3.8).slow(12)).fmh(3.01)
    .fmdecay(0.24).fmsustain(0.035)
    .adsr("0.028:0.86:0.025:3.8")
    .hpf(580).lpf(sine.range(2100,4900).slow(16)).lpq(1.4)
    .pan(rand.range(0.12,0.88))
    .room(0.94).roomsize(10).delay(0.46).delaysync(3/8).delayfeedback(0.58)
    .gain(sine.range(0.16,0.26).slow(12)).orbit(7)
)

// version 49, cycle 696 for 40: Let the glass droplets melt into a lonely, pitch-bending electric piano phrase echoing through the rain.
const v49 = stack(
  // skyline — vast analog brass chords descending through the rain
  note("<[f#2,c#3,a3] ~ [e2,b2,g#3] ~ [d2,a2,f#3] ~ [c#2,g#2,e3] ~>").slow(2)
    .s("supersaw").unison(7).detune(0.31).spread(0.92)
    .penv(-2.8).pattack(0.34).pdecay(2.8)
    .vib(2.4).vibmod(0.11).noise(0.035)
    .adsr("1.65:3.8:0.42:6.8")
    .hpf(68).lpf(sine.range(240,620).slow(16)).lpq(2.6)
    .lpenv(3.4).lpattack(1.72).lpdecay(3.2).lpsustain(0.08)
    .pan(cosine.range(0.4,0.6).slow(16))
    .room(0.97).roomsize(10).delay(0.26).delaysync(7/8).delayfeedback(0.38)
    .gain(sine.range(0.125,0.185).slow(16)).orbit(5),
  // reactor — deep F# pedal with a slowly shifting undertone
  note("<f#1 f#1 d2 c#2 f#1 f#1 e2 c#2>").slow(2)
    .s("triangle").fm(sine.range(0.48,1.65).slow(16)).fmh(1)
    .fmdecay(2.6).fmsustain(0.24)
    .adsr("1.15:2.4:0.72:2.6")
    .lpf(sine.range(85,190).slow(16)).lpq(1.35)
    .lpenv(0.85).lpattack(1.8).lpdecay(2.1).lpsustain(0.15)
    .gain(sine.range(0.38,0.49).slow(12)).orbit(2),
  // horizon — silver synth strings blooming through the rain
  note("<[a3,c#4,e4,g#4] [a3,c#4,e4,f#4] [b3,c#4,e4,f#4] [g#3,b3,c#4,e4]>").slow(4)
    .s("supersaw").unison(7).detune(0.42).spread(0.98)
    .penv(-0.65).pattack(0.18).pdecay(3.2).vib(3.1).vibmod(0.12)
    .adsr("3.6:4.2:0.48:8.6")
    .hpf(210).lpf(sine.range(480,1550).slow(16)).lpq(2.1)
    .lpenv(1.6).lpattack(3.8).lpdecay(4.1).lpsustain(0.12)
    .phaser(0.072).phaserdepth(0.65)
    .room(0.96).roomsize(10).delay(0.24).delaysync(7/8).delayfeedback(0.38)
    .gain(cosine.range(0.085,0.145).slow(16)).orbit(3),
  // stormfront — rolling thunder behind the rain on the glass
  stack(s("pink*2").adsr("0.68:1.6:0.76:3.2").hpf(410)
      .bpf(perlin.range(850,3200).slow(8)).bpq(0.48)
      .pan(sine.range(0.16,0.84).slow(12)).gain(sine.range(0.19,0.31).slow(8)),
    s("white*32").degradeBy(0.42).adsr("0.003:0.052:0:0.12")
      .bpf(rand.range(2800,9800)).bpq(3.6)
      .pan(rand.range(0.03,0.97)).gain(rand.range(0.025,0.085)),
    s("<~ [~ brown@3] ~ ~ ~ [~@2 brown@5 ~] ~ ~>").slow(2)
      .adsr("0.38:2.8:0.22:5.8").hpf(42).lpf(145).lpq(2.2)
      .lpenv(1.8).lpattack(0.19).lpdecay(2.9).lpsustain(0)
      .pan(cosine.range(0.24,0.76).slow(16)).gain(0.38))
    .room(0.68).roomsize(8).delay(0.075).delaysync(3/16).delayfeedback(0.22).orbit(4),
  // ghosts — distant voices drifting between the towers
  note("<~ [c#4,g#4] [b3,e4] ~ [a3,e4] [g#3,c#4] [f#3,b3] ~>").slow(2)
    .s("gm_choir_aahs").vib(3.2).vibmod(0.16)
    .penv(-0.48).pattack(0.32).pdecay(2.6)
    .adsr("2.1:3.4:0.52:6.4")
    .hpf(240).lpf(sine.range(820,1850).slow(16)).lpq(1.6)
    .lpenv(0.85).lpattack(2.3).lpdecay(3.6).lpsustain(0.16)
    .pan(cosine.range(0.26,0.74).slow(16))
    .room(0.98).roomsize(10).delay(0.28).delaysync(7/8).delayfeedback(0.42)
    .gain(sine.range(0.17,0.26).slow(12)).orbit(6),
  // neon — solitary electric piano echoing down flooded streets
  note("<[~@3 c#5@2 a4@3] [~@5 g#4@3] [~@2 e5@3 c#5@3] ~ [~@4 b4@2 a4@2] [g#4@3 ~@3 e4@2] [~@3 f#4@5] ~>").slow(2)
    .s("gm_epiano1").vib(2.8).vibmod(0.09)
    .penv(-0.38).pattack(0.08).pdecay(0.65)
    .adsr("0.065:1.8:0.12:4.6")
    .hpf(220).lpf(sine.range(1150,2850).slow(16)).lpq(1.5)
    .lpenv(0.9).lpattack(0.04).lpdecay(0.85).lpsustain(0)
    .pan(sine.range(0.28,0.72).slow(12))
    .room(0.94).roomsize(10).delay(0.42).delaysync(5/8).delayfeedback(0.52)
    .gain(cosine.range(0.24,0.34).slow(16)).orbit(7)
)

// version 50, cycle 736 for 16: Turn the deep reactor pedal into a distant, wavering engine drone sweeping beneath the rain.
const v50 = stack(
  // skyline — vast analog brass chords descending through the rain
  note("<[f#2,c#3,a3] ~ [e2,b2,g#3] ~ [d2,a2,f#3] ~ [c#2,g#2,e3] ~>").slow(2)
    .s("supersaw").unison(7).detune(0.31).spread(0.92)
    .penv(-2.8).pattack(0.34).pdecay(2.8)
    .vib(2.4).vibmod(0.11).noise(0.035)
    .adsr("1.65:3.8:0.42:6.8")
    .hpf(68).lpf(sine.range(240,620).slow(16)).lpq(2.6)
    .lpenv(3.4).lpattack(1.72).lpdecay(3.2).lpsustain(0.08)
    .pan(cosine.range(0.4,0.6).slow(16))
    .room(0.97).roomsize(10).delay(0.26).delaysync(7/8).delayfeedback(0.38)
    .gain(sine.range(0.125,0.185).slow(16)).orbit(5),
  // undercity — low turbine swells passing beneath the flooded streets
  note("<f#1 f#1 e1 e1 d2 d2 c#2 c#2>").slow(2)
    .s("sawtooth").detune(0.18).noise(0.045)
    .penv(-1.4).pattack(0.65).pdecay(3.4)
    .vib(0.38).vibmod(0.14)
    .adsr("1.85:3.2:0.58:3.8")
    .hpf(28).lpf(cosine.range(72,165).slow(16)).lpq(2.4)
    .lpenv(1.65).lpattack(2.4).lpdecay(2.8).lpsustain(0.12)
    .phaser(0.09).phaserdepth(0.42)
    .room(0.34).roomsize(8)
    .gain(sine.range(0.24,0.36).slow(12)).orbit(2),
  // horizon — silver synth strings blooming through the rain
  note("<[a3,c#4,e4,g#4] [a3,c#4,e4,f#4] [b3,c#4,e4,f#4] [g#3,b3,c#4,e4]>").slow(4)
    .s("supersaw").unison(7).detune(0.42).spread(0.98)
    .penv(-0.65).pattack(0.18).pdecay(3.2).vib(3.1).vibmod(0.12)
    .adsr("3.6:4.2:0.48:8.6")
    .hpf(210).lpf(sine.range(480,1550).slow(16)).lpq(2.1)
    .lpenv(1.6).lpattack(3.8).lpdecay(4.1).lpsustain(0.12)
    .phaser(0.072).phaserdepth(0.65)
    .room(0.96).roomsize(10).delay(0.24).delaysync(7/8).delayfeedback(0.38)
    .gain(cosine.range(0.085,0.145).slow(16)).orbit(3),
  // stormfront — rolling thunder behind the rain on the glass
  stack(s("pink*2").adsr("0.68:1.6:0.76:3.2").hpf(410)
      .bpf(perlin.range(850,3200).slow(8)).bpq(0.48)
      .pan(sine.range(0.16,0.84).slow(12)).gain(sine.range(0.19,0.31).slow(8)),
    s("white*32").degradeBy(0.42).adsr("0.003:0.052:0:0.12")
      .bpf(rand.range(2800,9800)).bpq(3.6)
      .pan(rand.range(0.03,0.97)).gain(rand.range(0.025,0.085)),
    s("<~ [~ brown@3] ~ ~ ~ [~@2 brown@5 ~] ~ ~>").slow(2)
      .adsr("0.38:2.8:0.22:5.8").hpf(42).lpf(145).lpq(2.2)
      .lpenv(1.8).lpattack(0.19).lpdecay(2.9).lpsustain(0)
      .pan(cosine.range(0.24,0.76).slow(16)).gain(0.38))
    .room(0.68).roomsize(8).delay(0.075).delaysync(3/16).delayfeedback(0.22).orbit(4),
  // ghosts — distant voices drifting between the towers
  note("<~ [c#4,g#4] [b3,e4] ~ [a3,e4] [g#3,c#4] [f#3,b3] ~>").slow(2)
    .s("gm_choir_aahs").vib(3.2).vibmod(0.16)
    .penv(-0.48).pattack(0.32).pdecay(2.6)
    .adsr("2.1:3.4:0.52:6.4")
    .hpf(240).lpf(sine.range(820,1850).slow(16)).lpq(1.6)
    .lpenv(0.85).lpattack(2.3).lpdecay(3.6).lpsustain(0.16)
    .pan(cosine.range(0.26,0.74).slow(16))
    .room(0.98).roomsize(10).delay(0.28).delaysync(7/8).delayfeedback(0.42)
    .gain(sine.range(0.17,0.26).slow(12)).orbit(6),
  // neon — solitary electric piano echoing down flooded streets
  note("<[~@3 c#5@2 a4@3] [~@5 g#4@3] [~@2 e5@3 c#5@3] ~ [~@4 b4@2 a4@2] [g#4@3 ~@3 e4@2] [~@3 f#4@5] ~>").slow(2)
    .s("gm_epiano1").vib(2.8).vibmod(0.09)
    .penv(-0.38).pattack(0.08).pdecay(0.65)
    .adsr("0.065:1.8:0.12:4.6")
    .hpf(220).lpf(sine.range(1150,2850).slow(16)).lpq(1.5)
    .lpenv(0.9).lpattack(0.04).lpdecay(0.85).lpsustain(0)
    .pan(sine.range(0.28,0.72).slow(12))
    .room(0.94).roomsize(10).delay(0.42).delaysync(5/8).delayfeedback(0.52)
    .gain(cosine.range(0.24,0.34).slow(16)).orbit(7)
)

arrange(
  [12, v16.early(140)],
  [8, v17.early(152)],
  [12, v18.early(160)],
  [8, v19.early(172)],
  [16, v20.early(180)],
  [8, v21.early(196)],
  [8, v22.early(204)],
  [8, v23.early(212)],
  [16, v24.early(220)],
  [8, v25.early(236)],
  [8, v26.early(244)],
  [8, v27.early(252)],
  [16, v28.early(260)],
  [8, v29.early(276)],
  [8, v30.early(284)],
  [16, v31.early(292)],
  [8, v32.early(308)],
  [16, v33.early(316)],
  [16, v34.early(332)],
  [16, v35.early(348)],
  [12, v36.early(364)],
  [24, v37.early(376)],
  [24, v38.early(400)],
  [40, v39.early(424)],
  [40, v40.early(464)],
  [40, v41.early(504)],
  [40, v42.early(544)],
  [40, v43.early(584)],
  [60, v44.early(624)],
  [32, v45.early(684)],
  [40, v46.early(716)],
  [40, v47.early(756)],
  [40, v48.early(796)],
  [40, v49.early(836)],
  [16, v50.early(876)],
)
