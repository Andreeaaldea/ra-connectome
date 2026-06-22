TITLE Transient Na+ (nat) -- Tavares 2026 RAPN stage-1 validation rig

COMMENT
-----------------------------------------------------------------------------
THROWAWAY validation rig (NOT the RA1 figure cell, NOT ra_pn_phase1.py).
Transient sodium, g = gbar * m^3 * h, with HH alpha/beta from Tavares Eq 10:

    x    = V - V0
    rate = r0 * x * exp(-xi*x) / (1 - exp(-gamma*x))      [Eq 10]
    rate = rate * Q10 ^ (0.1*(celsius - 40))              [40 C reference]
    x->0 (|gamma*x|<1e-6): rate -> r0 * exp(-xi*x) / gamma  (L'Hopital)
    delta0 = 0 for all gates (absent from this rate form).

Gate ODE: du/dt = (uinf - u)/tau_u, uinf = a/(a+b), tau_u = 1/(a+b).

ena = +66.5 mV is set FIXED on the section (this rig has no Na accumulation);
Tavares 2026 lets ena vary with Na accumulation -- fixed is a documented rig
simplification (FLAG).

Rate constants are unitless RANGE/PARAMETER so they can be inspected from Python.
-----------------------------------------------------------------------------
ENDCOMMENT

NEURON {
    SUFFIX nat
    USEION na READ ena WRITE ina
    RANGE gbar, g, ina
}

UNITS {
    (S)  = (siemens)
    (mV) = (millivolt)
    (mA) = (milliamp)
}

PARAMETER {
    gbar = 0.07 (S/cm2)
    : alpha_m / beta_m / alpha_h / beta_h  (r0, V0, xi, gamma, Q10)
    am_r0 =  0.9    am_V0 = -30  am_xi = 0  am_gamma =  0.125     am_Q10 = 3.5286
    bm_r0 = -0.9    bm_V0 = -35  bm_xi = 0  bm_gamma = -0.083333  bm_Q10 = 4.2083
    ah_r0 =  0.005  ah_V0 = -30  ah_xi = 0  ah_gamma = -0.142857  ah_Q10 = 2.4970
    bh_r0 = -0.18   bh_V0 = -35  bh_xi = 0  bh_gamma =  0.5       bh_Q10 = 1.5469
}

ASSIGNED {
    v       (mV)
    ena     (mV)
    ina     (mA/cm2)
    g       (S/cm2)
    celsius (degC)
    minf
    mtau
    hinf
    htau
}

STATE { m h }

BREAKPOINT {
    SOLVE states METHOD cnexp
    g = gbar * m * m * m * h
    ina = g * (v - ena)
}

INITIAL {
    rates(v)
    m = minf
    h = hinf
}

DERIVATIVE states {
    rates(v)
    m' = (minf - m) / mtau
    h' = (hinf - h) / htau
}

FUNCTION ratef(Vm, r0, V0, xi, gamma, Q10) {
    LOCAL x
    x = Vm - V0
    if (fabs(gamma * x) < 1e-6) {
        ratef = r0 * exp(-xi * x) / gamma
    } else {
        ratef = r0 * x * exp(-xi * x) / (1 - exp(-gamma * x))
    }
    ratef = ratef * Q10 ^ (0.1 * (celsius - 40))
    : AMBIGUITY RESOLVED (flagged): literal signed Eq 10 with the given
    : alpha_h/beta_h params (r0,gamma opposite signs) yields NEGATIVE rates ->
    : tau_h = 1/(a_h+b_h) < 0 -> divergence (NaN). The intended quantity is the
    : rate MAGNITUDE, which gives a textbook inactivation gate. fabs is a no-op
    : for the already-positive m/n rates.
    ratef = fabs(ratef)
}

PROCEDURE rates(Vm) {
    LOCAL a, b
    a = ratef(Vm, am_r0, am_V0, am_xi, am_gamma, am_Q10)
    b = ratef(Vm, bm_r0, bm_V0, bm_xi, bm_gamma, bm_Q10)
    minf = a / (a + b)
    mtau = 1 / (a + b)
    a = ratef(Vm, ah_r0, ah_V0, ah_xi, ah_gamma, ah_Q10)
    b = ratef(Vm, bh_r0, bh_V0, bh_xi, bh_gamma, bh_Q10)
    hinf = a / (a + b)
    htau = 1 / (a + b)
}
