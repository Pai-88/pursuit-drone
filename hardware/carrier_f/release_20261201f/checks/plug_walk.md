# Plug walk: every lead in every socket

Design check from the pin tables. Nothing is built. The range sensor is soldered, so it has no plug.

| Lead | Socket | State | Result |
|---|---|---|---|
| MaixCAM | J6 | its own socket | safe |
| MaixCAM | J6 | its own socket, MaixCAM on USB | safe |
| MaixCAM | J5 | wrong socket | safe |
| MaixCAM | J5 | wrong socket, MaixCAM on USB | RISK: pin 2: live MaixCAM 5 V joined to 5V_FLOW with no diode |
| MaixCAM | J3 | wrong socket | safe |
| MaixCAM | J3 | wrong socket, MaixCAM on USB | safe |
| MaixCAM | J3 | wrong socket, JP2 closed | safe |
| MaixCAM | J3 | wrong socket, JP2 closed, MaixCAM on USB | RISK: pin 2: live MaixCAM 5 V joined to 5V_IN with no diode |
| Flow sensor | J6 | wrong socket | safe |
| Flow sensor | J5 | its own socket | safe |
| Flow sensor | J3 | wrong socket | safe |
| Flow sensor | J3 | wrong socket, JP2 closed | safe |
| Matrix UART | J6 | wrong socket | safe |
| Matrix UART | J5 | wrong socket | safe |
| Matrix UART | J3 | its own socket | safe |
| Matrix UART | J3 | its own socket, JP2 closed | safe |

16 insertions, 0 unsafe, 2 that join two 5 V sources.
