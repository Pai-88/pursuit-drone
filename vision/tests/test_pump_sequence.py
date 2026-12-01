"""The aircraft accepts only strictly newer sequence numbers (firmware/src/companion/main_companion.cpp). The pump
must never emit a number the aircraft has already passed, whatever the vision side does: a stall followed by a
resume must not blind the aircraft."""
from pursuit.link import CommandPump
from pursuit.protocol import FLAG_ALT_HOLD, FLAG_ARMED, FLAG_FAILSAFE, Command, is_newer


class _Link:
    enabled = True

    def send(self, c):
        pass


def _aircraft():
    state = {"last": None}

    def rx(c):
        if state["last"] is None or is_newer(c.seq, state["last"]):
            state["last"] = c.seq
            return True
        return False
    return rx


def test_fresh_commands_accepted_immediately_after_a_vision_stall():
    pump, rx = CommandPump(_Link(), 30.0), _aircraft()
    for s in range(1, 11):
        pump.submit(Command(seq=s, flags=FLAG_ARMED | FLAG_ALT_HOLD))
        assert rx(pump._next_packet())
    pump._cmd_at -= 1.0                                   # vision stalls 1 s: the pump substitutes failsafes
    for _ in range(30):
        p = pump._next_packet()
        assert p.flags & FLAG_FAILSAFE and rx(p)
    pump.submit(Command(seq=11, flags=FLAG_ARMED | FLAG_ALT_HOLD, pitch=3.0))   # vision resumes, its own low seq
    p = pump._next_packet()
    assert rx(p), "first fresh command after the stall was rejected"
    assert not (p.flags & FLAG_FAILSAFE) and p.pitch == 3.0


def test_every_emitted_packet_is_strictly_newer():
    pump, rx = CommandPump(_Link(), 30.0), _aircraft()
    pump.submit(Command(seq=500, flags=FLAG_ARMED | FLAG_ALT_HOLD))
    for i in range(200):
        if i % 7 == 0:
            pump.submit(Command(seq=i, flags=FLAG_ARMED | FLAG_ALT_HOLD))   # vision seq jumps around
        if i % 50 == 25:
            pump._cmd_at -= 1.0
        assert rx(pump._next_packet())
