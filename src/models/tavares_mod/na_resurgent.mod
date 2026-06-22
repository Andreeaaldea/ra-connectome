TITLE Resurgent Na+ (ModelDB 127021 Golgi_NaR) with Zemel et al. 2021 s-edits

COMMENT
-----------------------------------------------------------------------------
RESURGENT sodium channel for the Phase-1 RA PN model (step 3 of 7).

PORTED FROM: ModelDB accession 127021 (Botta P, de Souza FM, Sangrey T, De
Schutter E, Valenzuela CF, 2010, "Alcohol excites Cerebellar Golgi Cells by
inhibiting the Na+/K+ ATPase", https://modeldb.science/127021), file
Golgi_NaR.mod (original author T. Nieus; Solinas et al. 2007 Golgi-cell channel
set, J Neurophysiol).

INTEGRATION (step 3.0): in 127021 the sodium current is split into THREE
SEPARATE mechanisms -- transient (Golgi_Na, g=gnabar*m^3*h), resurgent
(Golgi_NaR, g=gnabar*s*f) and persistent (Golgi_NaP). This file ports ONLY the
RESURGENT conductance (g = gnabar*s*f). It is added ON TOP of the existing
Zemel-constrained transient na_zemel_trans, so the transient is NOT
double-counted; Golgi_Na is deliberately NOT ported.

ZEMEL et al. 2021 (doi 10.1038/s41467-021-26521-3) two s-particle edits, applied
(hardcoded) below:
  MEASURED/Zemel edit  Kalpha_s (exp-term denominator) : -6.81881 -> -1.0
  MEASURED/Zemel edit  Abeta_s                          :  0.01558 -> 0.05
Reversal: ena is READ from the section (set to Zemel's +66.5..+67 mV in Python).

PORT NOTES (documented deviations from the literal 127021 file):
  - alp_s/bet_s use a singularity-safe linoid() (as in Golgi_NaP) instead of the
    bare x/(exp(x/K)-1); this removes the removable singularity at v+V0=0 and the
    exp-overflow guard, and lets the TABLE be dropped so the Zemel edits / RANGE
    params take effect directly. Mathematically identical away from the singular
    point.
  - Q10=3 with a 20 C reference is retained from 127021 (GAP: this temperature
    scaling is the Golgi model's, not Zemel-derived). celsius=24 set globally.
  - METHOD derivimplicit retained (stable for the stiff resurgent kinetics).
-----------------------------------------------------------------------------
ENDCOMMENT

NEURON {
    SUFFIX na_resurgent
    USEION na READ ena WRITE ina
    RANGE gnabar, ina, g, s_inf, f_inf, tau_s, tau_f
}

UNITS {
    (mA) = (milliamp)
    (mV) = (millivolt)
}

PARAMETER {
    gnabar = 0.0017 (mho/cm2)    : TUNED magnitude (resurgent density)

    : s-ALPHA
    Aalpha_s     = -0.00493 (/ms)
    V0alpha_s    = -4.48754 (mV)
    Kalpha_s     = -1.0     (mV)   : ZEMEL EDIT (127021: -6.81881)
    Shiftalpha_s = 0.00008  (/ms)

    : s-BETA
    Abeta_s      = 0.05     (/ms)   : ZEMEL EDIT (127021: 0.01558)
    V0beta_s     = 43.97494 (mV)
    Kbeta_s      = 0.10818  (mV)
    Shiftbeta_s  = 0.04752  (/ms)

    : f-ALPHA
    Aalpha_f  = 0.31836   (/ms)
    V0alpha_f = -80       (mV)
    Kalpha_f  = -62.52621 (mV)

    : f-BETA
    Abeta_f  = 0.01014  (/ms)
    V0beta_f = -83.3332 (mV)
    Kbeta_f  = 16.05379 (mV)

    Q10 = 3 (1)
    celsius (degC)
}

ASSIGNED {
    v       (mV)
    ena     (mV)
    ina     (mA/cm2)
    g       (mho/cm2)
    s_inf
    f_inf
    tau_s   (ms)
    tau_f   (ms)
    tcorr
}

STATE { s f }

INITIAL {
    rates(v)
    s = s_inf
    f = f_inf
}

BREAKPOINT {
    SOLVE states METHOD derivimplicit
    g = gnabar * s * f
    ina = g * (v - ena)
}

DERIVATIVE states {
    rates(v)
    s' = (s_inf - s) / tau_s
    f' = (f_inf - f) / tau_f
}

PROCEDURE rates(v (mV)) {
    LOCAL a_s, b_s, a_f, b_f
    : TAVARES RIG TEMPERATURE FIX (tavares_mod copy only; banked mod/ untouched):
    : reference changed 20 C -> 40 C so q10 scaling = 1.0 at celsius=40 (matches
    : the 40 C reference of the Eq-10 nat/kv31 rates). This single tcorr scales all
    : four rates a_s/b_s/a_f/b_f (the repo port has one rates() proc, not four
    : separate alp_s/bet_s/alp_f/bet_f FUNCTIONs -- the change covers all four).
    tcorr = Q10 ^ ((celsius - 40 (degC)) / 10 (degC))

    a_s = tcorr * (Shiftalpha_s + Aalpha_s * linoid(v + V0alpha_s, Kalpha_s))
    b_s = tcorr * (Shiftbeta_s + Abeta_s * linoid(v + V0beta_s, Kbeta_s))
    s_inf = a_s / (a_s + b_s)
    tau_s = 1 / (a_s + b_s)

    a_f = tcorr * Aalpha_f * exp((v - V0alpha_f) / Kalpha_f)
    b_f = tcorr * Abeta_f * exp((v - V0beta_f) / Kbeta_f)
    f_inf = a_f / (a_f + b_f)
    tau_f = 1 / (a_f + b_f)
}

: Dimensionless x/(exp(x/y)-1) per mV, singularity-safe (limit -> y as x -> 0).
FUNCTION linoid(x (mV), y (mV)) {
    if (fabs(x / y) < 1e-6) {
        linoid = (y / 1 (mV)) * (1 - x / y / 2)
    } else {
        linoid = (x / 1 (mV)) / (exp(x / y) - 1)
    }
}
