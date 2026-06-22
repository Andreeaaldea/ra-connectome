TITLE Transient Na+ for RA projection neuron (Zemel et al. 2021 activation), m^3 h

COMMENT
-----------------------------------------------------------------------------
Minimal TRANSIENT sodium channel for the Phase-1 RA PN model (step 2 of 7).

Tagging convention (see ra_pn_phase1.py):
  MEASURED = Zemel et al. 2021 adult, 24 C (doi 10.1038/s41467-021-26521-3)
  GAP      = not in Zemel; standard fast-Nav import, flagged
  TUNED    = magnitude (gbar), tuned in Python to a Zemel AP observable

Gating: m^3 * h.
  POWER NOTE: Zemel's activation is STEEPER than HH m^3 (their apparent gating
  is ~10.7 'gates'). Using m^3 is a DOCUMENTED SIMPLIFICATION; the single
  Boltzmann minf below carries Zemel's V_half/slope, and m^3 only mildly
  re-shapes the foot. We do not attempt to reproduce the 10.7-gate steepness.

  MEASURED  ena      = +66.5 mV  (set on the section in Python, not here)
  MEASURED  vh_m     = -44.6 mV  activation V_half
  MEASURED  k_m      =  6.6  mV  activation slope
  MEASURED  taum     ~ 0.10 ms   activation tau  (used voltage-INDEPENDENT: GAP)
  MEASURED  tauh_min ~ 0.33 ms   DEPOLARISED inactivation tau (Zemel point value)
  GAP       vh_h, k_h           steady-state inactivation (standard fast Nav)
  GAP       tauh(V)             standard fast-Nav voltage-dependence: tauh is SLOW
                                subthreshold (tauh_max) and speeds to Zemel's
                                tauh_min ~0.33 ms when depolarised. A constant
                                0.33 ms inactivates Na before threshold and
                                abolishes spiking; Zemel reports only the
                                depolarised point value, so the V-dependence is a
                                standard import. # CITATION_NEEDED: exact tauh(V).
  GAP       constant taum       Zemel does not give its voltage-dependence

NO resurgent and NO persistent Na+ here -- those are step 3.
All Boltzmann/tau parameters are RANGE so they can be inspected/tuned from
Python without recompiling; gbar is the intended TUNED magnitude.
-----------------------------------------------------------------------------
ENDCOMMENT

NEURON {
    SUFFIX na_zemel_trans
    USEION na READ ena WRITE ina
    RANGE gbar, g, ina
    RANGE vh_m, k_m, vh_h, k_h, taum, tauh_min, tauh_max, vh_th, k_th
}

UNITS {
    (S)  = (siemens)
    (mV) = (millivolt)
    (mA) = (milliamp)
}

PARAMETER {
    gbar = 0      (S/cm2)        : TUNED magnitude (per cm^2; total nS = gbar*area)
    vh_m = -44.6  (mV)           : MEASURED activation V_half
    k_m  = 6.6    (mV)           : MEASURED activation slope
    vh_h = -62    (mV)           : GAP standard fast-Nav inactivation V_half
    k_h  = 6      (mV)           : GAP standard inactivation slope
    taum     = 0.10 (ms)         : MEASURED ~tau_act (voltage-independent: GAP)
    tauh_min = 0.33 (ms)         : MEASURED depolarised inactivation tau
    tauh_max = 8.0  (ms)         : GAP standard subthreshold inactivation tau
    vh_th    = -50  (mV)         : GAP midpoint of the tauh(V) transition
    k_th     = 8    (mV)         : GAP steepness of the tauh(V) transition
}

ASSIGNED {
    v    (mV)
    ena  (mV)
    ina  (mA/cm2)
    g    (S/cm2)
}

STATE { m h }

BREAKPOINT {
    SOLVE states METHOD cnexp
    g = gbar * m * m * m * h
    ina = g * (v - ena)
}

INITIAL {
    m = minf(v)
    h = hinf(v)
}

DERIVATIVE states {
    m' = (minf(v) - m) / taum
    h' = (hinf(v) - h) / tauh(v)
}

FUNCTION minf(Vm (mV)) {
    minf = 1 / (1 + exp(-(Vm - vh_m) / k_m))
}

FUNCTION hinf(Vm (mV)) {
    hinf = 1 / (1 + exp((Vm - vh_h) / k_h))
}

: Standard fast-Nav inactivation tau: slow (tauh_max) when hyperpolarised,
: speeding to Zemel's depolarised tauh_min as V rises through vh_th.
FUNCTION tauh(Vm (mV)) (ms) {
    tauh = tauh_min + (tauh_max - tauh_min) / (1 + exp((Vm - vh_th) / k_th))
}
