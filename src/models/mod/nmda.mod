TITLE Minimal NMDA synapse with Mg2+ voltage block (LMAN input to RA PN)

COMMENT
-----------------------------------------------------------------------------
Minimal NMDA-receptor synapse for the RA projection-neuron model.

This exists because NEURON's standard distribution ships only ExpSyn,
Exp2Syn and AlphaSynapse -- none of which carries a Mg2+ voltage block. The
Mg block is NOT optional decoration here: it is the core of sanity check 2
(the LMAN/NMDA pathway must show voltage-dependent, supralinear summation
that AMPA does not). Approximating NMDA with a plain Exp2Syn would silently
delete the physics this whole model is built to test.

Conductance: dual-exponential (tau1 rise, tau2 decay), gated by the
voltage-dependent Mg2+ block of Jahr & Stevens (1990):

    B(v) = 1 / (1 + exp(-0.062 * v) * [Mg] / 3.57)

Receptor identity (LMAN = NMDA-dominated) follows Stark & Perkel 1999.

Event-driven via NET_RECEIVE; the NetCon weight scales the peak conductance.
Must be compiled with `nrnivmodl` before the Python model can instantiate it.
-----------------------------------------------------------------------------
ENDCOMMENT

NEURON {
    POINT_PROCESS NMDA
    RANGE tau1, tau2, e, mg, g, i, mgblock
    NONSPECIFIC_CURRENT i
}

UNITS {
    (nA) = (nanoamp)
    (mV) = (millivolt)
    (uS) = (microsiemens)
    (mM) = (milli/liter)
}

PARAMETER {
    tau1 = 2    (ms)  <1e-9, 1e9>   : rise time constant
    tau2 = 100  (ms)  <1e-9, 1e9>   : decay time constant (NMDA slow)
    e    = 0    (mV)                : reversal potential (mixed cation)
    mg   = 1    (mM)                : extracellular [Mg2+]
}

ASSIGNED {
    v       (mV)
    i       (nA)
    g       (uS)
    mgblock (1)
    factor  (1)
}

STATE {
    A (uS)
    B (uS)
}

INITIAL {
    LOCAL tp
    if (tau1 / tau2 > 0.9999) {
        tau1 = 0.9999 * tau2
    }
    A = 0
    B = 0
    : normalisation so that peak of (B - A) equals the delivered weight
    tp = (tau1 * tau2) / (tau2 - tau1) * log(tau2 / tau1)
    factor = -exp(-tp / tau1) + exp(-tp / tau2)
    factor = 1 / factor
}

BREAKPOINT {
    SOLVE state METHOD cnexp
    mgblock = 1 / (1 + exp(-0.062 * v) * (mg / 3.57))
    g = (B - A) * mgblock
    i = g * (v - e)
}

DERIVATIVE state {
    A' = -A / tau1
    B' = -B / tau2
}

NET_RECEIVE(weight (uS)) {
    A = A + weight * factor
    B = B + weight * factor
}
