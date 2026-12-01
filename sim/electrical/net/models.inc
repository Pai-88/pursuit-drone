* PURSUIT-1 onboard build: diode models shared by the LTspice and ngspice decks (design calculation, nothing built)
* ------------------------------------------------------------------------------------------------
* The same three fits as sim/electrical/q3_xiao_supply.cir, sources there:
*   D1N5817_LIB   LTspice standard.dio (Analog Devices), entry 1N5817, mfg onsemi
*   D1N5817_MAX   the library model with Is lowered so that vF meets the onsemi 1N5817/D maxima
*                 (0.321 V at 0.1 A against 0.32 V; 0.449 V at 1 A against 0.45 V)
*   DLMBR4010_MAX datasheet fit to the four LRC LMBR4010BST5G maximum points at 25 C
*                 (0.388, 0.498, 0.539, 0.598 V at 0.1, 0.5, 0.7, 1 A); D2 inside the XIAO, VBUS to VIN
* ------------------------------------------------------------------------------------------------
.model D1N5817_LIB   D(Is=31.7u Rs=.051 N=1.373 Cjo=190p M=.3 Eg=.69 Xti=2)
.model D1N5817_MAX   D(Is=13.6u Rs=.051 N=1.373 Cjo=190p M=.3 Eg=.69 Xti=2)
.model DLMBR4010_MAX D(Is=0.195u Rs=.161 N=1.10 Eg=.69 Xti=2 Tnom=25)
