// Added 2026-11-18.
/* Command source arbitration. The rules and the reasons are in source_arbiter.h. */
#include "source_arbiter.h"

#include "companion.h"
#include "uart_frame.h"

bool arb_switch_frozen(uint8_t m)
{
    return m == COMP_TAKEOFF || m == COMP_DESCEND || m == COMP_BLIND_LAND;
}

CmdSource arbitrate_source(CmdSource active, const SourceView &wifi, const SourceView &uart, uint8_t companion_mode)
{
    if (active != SRC_WIFI && active != SRC_UART) {        /* nobody yet: first alive takes it, UART on a tie */
        if (uart.alive) return SRC_UART;
        if (wifi.alive) return SRC_WIFI;
        return SRC_NONE;
    }
    if (arb_switch_frozen(companion_mode)) return active;
    const SourceView &cur = (active == SRC_UART) ? uart : wifi;
    const SourceView &other = (active == SRC_UART) ? wifi : uart;
    if (cur.silent_for_ms < PURSUIT_LINK_TIMEOUT_MS) return active;   /* still alive: never pre-empted */
    if (other.alive && other.alive_for_ms >= ARB_QUALIFY_MS) return (active == SRC_UART) ? SRC_WIFI : SRC_UART;
    return active;
}

void SourceTracker::on_valid(uint32_t seq, uint32_t now_ms)
{
    if (have_) {
        if (seq == last_seq_) return;                      /* a replay is not evidence the sender is running */
        if (!pursuit_seq_newer(seq, last_seq_)) {
            /* Older: the sequence gate would refuse it, so it is not progress either. Once the source has been
             * silent for the link timeout it may be a restarted sender counting from 1 again: the seq becomes the
             * baseline and the NEXT newer packet is progress. A sender stuck re-sending old packets never gets one. */
            if (!alive(now_ms)) last_seq_ = seq;
            return;
        }
    }
    if (!alive(now_ms)) since_ms_ = now_ms;
    have_ = true;
    last_seq_ = seq;
    last_ms_ = now_ms;
}

bool SourceTracker::alive(uint32_t now_ms) const
{
    return have_ && (uint32_t)(now_ms - last_ms_) < PURSUIT_LINK_TIMEOUT_MS;
}

SourceView SourceTracker::view(uint32_t now_ms) const
{
    SourceView v;
    v.alive = alive(now_ms);
    v.alive_for_ms = v.alive ? (uint32_t)(now_ms - since_ms_) : 0u;
    v.silent_for_ms = have_ ? (uint32_t)(now_ms - last_ms_) : UINT32_MAX;
    return v;
}

SourceView CommandArbiter::view(CmdSource s, uint32_t now_ms) const
{
    return trk_[idx(s)].view(now_ms);
}

ArbEvent CommandArbiter::tick(uint32_t now_ms, uint8_t companion_mode)
{
    const CmdSource next = arbitrate_source(active_, view(SRC_WIFI, now_ms), view(SRC_UART, now_ms), companion_mode);
    if (next == active_) return ARB_SAME;
    const ArbEvent ev = (active_ == SRC_NONE) ? ARB_ACQUIRED : ARB_SWITCHED;
    gate_[idx(next)] = SeqGate();                          /* the new source's next valid packet is the baseline */
    active_ = next;
    if (ev == ARB_SWITCHED) switches_++;
    return ev;
}

bool CommandArbiter::offer(CmdSource s, const pursuit_cmd_t &c, uint32_t now_ms, uint8_t companion_mode, ArbEvent &ev)
{
    if (s != SRC_WIFI && s != SRC_UART) {
        ev = ARB_SAME;
        return false;
    }
    const int i = idx(s);
    trk_[i].on_valid(c.seq, now_ms);
    ev = tick(now_ms, companion_mode);
    if (s != active_) {
        echo_[i] = c.t_ms;                                 /* not in control: echo its newest valid packet */
        return false;
    }
    if (!gate_[i].accept(c.seq, now_ms)) return false;
    echo_[i] = c.t_ms;
    return true;
}

uint8_t CommandArbiter::info(uint32_t now_ms) const
{
    uint8_t b = (uint8_t)(active_ & UART_INFO_SRC_MASK);
    if (trk_[0].alive(now_ms)) b |= UART_INFO_WIFI_ALIVE;
    if (trk_[1].alive(now_ms)) b |= UART_INFO_UART_ALIVE;
    return b;
}

uint32_t CommandArbiter::echo_t_ms(CmdSource s) const
{
    return (s == SRC_WIFI || s == SRC_UART) ? echo_[idx(s)] : 0u;
}
