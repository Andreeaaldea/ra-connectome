TITLE Ih / HCN pacemaker cation current for RA projection neuron

COMMENT
-----------------------------------------------------------------------------
Hyperpolarisation-activated cation current (Ih, HCN) for the Phase-1 RA PN
FIRING model (step 3c.3 of 7). This is the PACEMAKER: a slowly-activating,
non-inactivating inward current at rest that, together with a small persistent
Na+, depolarises the cell between spikes and drives SPONTANEOUS firing.

Gating: one activation gate `n` that OPENS on HYPERPOLARISATION
(ninf rises as V falls; k_n > 0), non-inactivating. Mixed-cation reversal
`eh` (RANGE) ~ -40 mV (HCN reversal is between E_K and E_Na). Activation tau is
slow (tens-hundreds of ms), giving the characteristic voltage SAG.

Tagging:
  MEASURED  the SAG target (Zemel et al. 2021, doi 10.1038/s41467-021-26521-3):
            ~5 mV sag for a -150 pA hyperpolarising step; and the requirement
            that the cell fires SPONTANEOUSLY near 13.6 Hz (Zemel 2023). gbar,
            taun and eh are TUNED in Python to these.
  GAP       activation Boltzmann (vh_n, k_n), reversal eh, and the
            voltage-INDEPENDENT activation tau are a STANDARD HCN/Ih import, NOT
            Zemel-reported kinetics. # CITATION_NEEDED: a specific HCN/Ih .mod
            (e.g. Kole/Hallermann/Stuart 2006 J Neurosci; Magee 1998 J Neurosci)
            for exact vh_n / k_n / tau(V). Voltage-independent tau is a
            documented SIMPLIFICATION (a slow constant tau still produces sag).
  TUNED     gbar (to sag + spontaneous rate); taun and eh as needed.

All shape parameters are RANGE for Python-side tuning without recompiling.
-----------------------------------------------------------------------------
ENDCOMMENT

NEURON {
    SUFFIX ih
    NONSPECIFIC_CURRENT i
    RANGE gbar, g, i, eh
    RANGE vh_n, k_n, taun
}

UNITS {
    (S)  = (siemens)
    (mV) = (millivolt)
    (mA) = (milliamp)
}

PARAMETER {
    gbar = 0    (S/cm2)          : TUNED magnitude (per cm^2; total nS = gbar*area)
    eh   = -40  (mV)             : GAP HCN mixed-cation reversal
    vh_n = -90  (mV)             : GAP activation V_half (opens on hyperpolarisation)
    k_n  = 8    (mV)             : GAP activation slope (>0: ninf rises as V falls)
    taun = 80   (ms)            : GAP/TUNED slow activation tau (voltage-independent)
}

ASSIGNED {
    v   (mV)
    i   (mA/cm2)
    g   (S/cm2)
}

STATE { n }

BREAKPOINT {
    SOLVE states METHOD cnexp
    g = gbar * n
    i = g * (v - eh)
}

INITIAL { n = ninf(v) }

DERIVATIVE states { n' = (ninf(v) - n) / taun }

FUNCTION ninf(Vm (mV)) {
    ninf = 1 / (1 + exp((Vm - vh_n) / k_n))
}
