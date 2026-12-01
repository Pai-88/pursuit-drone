// Added 2026-11-18.
/* Which command source flies the aircraft: the laptop over Wi-Fi (v1) or the onboard vision board over UART (v2).
 * Exactly one is in control at a time; packets from the other are counted for liveness and otherwise ignored, never
 * mixed. Free of Arduino headers: host-tested in test/test_vision_link.
 *
 * Rules (arbitrate_source, a pure function):
 *   alive      a source is alive while its last CRC-valid command with a NEWER sequence number (pursuit_seq_newer,
 *              as the sequence gate judges it; a replay or an older seq is not progress) is younger than
 *              PURSUIT_LINK_TIMEOUT_MS (400 ms), the same timeout the companion uses for link loss. A restarted
 *              sender (seq from 1 again) is recognised once the source is dead: its first packet becomes the
 *              baseline, its second is progress.
 *   acquire    with no source yet, the first alive source takes control at once (UART wins a tie in the same
 *              pass). With the UART absent this is the v1 behaviour exactly: the first valid laptop packet counts.
 *   keep       a source in control keeps it while it is alive. No pre-emption, whatever the priority: two live
 *              controllers trading the aircraft mid-flight is the failure this module exists to prevent. To hand
 *              over on purpose, the current controller goes silent.
 *   switch     only when the source in control has been silent for the full link timeout (the companion is
 *              already in its link-loss HOLD, or on the ground) AND the other source has been alive without a gap
 *              for at least ARB_QUALIFY_MS (500 ms, so a source that flickers on for one packet never takes over).
 *   frozen     never during TAKEOFF, DESCEND or BLIND_LAND: a take-off ramp or a landing (committed or not)
 *              finishes under the source that started it, or under link-loss logic if that source is gone.
 *   priority   UART over Wi-Fi when choosing at acquisition. Because nothing pre-empts, priority decides only
 *              ties; the rule that keeps the onboard board in charge in v2 is that the ground station stays quiet.
 *
 * On a switch: the new source's sequence gate is reset (its next valid packet is the baseline, whatever seq the
 * gate remembered from an earlier turn in control), and the caller must call Companion::on_source_switch(), which
 * makes the new source prove its own operator un-arm, re-arm before any thrust from the ground and drops the old
 * source's light claim. Link-loss behaviour (HOLD, then DESCEND) is the companion's, unchanged: it only ever sees
 * the active source's commands.
 */
#ifndef PURSUIT_SOURCE_ARBITER_H
#define PURSUIT_SOURCE_ARBITER_H

#include <stdint.h>

#include "companion_io.h"
#include "pursuit_link.h"

enum CmdSource : uint8_t { SRC_NONE = 0, SRC_WIFI = 1, SRC_UART = 2 };

constexpr uint32_t ARB_QUALIFY_MS = 500;   /* a new source must be alive this long before it takes over */

struct SourceView {
    bool     alive;           /* last progress packet younger than the link timeout */
    uint32_t alive_for_ms;    /* continuously alive this long (0 when not alive) */
    uint32_t silent_for_ms;   /* since its last progress packet (UINT32_MAX if never heard) */
};

/* TAKEOFF, DESCEND, BLIND_LAND. */
bool arb_switch_frozen(uint8_t companion_mode);

/* The source that should be in control now. Pure: same inputs, same answer. */
CmdSource arbitrate_source(CmdSource active, const SourceView &wifi, const SourceView &uart, uint8_t companion_mode);

/* Liveness of one source from its packet times. */
class SourceTracker {
public:
    void on_valid(uint32_t seq, uint32_t now_ms);
    bool alive(uint32_t now_ms) const;
    SourceView view(uint32_t now_ms) const;

private:
    bool have_ = false;
    uint32_t last_seq_ = 0, last_ms_ = 0, since_ms_ = 0;
};

enum ArbEvent : uint8_t { ARB_SAME = 0, ARB_ACQUIRED, ARB_SWITCHED };

/* Liveness per source, the rule above, and a sequence gate per source. The I/O loop offers every CRC-valid command
 * from either source; only the active source's newer commands come back accepted. */
class CommandArbiter {
public:
    /* Re-evaluate who is in control. Call once per loop pass, before the offers. ARB_SWITCHED: call
     * Companion::on_source_switch(). */
    ArbEvent tick(uint32_t now_ms, uint8_t companion_mode);

    /* A CRC-valid command from source s (its t_ms is kept for the telemetry echo on that link). Returns true when it
     * is from the source in control and passes that source's sequence gate: give it to the companion. ev reports a
     * change of control caused by this packet (only ARB_ACQUIRED can happen here in practice, as the packet makes its
     * own source alive, but the caller handles both). */
    bool offer(CmdSource s, const pursuit_cmd_t &c, uint32_t now_ms, uint8_t companion_mode, ArbEvent &ev);

    CmdSource active() const { return active_; }
    SourceView view(CmdSource s, uint32_t now_ms) const;
    /* UART_INFO_* byte for the telemetry frame to the board. */
    uint8_t info(uint32_t now_ms) const;
    /* t_ms to echo in telemetry on link s: the last ACCEPTED command's stamp while s is in control (as v1), else
     * the last valid packet's stamp, so each sender measures its own round trip. */
    uint32_t echo_t_ms(CmdSource s) const;
    uint32_t switches() const { return switches_; }

private:
    static int idx(CmdSource s) { return s == SRC_UART ? 1 : 0; }
    SourceTracker trk_[2];
    SeqGate gate_[2];
    uint32_t echo_[2] = {0, 0};
    CmdSource active_ = SRC_NONE;
    uint32_t switches_ = 0;
};

#endif
