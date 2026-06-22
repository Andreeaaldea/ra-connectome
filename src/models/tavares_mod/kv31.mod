TITLE Kv3.1 (kv31) -- Tavares 2026 RAPN stage-1 validation rig

COMMENT
-----------------------------------------------------------------------------
THROWAWAY validation rig. Kv3.1 delayed rectifier, g = gbar * n^4, with HH
alpha/beta from Tavares Eq 10 (see nat.mod for the rate form and the L'Hopital
guard). ek = -90 mV set FIXED on the section (no K accumulation in this rig;
Tavares lets it vary -- documented simplification, FLAG).

beta_n uses |gamma| = 1e9 as a stand-in for the table's "infinity". The sign is
CORRECTED to gamma = -1e9 so beta_n is large BELOW V0=0 and ~0 above, giving an
activation gate n_inf 0->1 (V1/2 ~ -10 mV). The literal +1e9 inverts the gate
(n_inf ~ 1 at rest, clamps Vm to EK) and is NOT used.
-----------------------------------------------------------------------------
ENDCOMMENT

NEURON {
    SUFFIX kv31
    USEION k READ ek WRITE ik
    RANGE gbar, g, ik
}

UNITS {
    (S)  = (siemens)
    (mV) = (millivolt)
    (mA) = (milliamp)
}

PARAMETER {
    gbar = 0.2 (S/cm2)
    : alpha_n / beta_n  (r0, V0, xi, gamma, Q10)
    an_r0 = 0.08  an_V0 = -30  an_xi = 0     an_gamma = 0.08   an_Q10 = 3.2058
    : bn_gamma = -1e9 (CORRECTED): beta_n large BELOW V0=0, ~0 above -> n_inf
    : 0->1 with depolarisation (V1/2 ~ -10 mV), a proper high-threshold Kv3.1.
    : The literal +1e9 inverts the gate (n_inf~1 at rest -> clamps Vm to EK); do
    : NOT use it. (Confirmed by the user.)
    bn_r0 = 0.1   bn_V0 = 0    bn_xi = 0.05  bn_gamma = -1e9   bn_Q10 = 3.2058
}

ASSIGNED {
    v       (mV)
    ek      (mV)
    ik      (mA/cm2)
    g       (S/cm2)
    celsius (degC)
    ninf
    ntau
}

STATE { n }

BREAKPOINT {
    SOLVE states METHOD cnexp
    g = gbar * n * n * n * n
    ik = g * (v - ek)
}

INITIAL {
    rates(v)
    n = ninf
}

DERIVATIVE states {
    rates(v)
    n' = (ninf - n) / ntau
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
    : rate MAGNITUDE (see nat.mod): no-op for the positive n rates, kept for
    : consistency with the resolved Eq-10 sign convention.
    ratef = fabs(ratef)
}

PROCEDURE rates(Vm) {
    LOCAL a, b
    a = ratef(Vm, an_r0, an_V0, an_xi, an_gamma, an_Q10)
    b = ratef(Vm, bn_r0, bn_V0, bn_xi, bn_gamma, bn_Q10)
    ninf = a / (a + b)
    ntau = 1 / (a + b)
}
