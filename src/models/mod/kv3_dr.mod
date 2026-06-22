TITLE Kv3-like high-threshold fast delayed-rectifier K+ for RA projection neuron

COMMENT
-----------------------------------------------------------------------------
Minimal high-threshold, fast delayed-rectifier potassium channel for the
Phase-1 RA PN model (step 2 of 7).

Rationale: RA PNs express Kv3.1 (MEASURED, Zemel et al. 2021) -- a
high-threshold, fast-deactivating delayed rectifier that supports narrow,
high-frequency action potentials. This mechanism is a MINIMAL Kv3-like delayed
rectifier (HH n^4 form).

Tagging:
  MEASURED : Kv3.1 is expressed in RA PNs (Zemel et al. 2021) -- identity only.
  GAP      : the activation Boltzmann (vh_n, k_n) and tau (taun) are a STANDARD
             high-threshold-DR import in the Kv3-type regime (Rudy & McBain 2001,
             Trends Neurosci 24:517; Lien & Jonas 2003, J Neurosci 23:2058).
             Zemel does not report a K+ Boltzmann.
             # CITATION_NEEDED: exact vh_n / k_n / taun vs a specific Kv3.1 source.
  TUNED    : gbar magnitude (and taun if needed) tuned in Python to the Zemel
             AP half-width / max repolarisation rate.
  POWER NOTE: n^4 is an HH-form simplification (Kv3 is sometimes modelled n^2).

All shape parameters are RANGE for Python-side inspection/tuning without
recompiling.
-----------------------------------------------------------------------------
ENDCOMMENT

NEURON {
    SUFFIX kv3_dr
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
    vh_n = -15  (mV)             : GAP Kv3-like high-threshold activation V_half
    k_n  = 10   (mV)             : GAP activation slope
    taun = 0.3  (ms)             : GAP/TUNED fast activation tau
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
    g = gbar * n * n * n * n
    ik = g * (v - ek)
}

INITIAL { n = ninf(v) }

DERIVATIVE states { n' = (ninf(v) - n) / taun }

FUNCTION ninf(Vm (mV)) {
    ninf = 1 / (1 + exp(-(Vm - vh_n) / k_n))
}
