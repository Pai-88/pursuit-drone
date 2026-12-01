* rev_e_esc_pwm.inc with tedge left to the deck; written by rev_e_c11_gen.py
* PURSUIT-1 carrier, release e study, item 4: copy of ../../net/esc_pwm.inc with the ESC return on the Matrix ground (node mgnd)
* (design calculation, nothing built or measured)
* ------------------------------------------------------------------------------------------------
* Each motor draws its phase current from the pads while its high-side switch is on and nothing while the phase
* current freewheels in the low side, so the battery side sees a pulse train at the PWM frequency. Motor k draws
*   iph(t) x p_k(t),   p_k = 0.5 (1 + tanh((D(t) - tri_k(t)) / wsw)),   iph = iav(t) / (4 D(t))
* where tri_k is a 0 to 1 triangle carrier at the PWM frequency (pulses centred in each period), iav the four
* motors' average current and D the PWM duty. wsw sets a 10 to 90 % switching edge of about tedge on both edges.
* For the first tsoft the pulse part fades in from the average, so the operating point the transient starts from
* carries the average current (the cell's slow RC then starts charged as in a steady hover).
*
* Values (tag: spec = published, calc = arithmetic here, est = assumed here)
*   fpwm   96 kHz   Bluejay build named A_X_5_96KHz on the Matrix 1S 5IN1 II listing (spec, heat.md [BG]);
*                   the 4IN1 is taken to run the same build (est); 48 and 24 kHz are the sensitivity cases
*   dh     0.45     duty at hover (est)
*   db     0.70     duty at the 70 % motor output limit (est: Betaflight's limit scales the command, and the
*                   ESC's duty follows the command)
*   ih     A        four-motor average at hover: the 32.2 W hover (sim, FRONTIER section 4) less the 5 V
*                   regulator's input power, at the pad voltage of the case; each deck sets it
*   ib     24 A     four-motor average at the 70 % output limit (est, ELE-09 from the vendor table)
*   tedge  30 ns    switching edge (est; heat.md uses 25 ns)
*   stg    0 or 1   0: the four PWM periods in phase (worst case); 1: a quarter period apart at the start
*   fk1 to fk3      PWM frequency of motors 1 to 3 as a multiple of fpwm (1: all locked together). Each motor's
*                   ESC runs its own clock, so in flight the four phases drift through every alignment; the
*                   drifting case sets 1.007, 0.993 and 1.013 (est), which beat at 0.7 to 1.2 kHz
*   tstep, tramp, tlen: the throttle step starts at tstep, ramps over tramp (est 1 ms) and lasts tlen
* ------------------------------------------------------------------------------------------------
* Each deck defines fpwm, stg, fk1, fk2, fk3, dh, db, ih, ib, tstep, tramp and tlen before this file; the rest
* are fixed here.
.param tsoft=100u
.param wsw={tedge*fpwm/1.1}

Vdty   dty   0   PWL(0 {dh} {tstep} {dh} {tstep+tramp} {db} {tstep+tlen} {db} {tstep+tlen+tramp} {dh})
Viav   iav   0   PWL(0 {ih} {tstep} {ih} {tstep+tramp} {ib} {tstep+tlen} {ib} {tstep+tlen+tramp} {ih})
* triangle carriers, 0 at the middle of each motor's on-time; written as functions of time rather than PULSE
* sources, so that four clocks at different frequencies give the simulators no breakpoints femtoseconds apart
Btri0  sw0   0   V = 1 - abs(2*(time*fpwm - floor(time*fpwm)) - 1)
Btri1  sw1   0   V = 1 - abs(2*(time*fpwm*fk1 - stg/4 - floor(time*fpwm*fk1 - stg/4)) - 1)
Btri2  sw2   0   V = 1 - abs(2*(time*fpwm*fk2 - stg/2 - floor(time*fpwm*fk2 - stg/2)) - 1)
Btri3  sw3   0   V = 1 - abs(2*(time*fpwm*fk3 - 3*stg/4 - floor(time*fpwm*fk3 - 3*stg/4)) - 1)
* the ESC's draw from the pads (A)
Besc   pad   mgnd I = V(iav)*(1 - min(1, time/tsoft)) + min(1, time/tsoft)*V(iav)/(4*V(dty))*( 0.5*(1 + tanh((V(dty) - V(sw0))/wsw)) + 0.5*(1 + tanh((V(dty) - V(sw1))/wsw)) + 0.5*(1 + tanh((V(dty) - V(sw2))/wsw)) + 0.5*(1 + tanh((V(dty) - V(sw3))/wsw)) )
