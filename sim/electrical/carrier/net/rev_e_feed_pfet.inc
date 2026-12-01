* Candidate B: discrete ideal diode, all JLC Basic or Preferred parts (no feeder fee)
*   Q10  AO3401A P-MOSFET (C15127, Basic): drain on 5V_F4 (fa), source on 5V_CAM (fk), so its body diode points
*        the same way as D2. Gate from the comparator below
*   Q11  MMBT3906 (C7420354, Preferred): emitter on fa, base and collector joined (node b1)
*   Q12  MMBT3906: emitter on fk, base on b1, collector on the gate
*   R10  ra, b1 to GND: biases Q11 at (V(fa) - 0.65 V) / ra
*   R11  rb, gate to GND: pulls the gate down while Q12 is off
* When fk sits below fa (forward), Q12 carries less than Q11 and R11 pulls the gate low: the MOSFET conducts. When fk
* rises to fa or above (the MaixCAM's own USB), Q12 carries more, saturates and lifts the gate to the source: off,
* and the body diode is reverse biased. rb/ra = 4.7 lets the pair tolerate about 39 mV of VBE mismatch (calc).
* Each deck sets ra, rb and aq3 (area of Q12 against Q11: the mismatch case).
Mfp    fa    g1    fk    AO3401A_W
Q11    b1    b1    fa    Q3906
Q12    g1    b1    fk    Q3906 {aq3}
R10    b1    0     {ra}
R11    g1    0     {rb}
