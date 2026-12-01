# Stand r1 arithmetic. python3 calc.py > calc_out.txt . Inputs tagged beside each line; nothing measured.
import math
rho, g, R, D = 1.2, 9.80665, 0.0254, 0.0508; A = math.pi * R * R; T = 0.315           # 32.1 g (calc)
print('## air')
vi = math.sqrt(T / (2 * rho * A)); Q = A * vi                                            # open rotor, momentum theory
print(f'induced {vi:.2f} m/s, flow {Q*1e3:.1f} L/s, far wake open {2*vi:.1f} m/s')
for H in (0.1264, 0.1494):
    v = Q / (4 * math.pi * (2 * H) ** 2); print(f'wall at {H*1000:.0f} mm ({H/D:.2f} D): image velocity at disk {v:.3f} m/s = {100*v/vi:.2f} % of induced')
H = 0.1494; s = 0.0; n = 4000                                                            # suction on a 100 mm radius pan, sink + image: v_r = 2 Q r/(4 pi (r^2+H^2)^1.5)
for k in range(n):
    r = 0.1 * (k + .5) / n; vr = 2 * Q * r / (4 * math.pi * (r * r + H * H) ** 1.5); s += 0.5 * rho * vr * vr * 2 * math.pi * r * 0.1 / n
print(f'suction on a 200 mm pan {s/g*1e3:.4f} gf')
print('## braking'); J = 1.26e-7; Iw = 2.92; Rs = 0.068 + 0.025; w = 36940 * math.pi / 30   # pid_tuning (est); motor_op median (sim); 68 mOhm (spec) + 25 (est)
print(f'rotor energy at 36,940 rpm {0.5*J*w*w:.2f} J (0.64 to 1.20 over the J band, est)')
for C in (1000e-6, 1320e-6): print(f'{C*1e6:.0f} uF takes {0.5*C*(5.5**2-3.7**2)*1e3:.1f} mJ from 3.7 to 5.5 V: {0.5*C*(5.5**2-3.7**2)/(0.5*J*w*w)*100:.1f} % of it')
P = T / g * 1000 / 4.2 * 0.75; print(f'shaft power {P:.1f} W (est): slowing faster than {P/(J*w):.0f} rad/s2 = {P/(J*w)*30/math.pi:.0f} rpm/s returns power')
for us in (25, 50, 100, 200):
    dv = us / 1000 * 3.7; print(f'slider down {us} us: duty voltage falls {dv:.3f} V, winding current step {dv/Rs:.2f} A (from about {Iw} A at hover): {"stays positive" if dv/Rs < Iw else "REVERSES"}')
print(f'full reverse 6 A into 1000 uF with a supply that cannot sink: {6/1000e-6/1000:.1f} V per ms')
print('## uncertainty, k = 2 (standard uncertainties in brackets, est)')
q = lambda *x: math.sqrt(sum(v * v for v in x))
uT = q(0.05, 0.10, 0.10, 0.03) ; print(f'thrust: scale cal 0.05, zero drift and cable tug 0.10, reading over 5 s 0.10, suction and pad 0.03 -> {2*uT:.2f} g on 32.1 = {200*uT/32.1:.1f} %')
uV = q(0.005 * 3.4 / math.sqrt(3), 0.003 / math.sqrt(3)) ; print(f'pad volts: meter 0.5 % + 3 counts of 1 mV (rectangular) -> {2*uV*1000:.0f} mV')
uI = q(0.01 / math.sqrt(3), 0.005 / math.sqrt(3), 0.1 / 30 / math.sqrt(3)); print(f'current: shunt 1 % (rectangular), meter 0.5 % + 0.1 mV on 30 mV -> {200*uI:.1f} %; with the DC check of the shunt against a known current 0.5 % -> {200*q(0.005/2,0.005/math.sqrt(3),0.1/30/math.sqrt(3)):.1f} %')
f = 0.80; nT = 0.55                                                                       # f ~ T^0.55 (est, from V = rpm/Kv + I R)
uf = q(f * nT * uT / 32.1, f * uV / 3.4, 0.0025, 0.004)
print(f'throttle fraction f at 0.80: thrust {f*nT*uT/32.1:.4f}, volts {f*uV/3.4:.4f}, interpolation between 25 us rows 0.0025, repeat 0.004 -> U = {2*uf:.3f}')
print(f'g/W at 4.2: U = {4.2*2*q(uT/32.1, uI, uV/3.4, 0.005):.2f} g/W (power repeat 0.5 %)')
uR = q(0.01 / math.sqrt(3), 0.0035 / math.sqrt(3) , 0.1 / 68 / math.sqrt(3)); print(f'winding R at 1 A four-wire, 68 mV: {200*uR:.1f} %')
print('## ESC loss'); Pin = 7.7
for gain in (0.03, 0.01): print(f'board input 7.7 W (U {2*Pin*q(uI,uV/3.4):.2f} W) less 3 x one-phase power with {gain*100:.0f} % scope gain each channel, 1 % shunt, 1.5 % phase symmetry: U = {2*q(Pin*q(uI,uV/3.4), Pin*q(gain/math.sqrt(3), gain/math.sqrt(3), 0.01/math.sqrt(3), 0.015/2)):.2f} W per motor, {2*q(Pin*q(uI,uV/3.4), Pin*q(gain/math.sqrt(3), gain/math.sqrt(3), 0.01/math.sqrt(3), 0.015/2))*4:.1f} W for four')
print('margin asked: 4.0 W whole-Matrix at 80 C, 25 C air, 13.4 K/W (sim, thermal_cht section 8)')
print('## shunts'); Rsh = 0.010
for I in (3, 6, 8, 12): print(f'{I} A in 10 mOhm: {I*Rsh*1e3:.0f} mV, {I*I*Rsh:.2f} W')
for a, b in ((0.030, 0.030), (0.025, 0.045)): 
    for sh in (0.0, 0.010): print(f'pack paths {a*1e3:.0f} and {b*1e3:.0f} mOhm, shunt {sh*1e3:.0f}: 6 A splits {6*(b+sh)/(a+b+2*sh):.2f} and {6*(a+sh)/(a+b+2*sh):.2f} A')
print('withdrawn step, example: 30 mOhm pack paths, meter and its leads 60 mOhm (est) in one pack: that pack carries', f'{6*0.030/(0.030+0.090):.2f} of 6 A; moving it to the other pack reads the same: sum {2*6*0.030/(0.030+0.090):.2f} A for a true 6 A')
print('## prop loss'); m = 0.25e-3; r = 0.014; print(f'one blade 0.25 g (est) at r 14 mm, 36,940 rpm: {m*r*w*w:.0f} N pull, leaves at {r*w:.0f} m/s, {0.5*m*(r*w)**2:.2f} J; tip speed {R*w:.0f} m/s')
print('## pads'); Wt = 0.154; hcg = 0.079; k = 6 * 0.83 * math.pi * 2.5 ** 2 / 4 * 1000
Iz = 0.0704 * (0.085 ** 2 + 0.045 ** 2) + (0.0247 + 0.0053 + 0.0040 + 0.0036 + 0.017) * 0.155 ** 2 + 0.0247 * 0.05 ** 2 / 2   # about the foot (est: frame as a lump at z 85, top parts at z 155)
kt = 0.5 * k * 0.032 ** 2 - Wt * g * hcg; print(f'6 pads 5 dia, 4 mm, E 0.83 MPa (est) on r 32: {k/1000:.1f} N/mm; vertical {math.sqrt(k/Wt)/2/math.pi:.0f} Hz at 154 g; rocking {math.sqrt(kt/Iz)/2/math.pi:.0f} Hz, inertia {Iz*1e6:.0f} g m2 (est)')
print(f'9 pads (pad-count repeat, 1.5 x): vertical {math.sqrt(1.5*k/Wt)/2/math.pi:.0f} Hz, rocking {math.sqrt((0.75*k*0.032**2 - Wt*g*hcg)/Iz)/2/math.pi:.0f} Hz')
print('## bleed and supply'); 
for V in (4.2, 3.7, 3.4, 3.15): print(f'{V} V: bleed {V/2.2:.2f} A, {V*V/2.2:.1f} W; supply limit for 6 A motor {6+V/2.2:.2f} A, for the 3 A first session {3+V/2.2:.2f} A; 0.5 A motor limit needs {0.5+V/2.2:.2f} A')
print(f'bleed at 5.5 V: {5.5/2.2:.2f} A; fuse carries motor plus bleed, {6+3.7/2.2:.1f} A at 3.7 V: use 10 A, 7.5 A would be over')
print(f'hover board current (28.8 - 3.6)/4/3.7 = {(28.8-3.6)/4/3.7:.2f} A at 3.70 V (sim median, SIM-03), {(28.8-3.6)/4/3.15:.2f} A at 3.15 V: a 3 A session reaches hover')
print(f'span check: 60 mV on 10 mOhm = 6 A')
print('## lead'); a = math.radians(76-62.2); r1, r2 = 6.75, 37.58; sl = 27.0
d = math.sqrt(sl * sl + r2 * r2 - 2 * sl * r2 * math.cos(a)); print(f'motor lead, bell edge to slot to Matrix corner: {sl-r1:.1f} + {d:.1f} = {sl-r1+d:.1f} mm of 50 mm (spec); to a socket 10 mm past the corner {sl-r1+d+10:.1f} mm (est)')
