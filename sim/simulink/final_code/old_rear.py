"""The 29 Nov vision reverse gate (VALID or NO_RETURN, 1.0 m) on the app maixcam_sim has just reset. vision/ is not changed."""
import maixcam_sim as S
from pursuit.protocol import ZONE_NO_RETURN, ZONE_VALID
_r = S.reset
def reset(*a):
    _r(*a); lk = S._SIM.link
    def old():
        t = lk.telemetry
        if t is None or not lk.telemetry_fresh(): return False
        return t.rear.state in (ZONE_VALID, ZONE_NO_RETURN) and t.rear.metres >= 1.0
    lk.rear_clear = old
    return True
S.reset = reset
