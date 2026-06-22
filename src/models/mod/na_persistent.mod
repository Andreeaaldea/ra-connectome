TITLE Persistent Na+ (ModelDB 127021 Golgi_NaP) for the Phase-1 RA PN model

COMMENT
-----------------------------------------------------------------------------
Small PERSISTENT (non-inactivating) sodium channel for the Phase-1 RA PN model
(step 3 of 7).

PORTED FROM: ModelDB accession 127021 (Botta et al. 2010,
https://modeldb.science/127021), file Golgi_NaP.mod (orig. authors E. D'Angelo,
T. Nieus, A. Fontana). A SEPARATE conductance from the transient/resurgent Na;
non-inactivating (g = gbar*m, m_inf a single Boltzmann centred -43 mV), so it
provides a small standing depolarising drive near threshold that supports
spontaneous firing.

TAGS:
  TUNED  gbar -- tuned so the peak persistent current is ~0.3 nA (Zemel adult)
                 and the cell reaches the spontaneous rate; see ra_pn_phase1.py.
  GAP    activation Boltzmann (V0_minf=-43, B_minf=5) and kinetics are the
         Golgi-cell NaP import (127021), NOT a Zemel measurement.
  GAP    Q10=3, 30 C reference retained from 127021; celsius=24 set globally.

PORT NOTE: TABLE dropped so gbar/params take effect via RANGE; linoid() retained
from the original for the alpha/beta singularity guard. derivimplicit retained.
-----------------------------------------------------------------------------
ENDCOMMENT

NEURON {
    SUFFIX na_persistent
    USEION na READ ena WRITE ina
    RANGE gbar, ina, g, m_inf, tau_m
}

UNITS {
    (mA) = (milliamp)
    (mV) = (millivolt)
}

PARAMETER {
    gbar      = 0.00019 (mho/cm2)   : TUNED magnitude
    Aalpha_m  = -0.91 (/ms-mV)
    Kalpha_m  = -5    (mV)
    V0alpha_m = -40   (mV)
    Abeta_m   = 0.62  (/ms-mV)
    Kbeta_m   = 5     (mV)
    V0beta_m  = -40   (mV)
    V0_minf   = -43   (mV)
    B_minf    = 5     (mV)
    Q10 = 3 (1)
    celsius (degC)
}

ASSIGNED {
    v      (mV)
    ena    (mV)
    ina    (mA/cm2)
    g      (mho/cm2)
    m_inf
    tau_m  (ms)
    tcorr
}

STATE { m }

INITIAL {
    rates(v)
    m = m_inf
}

BREAKPOINT {
    SOLVE states METHOD derivimplicit
    g = gbar * m
    ina = g * (v - ena)
}

DERIVATIVE states {
    rates(v)
    m' = (m_inf - m) / tau_m
}

PROCEDURE rates(v (mV)) {
    LOCAL a_m, b_m
    tcorr = Q10 ^ ((celsius - 30 (degC)) / 10 (degC))
    a_m = tcorr * Aalpha_m * linoid(v - V0alpha_m, Kalpha_m)
    b_m = tcorr * Abeta_m * linoid(v - V0beta_m, Kbeta_m)
    m_inf = 1 / (1 + exp(-(v - V0_minf) / B_minf))
    tau_m = 5 / (a_m + b_m)
}

FUNCTION linoid(x (mV), y (mV)) (mV) {
    if (fabs(x / y) < 1e-6) {
        linoid = y * (1 - x / y / 2)
    } else {
        linoid = x / (exp(x / y) - 1)
    }
}
