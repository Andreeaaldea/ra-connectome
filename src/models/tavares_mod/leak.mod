TITLE Na + K leak (leak) -- Tavares 2026 RAPN stage-1 validation rig

COMMENT
-----------------------------------------------------------------------------
THROWAWAY validation rig. Two fixed-reversal leak terms as a single
NONSPECIFIC_CURRENT (so they do NOT couple to the ion reversals of nat/kv31):
    i = gna*(v - ena_l) + gk*(v - ek_l)
gna = 2.8e-5 S/cm2 (E = +66.5 mV), gk = 3.1e-5 S/cm2 (E = -90 mV).
-----------------------------------------------------------------------------
ENDCOMMENT

NEURON {
    SUFFIX leak
    NONSPECIFIC_CURRENT i
    RANGE gna, ena_l, gk, ek_l, i
}

UNITS {
    (S)  = (siemens)
    (mV) = (millivolt)
    (mA) = (milliamp)
}

PARAMETER {
    gna   = 2.8e-5 (S/cm2)
    ena_l = 66.5   (mV)
    gk    = 3.1e-5 (S/cm2)
    ek_l  = -90    (mV)
}

ASSIGNED {
    v (mV)
    i (mA/cm2)
}

BREAKPOINT {
    i = gna * (v - ena_l) + gk * (v - ek_l)
}
