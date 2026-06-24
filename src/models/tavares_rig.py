"""THROWAWAY single-compartment validation rig for the Tavares 2026 RAPN
stage-1 firing set at 40 C.

This is NOT the RA1 figure cell and does NOT import / touch ra_pn_phase1.py or
any banked 3c-A work. It confirms whether the stage-1 channel set
(nat + kv31 + na_resurgent + leak) fires on a single cylinder.

Channels:
  nat   (transient Na, m^3 h, Tavares Eq 10 rates)     -- tavares_mod/nat.mod
  kv31  (Kv3.1, n^4, Tavares Eq 10 rates)              -- tavares_mod/kv31.mod
  na_resurgent (existing Golgi_NaR, USED AS-IS)        -- src/models/mod/na_resurgent.mod
  leak  (Na + K leak, fixed reversals)                 -- tavares_mod/leak.mod

Anti-drift FLAGS:
  - na_resurgent has NO `dv` parameter -> dv=-3 NOT applied (would need a mod edit).
  - na_resurgent Q10 uses a 20 C reference, so Q10=4.5 -> ~20.25x rate scaling at 40 C
    (different convention from Eq 10's 40 C reference).
  - na_resurgent keeps its second Zemel edit Abeta_s=0.05 (only Kalpha_s reverted).
  - ena/ek fixed (no accumulation): a documented rig simplification.

EMPIRICAL FINDINGS (raw, NOT retuned; this rig does NOT fire as specified):
  1. Eq-10 SIGN, alpha_h/beta_h: literal signed Eq 10 gives NEGATIVE h-rates
     (r0,gamma opposite signs) -> tau_h<0 -> divergence (NaN). The MAGNITUDE
     |Eq 10| gives a textbook inactivation gate, so nat.mod/kv31.mod take fabs of
     the rate (resolved; flagged). m and n rates are already positive.
  2. beta_n "infinity" SIGN: with gamma=+1e9 (literal: beta_n~0 BELOW V0=0), the
     Kv3.1 ninf = alpha/(alpha+beta) ~ 1 at ALL V<=0 -> n-gate FULLY OPEN at rest
     -> gK ~0.2 S/cm2 clamps Vm to EK = -90 mV. NO firing, even with +300 pA.
     gamma=-1e9 (beta_n large below V0, ~0 above) gives a PROPER activation gate
     (ninf 0->1, V1/2 ~ -10 mV). The rig keeps the LITERAL +1e9; set the global
     `h.bn_gamma_kv31 = -1e9` to test the corrected gate.
  3. Even with the corrected Kv3.1 (gamma=-1e9), the set still does NOT fire: it
     parks at a depolarised fixed point ~ -21 mV (evoked and spontaneous). Cause
     not yet isolated (candidates: nat h-inactivation balance, na_resurgent with
     the 20 C-ref Q10=4.5 ~20x scaling and missing dv, or densities). NOT retuned.
"""

from __future__ import annotations

import glob
import os

import numpy as np
from neuron import h

_THIS_DIR = os.path.dirname(__file__)


def _load_mechs() -> None:
    """Load ONLY the tavares_mod library.

    tavares_mod now carries its OWN temperature-fixed copy of na_resurgent (plus
    nat/kv31/leak and the staged reference mods Golgi_NaR/Ih/Kv1). The banked
    src/models/mod build is deliberately NOT loaded -- loading it too would
    duplicate-register na_resurgent.
    """
    h.load_file("stdrun.hoc")
    libs = glob.glob(os.path.join(_THIS_DIR, "tavares_mod", "**", "libnrnmech.so"), recursive=True)
    for lib in libs:
        h.nrn_load_dll(lib)
    for mech in ("NaTa_t", "kv31", "leak", "na_resurgent"):
        if not hasattr(h, mech):
            raise RuntimeError(
                f"mechanism {mech} not loaded; compile tavares_mod first "
                f"(cd src/models/tavares_mod && nrnivmodl).\nloaded: {libs}"
            )


# Fixed reversals (rig simplification; Tavares lets them vary with accumulation).
ENA_MV = 68.0    # was 66.5
EK_MV = -105.0   # was -90 (Table S4 / corrected E_K)


def build_cell(
    na_mech: str = "NaTa_t",
    soma_diam: float = 60.0,
    soma_L: float = 30.0,
) -> "h.Section":
    """One cylinder, cm 1 uF/cm2, nseg 1, celsius 40 C.

    Geometry selector (`soma_diam`, `soma_L`): defaults reproduce the original
    60x30 um cylinder (lateral area ~5654.9 um^2 -> ~56.5 pF at cm=1) byte-for-byte.
    Pass a larger geometry to size the compartment by AREA (cm stays 1.0; no
    F-correction). Because the compartment is isopotential and every channel is a
    per-area density, area only rescales absolute C and absolute currents -- the
    intrinsic voltage dynamics are unchanged.

    `na_mech` selects the transient-Na mechanism at IDENTICAL per-area gbar 0.07:
      - "NaTa_t": Hay 2011 (gbar RANGE `gNaTa_tbar`); native qt = 2.3^((34-21)/10)
        ~ 2.99 (CONSTANT 34 C reference, not celsius-dependent) -- unchanged.
      - "nat": table-reconstructed Tavares Eq-10 transient Na (gbar RANGE `gbar`);
        steady-state inactivation V-half ~-40 mV vs NaTa_t ~-66 mV.
    NO other density or reversal changes between the two variants.
    """
    if na_mech not in ("NaTa_t", "nat"):
        raise ValueError(f"na_mech must be 'NaTa_t' or 'nat', got {na_mech!r}")
    h.celsius = 40.0
    soma = h.Section(name="tavares_soma")
    soma.diam = soma_diam
    soma.L = soma_L
    soma.cm = 1.0
    soma.Ra = 150.0  # irrelevant for a single isopotential compartment
    soma.nseg = 1

    # Now with the staged Kv1 (low-threshold K) and Ih (HCN) inserted.
    for mech in (na_mech, "kv31", "na_resurgent", "leak", "Kv1", "Ih"):
        soma.insert(mech)
    soma.ena = ENA_MV
    soma.ek = EK_MV
    for seg in soma:
        # transient-Na gbar: NaTa_t -> gNaTa_tbar, nat -> gbar (both 0.07 S/cm2)
        if na_mech == "NaTa_t":
            seg.NaTa_t.gNaTa_tbar = 0.07
        else:
            seg.nat.gbar = 0.07
        seg.kv31.gbar = 0.2
        seg.na_resurgent.gnabar = 0.0022
        seg.Kv1.gbar = 0.01           # Table S4
        seg.Ih.ghbar = 1.5e-5         # Table S4
        seg.Ih.eh = -30.0
        seg.leak.gna = 2.8e-5
        seg.leak.ena_l = ENA_MV
        seg.leak.gk = 3.1e-5
        seg.leak.ek_l = EK_MV

    # na_resurgent globals (Table S4): q10 (now 40 C ref in the tavares_mod copy)
    # and Kalpha_s revert.
    h.Q10_na_resurgent = 4.5
    h.Kalpha_s_na_resurgent = -6.81881
    return soma


# ----------------------------------------------------------------- analysis
def _spike_times(t: np.ndarray, v: np.ndarray, level: float = 0.0) -> np.ndarray:
    """Upward crossings of `level` (mV)."""
    s = (v > level).astype(int)
    idx = np.where(np.diff(s) == 1)[0]
    out = []
    for i in idx:
        frac = (level - v[i]) / (v[i + 1] - v[i]) if v[i + 1] != v[i] else 0.0
        out.append(t[i] + frac * (t[i + 1] - t[i]))
    return np.asarray(out)


def _first_ap_metrics(t: np.ndarray, v: np.ndarray, level: float = 0.0) -> dict | None:
    """Peak, half-width (FWHM about threshold->peak midpoint), max dV/dt of the
    first spike crossing `level`."""
    cr = _spike_times(t, v, level)
    if cr.size == 0:
        return None
    dt = t[1] - t[0]
    dvdt = np.gradient(v, t)  # mV/ms == V/s
    i0 = int(np.searchsorted(t, cr[0]))
    seg_end = min(len(v), i0 + int(3.0 / dt))
    ip = i0 + int(np.argmax(v[i0:seg_end]))
    v_peak = float(v[ip])
    # AP threshold: first point in the 2 ms before the peak where dV/dt > 20 V/s
    pre = np.arange(max(0, ip - int(2.0 / dt)), ip)
    fast = pre[dvdt[pre] >= 20.0]
    v_thr = float(v[fast[0]]) if fast.size else float(v[i0])
    half = v_thr + 0.5 * (v_peak - v_thr)
    crh = _crossings(t, v, half)
    rise = [c for c in crh if c <= t[ip]]
    fall = [c for c in crh if c >= t[ip]]
    hw = (min(fall) - max(rise)) if rise and fall else float("nan")
    max_depol = float(dvdt[max(0, ip - int(1.0 / dt)) : ip + 1].max())
    return {
        "peak_mV": v_peak,
        "threshold_mV": v_thr,
        "half_width_ms": hw,
        "max_dvdt_Vs": max_depol,
    }


def _crossings(t: np.ndarray, y: np.ndarray, level: float) -> list[float]:
    out: list[float] = []
    s = y - level
    idx = np.where(np.diff(np.signbit(s)))[0]
    for i in idx:
        if s[i + 1] == s[i]:
            continue
        frac = -s[i] / (s[i + 1] - s[i])
        out.append(float(t[i] + frac * (t[i + 1] - t[i])))
    return out


def _parks_at_minus40(t: np.ndarray, v: np.ndarray, window_ms: float = 100.0) -> bool:
    """True if Vm sits quasi-static in [-50,-30] mV over the last `window_ms`."""
    tail = v[t >= t[-1] - window_ms]
    return bool(tail.min() > -50.0 and tail.max() < -30.0 and (tail.max() - tail.min()) < 5.0)


# ----------------------------------------------------------------- protocols
def run_protocol(
    amp_nA: float,
    settle_ms: float,
    record_ms: float,
    dt_ms: float = 0.005,
    na_mech: str = "NaTa_t",
    soma_diam: float = 60.0,
    soma_L: float = 30.0,
):
    """finitialize at -70, settle `settle_ms` at 0 nA, then hold `amp_nA` for
    `record_ms`. Returns (t, v) of the recorded (post-settle) window only."""
    soma = build_cell(na_mech=na_mech, soma_diam=soma_diam, soma_L=soma_L)
    ic = h.IClamp(soma(0.5))
    ic.delay = settle_ms
    ic.dur = record_ms
    ic.amp = amp_nA
    tv = h.Vector().record(h._ref_t)
    vv = h.Vector().record(soma(0.5)._ref_v)
    h.dt = dt_ms
    h.finitialize(-70.0)
    h.continuerun(settle_ms + record_ms)
    t = np.asarray(tv)
    v = np.asarray(vv)
    m = t >= settle_ms
    return t[m] - settle_ms, v[m], soma


def _capacitance_pF(soma) -> float:
    area = sum(seg.area() for seg in soma)  # um^2
    return area * soma.cm * 1e-2  # um^2 * (uF/cm2) -> pF


def _save_trace(t, v, name: str) -> str | None:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(9, 3))
        ax.plot(t, v, lw=0.6)
        ax.set(xlabel="t (ms)", ylabel="Vm (mV)", title=name)
        ax.spines[["top", "right"]].set_visible(False)
        out = os.path.abspath(
            os.path.join(_THIS_DIR, os.pardir, os.pardir, "docs", "figures", f"{name}.png")
        )
        fig.tight_layout()
        fig.savefig(out, dpi=130)
        plt.close(fig)
        return out
    except Exception as exc:  # pragma: no cover
        return f"(figure skipped: {exc})"


if __name__ == "__main__":
    _load_mechs()
    print("=" * 70)
    print("Tavares 2026 RAPN stage-1 validation rig  |  40 C, dt=0.005 ms")
    print("=" * 70)

    # ---- protocol (a): evoked +300 pA for 500 ms ----
    t_a, v_a, soma = run_protocol(amp_nA=0.3, settle_ms=10000.0, record_ms=500.0)
    cap = _capacitance_pF(soma)
    print(f"capacitance NEURON computes : {cap:.1f} pF  (note: ~96 pF target; "
          f"per-area densities, single compartment -> dynamics unaffected)")
    print()
    print("(a) EVOKED  +300 pA / 500 ms after 10 s settle")
    sp_a = _spike_times(t_a, v_a)
    rate_a = sp_a.size / 0.5
    m_a = _first_ap_metrics(t_a, v_a)
    print(f"    spikes: {sp_a.size}   rate: {rate_a:.0f} Hz   Vmin/Vmax: "
          f"{v_a.min():+.1f}/{v_a.max():+.1f} mV")
    if m_a:
        print(f"    first AP: peak {m_a['peak_mV']:+.1f} mV, threshold {m_a['threshold_mV']:+.1f} mV, "
              f"half-width {m_a['half_width_ms']:.3f} ms, max dV/dt {m_a['max_dvdt_Vs']:.0f} V/s")
    else:
        print("    first AP: NONE (no crossing of 0 mV)")
    print(f"    parks at ~-40 mV fixed point? {_parks_at_minus40(t_a, v_a)}  "
          f"(last-100ms V range {v_a[t_a >= t_a[-1]-100].min():+.1f}..{v_a[t_a >= t_a[-1]-100].max():+.1f})")
    print(f"    trace saved: {_save_trace(t_a, v_a, 'tavares_rig_evoked')}")
    print()

    # ---- protocol (b): spontaneous, 0 pA ----
    t_b, v_b, soma_b = run_protocol(amp_nA=0.0, settle_ms=10000.0, record_ms=1000.0)
    print("(b) SPONTANEOUS  0 pA after 10 s settle  (1 s recorded)")
    sp_b = _spike_times(t_b, v_b)
    rate_b = sp_b.size / 1.0
    m_b = _first_ap_metrics(t_b, v_b)
    print(f"    spikes: {sp_b.size}   rate: {rate_b:.1f} Hz   Vmin/Vmax: "
          f"{v_b.min():+.1f}/{v_b.max():+.1f} mV")
    if m_b:
        print(f"    first AP: peak {m_b['peak_mV']:+.1f} mV, half-width {m_b['half_width_ms']:.3f} ms, "
              f"max dV/dt {m_b['max_dvdt_Vs']:.0f} V/s")
    else:
        print(f"    first AP: NONE; steady Vm ~ {v_b[-1]:+.1f} mV")
    print(f"    trace saved: {_save_trace(t_b, v_b, 'tavares_rig_spont')}")
