TITLE High-threshold Kv3.1 fast K+ for RA projection neuron (Zemel 2023 ultranarrow spike)

COMMENT
-----------------------------------------------------------------------------
Real high-threshold Kv3.1 delayed rectifier for the Phase-1 RA PN FIRING model
(step 3c of 7). REPLACES the earlier guessed `kv3_dr` (vh_n -15, n^4) in the
firing model. `kv3_dr` is retained only for the superseded step-2 evoked-AP
regression tests; the firing model uses THIS mechanism.

Why Kv3.1 here (the whole point of step 3c.2):
  Zemel et al. 2023 (eLife, doi 10.7554/eLife.81992) show RA PNs use Kv3 channels
  to generate ULTRANARROW spikes (half-width ~0.57 ms). Kv3 family channels are
  HIGH-THRESHOLD, FAST-ACTIVATING, FAST-DEACTIVATING and essentially
  NON-INACTIVATING over the spike timescale -- exactly the properties that give
  a narrow AP without a depolarisation-block-prone slow K+ tail.

Gating: n^2 (Kv3 is commonly modelled with low Hodgkin-Huxley power; n^2 here,
a documented choice -- Rudy & McBain 2001 Trends Neurosci 24:517). Activation is
a single Boltzmann; deactivation/activation share one fast voltage-INDEPENDENT
tau (RANGE `taun`) so deactivation is fast (no plateau). No inactivation gate.

Tagging:
  MEASURED  Kv3.1 identity + the VC magnitude targets (Zemel 2023): total fast-K
            ~12 nA at a 0 mV step, ~0.8 nA at -30 mV (high threshold). These are
            matched in Python voltage clamp by tuning gbar (and checking vh_n/k_n
            give the right high-threshold ratio).
  GAP       activation Boltzmann (vh_n, k_n) and taun: high-threshold Kv3-class
            import, NOT a Zemel-reported Boltzmann. Set so the channel does NOT
            activate below ~-20 mV and reproduces the ~0.8nA/-30mV : ~12nA/0mV
            ratio. # CITATION_NEEDED: a specific Kv3.1 .mod (e.g. a songbird /
            fast-spiking Kv3.1 model) for exact vh_n / k_n / taun. The kinetic
            class is from Rudy & McBain 2001; Lien & Jonas 2003 J Neurosci 23:2058.
  TUNED     gbar magnitude (Python, to the 12 nA / 0 mV VC target).

All shape parameters are RANGE for Python-side tuning without recompiling.
-----------------------------------------------------------------------------
ENDCOMMENT

NEURON {
    SUFFIX kv3
    USEION k READ ek WRITE ik
    RANGE gbar, g, ik
    RANGE vh_n, k_n, taun
}

UNITS {
    (S)  = (siemens)
    (mV) = (millivolt)
    (mA) = (milliamp)
}

PARAMETER {
    gbar = 0    (S/cm2)          : TUNED magnitude (per cm^2; total nS = gbar*area)
    vh_n = -18  (mV)             : GAP high-threshold Kv3.1 activation V_half
    k_n  = 7    (mV)             : GAP activation slope
    taun = 0.30 (ms)             : GAP/TUNED fast activation/deactivation tau
}

ASSIGNED {
    v   (mV)
    ek  (mV)
    ik  (mA/cm2)
    g   (S/cm2)
}

STATE { n }

BREAKPOINT {
    SOLVE states METHOD cnexp
    g = gbar * n * n
    ik = g * (v - ek)
}

INITIAL { n = ninf(v) }

DERIVATIVE states { n' = (ninf(v) - n) / taun }

FUNCTION ninf(Vm (mV)) {
    ninf = 1 / (1 + exp(-(Vm - vh_n) / k_n))
}
