"""Phase-1 RA projection-neuron model: reconstructed morphology + passive fit.

STEP 3c (current): RE-BASE ON A REAL RA PN + Kv3.1 + Ih
-------------------------------------------------------
The model is re-based from the step-1/2 mouse-MSN STAND-IN onto a REAL zebra
finch RA projection-neuron reconstruction, ``morphologies/RA1.CNG.swc``
(NeuroMorpho NMO_268433, archive Von_Gersdorff; Zemel et al. 2023, eLife,
doi 10.7554/eLife.81992; 120 dph male, in vitro, ShuTu). The SWC soma is only
~2 points and unreliable, so the soma is a single stylised compartment at the
MEASURED 1125 um^2 surface (L=diam=18.92 um). Full provenance in
``morphologies/RA1.provenance.json``. RA1 is a PARTIAL reconstruction (moderate
dendrites, NO axon); the reconstructed area (7299 um^2: 1125 soma + 6174
dendrite) undershoots the capacitance-implied ~11,564 um^2, so cm and g_pas are
scaled by a slice-truncation + spine factor F ~= 1.575 to reach C_m ~115 pF.

The guessed ``kv3_dr`` is REPLACED (in the firing model) by a real high-threshold
Kv3.1 (``kv3.mod``); ``ih.mod`` (HCN) is added as the pacemaker. The transient
(``na_zemel_trans``), resurgent (``na_resurgent``) and persistent
(``na_persistent``) Na are kept. Sodium is redistributed spatially (low somatic
density at the MEASURED ~174 nS + a high-Na AIS stub for spike initiation), as in
the real cell.

VALIDATED (step 3c-A, the banked deliverable):
  - RA1 passive triple: R_in ~183 MOhm, C_m ~115 pF, tau ~21 ms
    (targets 177-190 / 115 / 17.4; tau +21%, the C_m-fixed tradeoff of step 1).
  - Kv3.1 voltage clamp: ~12 nA at a 0 mV step, ~0.5 nA at -30 mV (high threshold).
  - Ih sag: ~5-6 mV for a -150 pA step (Zemel 2021).
  - Single evoked AP waveform (AIS-initiated, biphasic upstroke).

CHARACTERISED NEGATIVE RESULT (the reason step 3c-B is needed):
  The cell does NOT yet fire repetitively/spontaneously. Direct current
  measurement shows the cause is the STEADY-STATE Na WINDOW CURRENT of the m^3 h
  transient (``na_zemel_trans``, vh_m -44.6 / vh_h -62), which PEAKS at ~-40 mV
  -- exactly where the high-threshold Kv3 is silent. This creates a stable
  depolarisation-block fixed point at ~-25..-40 mV that captures the cell after
  one spike. The trap is intrinsic to the m^3 h formulation: it reappears
  wherever the spike-Na is placed (verified across soma-only, low-soma+high-AIS,
  hyperpolarised h_inf, and broadened-Kv3 configurations) and is NOT cancelled by
  the LOCAL somatic leak (~0.026 nA at -40 mV, vs the ~0.137 nA window). See
  ``na_window_iv`` for the diagnostic. The m^3 h window is a MODELLING ARTIFACT:
  Zemel's Na inactivates by Nav-beta4 open-channel block (not an independent h
  gate) and activates with N ~10.7 (not m^3). The planned fix (step 3c-B) is to
  replace the m^3 h transient + phenomenological resurgent + separate persistent
  with ONE state-based (Markov, open-channel-block) Na that has no subthreshold
  window and natively produces transient + resurgent + persistent currents.

The step-1/2 STAND-IN passive/evoked model below is UNCHANGED and still drives
``build_tuned_cell`` and its tests (``test_ra_pn_phase1_active.py``).

SCOPE OF THE ORIGINAL STEP (step 1 of 7)
----------------------------------------
Load a reconstructed (STAND-IN) morphology and fit *passive* properties to the
Zemel et al. 2021 adult RA-PN targets at celsius = 24. There are deliberately
**NO active channels, NO synapses, NO drive** in this module yet. Active
conductances, the AMPA/NMDA/GABA synapses, and intermingled HVC/LMAN drive are
added in later steps.

This is a NEW module. It does not modify, import, or depend on
``src/models/ra_pn_minimal.py`` or ``src/models/mod/nmda.mod`` (which remain a
separate, passing unit). It will reuse ``nmda.mod`` for LMAN input in a later
step; it does not touch it now.

Morphology (EXPLICIT STAND-IN)
------------------------------
NeuroMorpho has no reconstructed zebra finch RA / arcopallium projection neuron.
The only zebra finch reconstructions are HVC RA-projecting neurons (e.g. NB28,
id 106240), which are axon-dominated skeletons with point somata
(soma_Surface ~6-11 um^2) -- unusable for a somatic passive fit. We therefore
fall back to a documented representative reconstruction:

    NeuroMorpho.org  |  Apr29IR2a  |  id 101638  |  archive Luebke
    mouse striatal medium spiny neuron (D1-type)
    Remple/Luebke et al., PLoS ONE 2018; PMID 30118496; doi 10.1371/journal.pone.0200626
    retrieved 2026-06-20

It is a STAND-IN: a mouse MSN, NOT an RA PN and NOT a finch neuron. It is used
purely as a morphological analog -- large soma + multiple spine-studded BASAL
dendrites + NO apical tuft (matching Zemel's description of RA PNs) -- with a
whole-cell area compatible with the Zemel adult C_m target. SWC content: 12 soma
points, 2005 type-3 basal-dendrite points, ZERO axon, ZERO apical. Full
provenance and the stand-in caveat are also in
``morphologies/Apr29IR2a.provenance.json``. Replace with a project reconstruction
as soon as one exists.

STEP 2.0 soma correction: the MSN DENDRITIC SCAFFOLD is kept, but the SWC soma
(mouse MSN ~8 um, area ~313 um^2) is an unrepresentative tiny current sink for
an RA PN, so it is replaced at load time (``_stylise_soma``) with a stylised
L=diam=20 um cylinder (~1257 um^2) matching the large RA PN soma and bringing
whole-cell C_m onto the Zemel target. The 20 um is APPROXIMATE (GAP): RA PN
somata are described as large, exact diameter unmeasured here.

Hard constraint preserved for later steps
-----------------------------------------
HVC (AMPA) and LMAN (NMDA) inputs will be INTERMINGLED on shared dendrites,
distinguished by receptor type/number, NOT by radial position. This morphology
is a set of equivalent shared basal dendrites with no proximal/distal
excitatory axis, so it does not presuppose radial HVC/LMAN segregation. No
synapses are placed in this step; ``ra_pn_minimal.py``'s round-robin placement
convention is what will be reused later (quoted here for the record)::

    # from ra_pn_minimal.RAPNMinimal._distributed_seg
    def _distributed_seg(self, i: int) -> object:
        dend = self._dends[i % 3]
        pos = _SEG_CENTERS[(i // 3) % 3]
        return dend(pos)

Passive-fit physics (why all three targets cannot be matched exactly)
---------------------------------------------------------------------
- C_m = cm * area. With cm = 1 uF/cm^2 fixed, whole-cell C_m is set ENTIRELY by
  the reconstruction's membrane area and is NOT a free parameter.
- tau_m = cm / g_pas (specific membrane time constant, area-independent).
- somatic R_in is then strongly constrained: for an isopotential cell
  R_in = tau_m / C_m, and for a real dendritic tree it is somewhat lower.
With one free knob (g_pas) and three coupled targets, the fit can match at most
one or two; we prioritise R_in (the headline intrinsic-excitability number,
measured directly from a hyperpolarising step) and report the residual tau_m and
C_m mismatch honestly rather than forcing a match with an unphysical cm.

Conventions reused from ra_pn_minimal.py
----------------------------------------
- ``h.load_file("stdrun.hoc")`` for finitialize/continuerun.
- Integration pattern: explicit ``h.dt = 0.025``, ``h.finitialize(...)``,
  ``h.continuerun(...)`` (the smoke-test pattern).
- Recording via ``h.Vector().record(seg._ref_v)`` and exposing numpy arrays.
"""

from __future__ import annotations

import json
import math
import os
from typing import Optional

import numpy as np
from neuron import h

# stdrun.hoc provides finitialize/continuerun (same as ra_pn_minimal.py);
# import3d.hoc provides the Import3d_SWC_read / Import3d_GUI loader.
h.load_file("stdrun.hoc")
h.load_file("import3d.hoc")

_THIS_DIR = os.path.dirname(__file__)
MORPH_DIR = os.path.join(_THIS_DIR, "morphologies")
MORPH_SWC = os.path.join(MORPH_DIR, "Apr29IR2a.CNG.swc")
MORPH_PROVENANCE = os.path.join(MORPH_DIR, "Apr29IR2a.provenance.json")

# STEP 2.0 stylised soma diameter (um). The MSN SWC soma (~8 um) is replaced by
# an L=diam cylinder of this size to match the large RA PN soma and bring
# whole-cell C_m onto the Zemel target. APPROXIMATE (GAP): RA PN somata are
# described as large; ~20 um (area ~1256 um^2) is a representative value.
SOMA_DIAM_UM: float = 20.0

# Zemel et al. 2021 adult RA-PN passive targets (the validation reference).
ZEMEL_RIN_MOHM: float = 190.0
ZEMEL_CM_PF: float = 114.0
ZEMEL_TAU_MS: float = 18.8

# Zemel et al. 2021 adult RA-PN ACTIVE targets (24 C), for step 2 validation.
ZEMEL_ENA_MV: float = 66.5  # MEASURED Na reversal
ZEMEL_AP_THRESHOLD_MV: float = -54.0  # MEASURED
ZEMEL_AP_AMPLITUDE_MV: float = 90.0  # MEASURED, from baseline (peak stays < ena)
ZEMEL_AP_HALFWIDTH_MS: float = 0.6  # MEASURED
ZEMEL_AP_MAX_DEPOL_VS: float = 535.0  # MEASURED, V/s
ZEMEL_AP_MAX_REPOL_VS: float = 182.0  # MEASURED, V/s (reported as magnitude)
ZEMEL_NA_VC_NS: float = 174.0  # MEASURED voltage-clamp Na conductance (tuning START)

# Standard imports for the active soma (flagged GAP where not from Zemel).
GAP_EK_MV: float = -90.0  # K reversal (standard; Zemel does not report it)

# TUNED soma channel magnitudes (total nS), from the step-2 AP tuning search on
# the corrected ~20 um soma. gbar = nS / soma_area.
#   gNa start (Zemel VC) = 174 nS  ->  TUNED = 1200 nS (6.9x; VC underestimates
#   functional Na and this stand-in has no AIS).
TUNED_GNA_NS: float = 1200.0
TUNED_GK_NS: float = 450.0
TUNED_KV3_TAUN_MS: float = 0.12  # GAP/TUNED fast Kv3 activation tau
# tau_h voltage dependence (GAP): constant 0.33 ms cannot spike (Na inactivates
# subthreshold during the ~21 ms charge), so the standard fast-Nav form is used:
# slow (tauh_max) subthreshold, Zemel's 0.33 ms depolarised.
TUNED_TAUH_MAX_MS: float = 8.0
# Characteristic current for AP-shape readout: ~4x rheobase (stable; a standard
# suprathreshold characterisation step).
REPORT_AMP_NA: float = 0.16

# --- STEP 3: resurgent + persistent Na (ModelDB 127021 + Zemel edits) ---
# Resurgent magnitude TUNED to the Zemel VC targets (ratio ~0.28, peak ~-3 nA at
# -45 mV). 200 nS balances both within 25% (the transient VC peak is inflated by
# the AIS-less gNa up-tuning, so ratio and absolute peak cannot both be exact).
TUNED_GNAR_NS: float = 200.0
# Persistent (NaP) magnitude TUNED for ~0.3 nA peak current and the spontaneous
# rate (~9.2 Hz, Zemel adult 24 C). Finalised by the step-3 search.
TUNED_GNAP_NS: float = 5.0
# Zemel resurgent VC targets (24 C).
ZEMEL_RES_TRANS_RATIO: float = 0.28
ZEMEL_RES_PEAK_NA: float = -3.0
ZEMEL_SPONT_RATE_HZ: float = 9.2  # MEASURED adult spontaneous rate at 24 C

# ===================================================================
# STEP 3c: real RA1 reconstruction + Kv3.1 + Ih firing model
# ===================================================================
MORPH_SWC_RA1 = os.path.join(MORPH_DIR, "RA1.CNG.swc")
MORPH_PROVENANCE_RA1 = os.path.join(MORPH_DIR, "RA1.provenance.json")

# MEASURED soma surface (Zemel 2023 record); the SWC soma (~2 pts) is unreliable.
RA1_SOMA_AREA_UM2: float = 1125.0
# Stylised L=diam cylinder reproducing that area (lateral area = pi*diam^2).
RA1_SOMA_DIAM_UM: float = math.sqrt(RA1_SOMA_AREA_UM2 / math.pi)  # ~18.92 um
# GAP/TUNED slice-truncation + dendritic-spine correction: cm and g_pas are
# scaled by F so whole-cell C_m reaches the Zemel 2023 capacitance target
# (~115 pF) despite the partial reconstruction (7299 um^2 undershoots ~11,564).
RA1_CM_F: float = 1.575

# Zemel 2023 adult RA-PN firing-model passive targets (range / point values).
ZEMEL23_RIN_MOHM: float = 183.0  # MEASURED, midpoint of the 177-190 band
ZEMEL23_RIN_BAND = (177.0, 190.0)
ZEMEL23_CM_PF: float = 115.0  # MEASURED capacitance target
ZEMEL23_TAU_MS: float = 17.4  # MEASURED

# Zemel 2021/2023 firing + spontaneous-AP targets (24 C).
ZEMEL23_SPONT_RATE_HZ: float = 13.6  # MEASURED adult (Zemel 2021: 9.2; both 24 C)
ZEMEL23_AP_THRESHOLD_MV: float = -55.0  # MEASURED
ZEMEL23_AP_PEAK_MV: float = 37.0  # MEASURED absolute peak
ZEMEL23_AHP_TROUGH_MV: float = -72.0  # MEASURED
ZEMEL23_AP_HALFWIDTH_MS: float = 0.57  # MEASURED
ZEMEL23_AP_MAX_DEPOL_VS: float = 596.0  # MEASURED, midpoint of 535-658
ZEMEL23_AP_MAX_REPOL_VS: float = 182.0  # MEASURED
ZEMEL23_SAG_MV: float = 5.0  # MEASURED sag for a -150 pA step (Zemel 2021)

# Kv3.1 voltage-clamp targets (Zemel 2023): high-threshold fast K.
ZEMEL23_KV3_VC_0MV_NA: float = 12.0  # MEASURED total fast-K at a 0 mV step
ZEMEL23_KV3_VC_M30MV_NA: float = 0.8  # MEASURED at -30 mV (high threshold)

# --- TUNED/MEASURED step-3c firing densities (total nS; gbar = nS / area) ---
# Soma transient Na: MEASURED somatic value (Zemel 2021 VC ~174 nS). Low somatic
# Na collapses the somatic window current (the spike is AIS-initiated).
FIRE_SOMA_GNA_NS: float = 174.0  # MEASURED
FIRE_SOMA_GKV3_NS: float = 160.0  # TUNED to ~12 nA at 0 mV (Kv3.1 VC)
FIRE_SOMA_GNAR_NS: float = 80.0  # TUNED (resurgent; VC ratio target ~0.28)
FIRE_SOMA_GNAP_NS: float = 4.0  # TUNED small (persistent; kept low to avoid trap)
FIRE_SOMA_GIH_NS: float = 25.0  # TUNED to ~5 mV sag + pacemaker drive
# AIS stub (spike-initiation zone; not in the reconstruction): HIGH transient-Na
# density. GAP geometry; density TUNED for ignition (~igniting range).
FIRE_AIS_GNA_S_CM2: float = 2.0  # TUNED (high; ~igniting). DENSITY, not nS.
FIRE_AIS_GKV3_S_CM2: float = 0.30  # TUNED AIS Kv3.1 density
FIRE_AIS_L_UM: float = 25.0  # GAP standard AIS length
FIRE_AIS_DIAM_UM: float = 1.2  # GAP standard AIS diameter
# Kv3.1 gating used by the firing model (high-threshold, narrow). vh/k are GAP
# (Kv3-class import; see kv3.mod); validated against the VC magnitude targets.
FIRE_KV3_VH_MV: float = -20.0  # GAP (matches the VC high-threshold ratio)
FIRE_KV3_K_MV: float = 8.0  # GAP
FIRE_KV3_TAUN_MS: float = 0.12  # GAP/TUNED fast (narrow spike)
# Ih gating (GAP; tuned to sag). eh GAP.
FIRE_IH_VH_MV: float = -78.0  # GAP
FIRE_IH_EH_MV: float = -40.0  # GAP HCN reversal
# Transient-Na inactivation GAP lever: vh_h is hyperpolarised from the standard
# -62 to shrink (not remove) the spurious m^3 h window. FLAGGED: this is a GAP
# parameter (Zemel does not report inactivation V-dependence); it is a stopgap
# until the state-based Na (step 3c-B) removes the window at its root.
FIRE_NA_VHH_MV: float = -66.0  # GAP (window-reduction lever; flagged)
FIRE_EPAS_MV: float = -70.0  # leak reversal (rest target)


def _ensure_active_loaded() -> None:
    """Load compiled na_zemel_trans / kv3_dr if NEURON has not registered them.

    Mirrors ra_pn_minimal._ensure_nmda_loaded: the step-2 mechanisms live in the
    same ``src/models/mod`` build as nmda.mod, so one compiled libnrnmech carries
    all three. Raises a clear error if they are missing (run nrnivmodl).
    """
    if hasattr(h, "na_zemel_trans") and hasattr(h, "kv3_dr"):
        return
    import glob

    patterns = [
        os.path.join(_THIS_DIR, "mod", "**", "libnrnmech.so"),
        os.path.join(_THIS_DIR, "mod", "**", "libnrnmech.dylib"),
        os.path.join(_THIS_DIR, "mod", "**", "*.dll"),
    ]
    for pattern in patterns:
        for lib in glob.glob(pattern, recursive=True):
            h.nrn_load_dll(lib)
            if hasattr(h, "na_zemel_trans") and hasattr(h, "kv3_dr"):
                return
    raise RuntimeError(
        "na_zemel_trans / kv3_dr not found. Compile them first:\n"
        f"    cd {os.path.join(_THIS_DIR, 'mod')} && nrnivmodl"
    )


# Canonical AC length-constant (d_lambda) helpers for spatial discretisation.
# lambda_f is the standard NEURON definition (CellBuilder); set_nseg_dlambda
# applies the d_lambda rule. Both require cm and Ra to be set first.
h(
    """
func lambda_f() { local i, x1, x2, d1, d2, lam
    if (n3d() < 2) { return 1e5*sqrt(diam/(4*PI*$1*Ra*cm)) }
    x1 = arc3d(0)   d1 = diam3d(0)   lam = 0
    for i=1, n3d()-1 {
        x2 = arc3d(i)   d2 = diam3d(i)
        lam += (x2 - x1)/sqrt(d1 + d2)
        x1 = x2   d1 = d2
    }
    lam *= sqrt(2) * 1e-5 * sqrt(4*PI*$1*Ra*cm)
    return L/lam
}
proc set_nseg_dlambda() { local f
    f = $1
    forall { nseg = int((L/(0.1*lambda_f(f))+0.999)/2)*2 + 1 }
}
"""
)


class RAPNPhase1:
    """Reconstructed (stand-in) RA PN with passive-only membrane at 24 C.

    Active channels, synapses, and drive are intentionally absent in this step.
    """

    def __init__(
        self,
        swc_path: str = MORPH_SWC,
        cm: float = 1.0,
        ra: float = 150.0,
        e_pas: float = -70.0,
        g_pas: Optional[float] = None,
        celsius: float = 24.0,
        fit_rin_target_mohm: Optional[float] = ZEMEL_RIN_MOHM,
        soma_diam_um: float = SOMA_DIAM_UM,
    ) -> None:
        """Build the cell and set passive properties.

        Parameters
        ----------
        cm : fixed at 1.0 uF/cm^2 (Zemel-target convention; sets C_m via area).
        ra : axial resistance (ohm.cm). 150 reuses the ra_pn_minimal convention.
             ASSUMPTION: Zemel does not pin Ra; 150 ohm.cm is a standard value.
        e_pas : -70 mV provisional resting/leak reversal (revisited once active
                conductances make the cell spontaneously active).
        g_pas : if given, used directly (S/cm^2). If None and
                ``fit_rin_target_mohm`` is set, g_pas is fitted to that R_in.
        celsius : 24 C (Zemel recording temperature for the adult passive set).
        soma_diam_um : STEP 2.0 stylised soma size (L=diam cylinder). The mouse
                MSN SWC soma (~8 um) is unrepresentative of an RA PN and acts as
                a tiny current sink; it is replaced with a ~20 um RA-PN-sized
                soma. APPROXIMATE -- RA PN somata are described as large; the
                exact diameter is a GAP. Dendrites are unchanged.
        """
        # ASSUMPTION (flagged): celsius=24 set globally, matching Zemel's 24 C
        # adult recordings; no active channels exist yet so there is no Q10 to
        # worry about in this step.
        h.celsius = celsius

        self._cm = cm
        self._ra = ra
        self._e_pas = e_pas
        self._soma_diam_um = soma_diam_um

        self._load_morphology(swc_path)
        self._apply_geometry_passive(cm=cm, ra=ra)

        # Recording handles (somatic Vm + time), same idiom as ra_pn_minimal.
        # Created BEFORE any fit, since fitting runs measurement simulations.
        self._t_vec = h.Vector()
        self._t_vec.record(h._ref_t)
        self._v_soma = h.Vector()
        self._v_soma.record(self.soma_seg._ref_v)

        if g_pas is None and fit_rin_target_mohm is not None:
            g_pas = self.fit_gpas_to_rin(fit_rin_target_mohm)
        elif g_pas is None:
            # Fallback: g_pas from the tau_m target (cm/g_pas = tau_m).
            g_pas = cm * 1e-6 / (ZEMEL_TAU_MS * 1e-3)
        self.set_gpas(g_pas)

    # ------------------------------------------------------------------ build
    def _load_morphology(self, swc_path: str) -> None:
        """Import an SWC reconstruction via NEURON's Import3d loader.

        ``Import3d_GUI(reader, 0).instantiate(self)`` populates this object with
        ``self.soma`` / ``self.dend`` (and would populate ``self.axon`` /
        ``self.apic`` if present) as Python lists of Sections, plus
        ``self.all`` as an h.SectionList.
        """
        if not os.path.exists(swc_path):
            raise FileNotFoundError(f"morphology SWC not found: {swc_path}")
        reader = h.Import3d_SWC_read()
        reader.input(swc_path)
        gui = h.Import3d_GUI(reader, 0)
        gui.instantiate(self)

        # Identify the somatic recording/stimulation segment (mid of first soma).
        soma_secs = [sec for sec in self.all if "soma" in sec.name()]
        if not soma_secs:
            raise RuntimeError("no soma section found after Import3d instantiate")
        self._soma_sec = soma_secs[0]
        # STEP 2.0: replace the unreliable mouse-MSN SWC soma with a stylised,
        # RA-PN-sized soma. Dendrites (and their logical connection to soma(1))
        # are untouched -- only the soma's own geometry changes.
        self._stylise_soma(self._soma_diam_um)
        self.soma_seg = self._soma_sec(0.5)

    def _stylise_soma(self, diam_um: float) -> None:
        """Replace the soma's 3D geometry with an L=diam cylinder (~RA PN size)."""
        soma = self._soma_sec
        soma.pt3dclear()  # drop the unreliable MSN soma contour
        soma.L = diam_um
        soma.diam = diam_um
        soma.nseg = 1

    def _apply_geometry_passive(self, cm: float, ra: float) -> None:
        """Set cm/Ra everywhere, d_lambda discretise, then insert passive leak.

        cm and Ra must be set BEFORE the d_lambda rule (lambda_f reads them).
        ``pas`` is the only mechanism inserted -- no hh, no Na/K.
        """
        for sec in self.all:
            sec.cm = cm
            sec.Ra = ra
        # d_lambda spatial discretisation at 100 Hz (standard).
        h.set_nseg_dlambda(100.0)
        for sec in self.all:
            sec.insert("pas")
            for seg in sec:
                seg.pas.e = self._e_pas

    # --------------------------------------------------------------- passive
    def set_gpas(self, g_pas: float) -> None:
        """Set a uniform passive conductance (S/cm^2) on every segment."""
        self._g_pas = g_pas
        for sec in self.all:
            for seg in sec:
                seg.pas.g = g_pas

    @property
    def total_area_um2(self) -> float:
        """Whole-cell membrane area (um^2), summed over all segments."""
        return float(sum(seg.area() for sec in self.all for seg in sec))

    @property
    def whole_cell_cm_pf(self) -> float:
        """Whole-cell capacitance (pF) = cm * total area. (1 um^2 @1uF/cm^2 = 1e-2 pF.)"""
        return self.total_area_um2 * self._cm * 1e-2

    # --------------------------------------------------------------- measure
    def measure_input_resistance(
        self, amp_nA: float = -0.02, delay_ms: float = 100.0, dur_ms: float = 400.0
    ) -> dict[str, float]:
        """Measure somatic R_in (MOhm) and tau_m (ms) from a hyperpolarising step.

        A small negative current step is injected at the soma; R_in is the
        steady-state deflection per nA, tau_m is a single-exponential fit to the
        somatic charging onset (skipping the first 1 ms of fast cable
        equalisation). Returns R_in, tau, V_rest, V_ss.
        """
        iclamp = h.IClamp(self.soma_seg)
        iclamp.amp = amp_nA
        iclamp.delay = delay_ms
        iclamp.dur = dur_ms

        tstop = delay_ms + dur_ms + 100.0
        h.dt = 0.025
        h.finitialize(self._e_pas)
        h.continuerun(tstop)
        t = np.asarray(self._t_vec)
        v = np.asarray(self._v_soma)

        # Steady state: last 20 ms of the step; baseline: 20 ms before the step.
        v_rest = float(v[(t >= delay_ms - 20.0) & (t < delay_ms)].mean())
        v_ss = float(v[(t >= delay_ms + dur_ms - 20.0) & (t < delay_ms + dur_ms)].mean())
        r_in = (v_ss - v_rest) / amp_nA  # mV / nA = MOhm

        # tau from the onset transient: fit V(t) = v_ss + (v_rest - v_ss)*exp(-(t-t0)/tau)
        t0 = delay_ms + 1.0  # skip 1 ms of fast equalisation
        mask = (t >= t0) & (t <= delay_ms + dur_ms - 20.0)
        tt = t[mask] - delay_ms
        vv = v[mask]
        tau = self._fit_tau(tt, vv, v_rest, v_ss)

        # leave no dangling stimulus active for subsequent runs
        iclamp.amp = 0.0
        return {"R_in_MOhm": float(r_in), "tau_ms": float(tau), "V_rest": v_rest, "V_ss": v_ss}

    @staticmethod
    def _fit_tau(t: np.ndarray, v: np.ndarray, v_rest: float, v_ss: float) -> float:
        """Single-exponential fit of the charging onset; returns tau (ms)."""
        # y = (v - v_ss)/(v_rest - v_ss) decays as exp(-t/tau) from ~1 to 0.
        denom = v_rest - v_ss
        if abs(denom) < 1e-9:
            return float("nan")
        y = (v - v_ss) / denom
        # keep the well-defined decaying part (0 < y <= 1)
        good = (y > 1e-3) & (y <= 1.5)
        if good.sum() < 5:
            return float("nan")
        # log-linear fit: ln(y) = -t/tau
        slope = np.polyfit(t[good], np.log(y[good]), 1)[0]
        return float(-1.0 / slope) if slope < 0 else float("nan")

    def fit_gpas_to_rin(
        self, target_mohm: float, lo: float = 1e-6, hi: float = 1e-2, tol: float = 0.25
    ) -> float:
        """Bisect g_pas (S/cm^2) so somatic R_in matches target_mohm.

        R_in is monotonically decreasing in g_pas, so bisection converges.
        """

        def rin_for(g: float) -> float:
            self.set_gpas(g)
            return self.measure_input_resistance()["R_in_MOhm"]

        # Confirm the target R_in is bracketed: rin_for(lo) is high, rin_for(hi) low.
        r_lo, r_hi = rin_for(lo), rin_for(hi)
        if not (r_hi <= target_mohm <= r_lo):
            raise ValueError(
                f"R_in target {target_mohm} not bracketed by g_pas in [{lo}, {hi}] "
                f"(R_in spans [{r_hi:.1f}, {r_lo:.1f}] MOhm)"
            )
        for _ in range(40):
            mid = (lo * hi) ** 0.5  # geometric midpoint (g spans orders of magnitude)
            r_mid = rin_for(mid)
            if abs(r_mid - target_mohm) < tol:
                return mid
            if r_mid > target_mohm:
                lo = mid
            else:
                hi = mid
        return (lo * hi) ** 0.5

    def measure_passive(self) -> dict[str, float]:
        """Full passive readout: area, C_m, R_in, tau_m, plus g_pas/params."""
        step = self.measure_input_resistance()
        return {
            "area_um2": self.total_area_um2,
            "C_m_pF": self.whole_cell_cm_pf,
            "R_in_MOhm": step["R_in_MOhm"],
            "tau_ms": step["tau_ms"],
            "tau_over_Rin_Cm_check_ms": step["R_in_MOhm"]
            * 1e6
            * self.whole_cell_cm_pf
            * 1e-12
            * 1e3,
            "g_pas_S_per_cm2": self._g_pas,
            "cm_uF_per_cm2": self._cm,
            "Ra_ohm_cm": self._ra,
            "e_pas_mV": self._e_pas,
            "celsius": float(h.celsius),
            "n_sections": sum(1 for _ in self.all),
        }

    # ----------------------------------------------------------- active soma
    def insert_active_soma(
        self,
        gbar_na_S_cm2: float,
        gbar_k_S_cm2: float,
        ena_mV: float = ZEMEL_ENA_MV,
        ek_mV: float = GAP_EK_MV,
        taun_ms: Optional[float] = None,
        tauh_min_ms: float = 0.33,
        tauh_max_ms: Optional[float] = None,
    ) -> None:
        """Insert transient Na (na_zemel_trans) + Kv3-like K (kv3_dr) on the SOMA only.

        Dendrites stay passive (step 1). ena is MEASURED (+66.5 mV); ek is a
        standard import (GAP). gbar_* are the TUNED magnitudes (S/cm^2).

        tauh: by default CONSTANT at Zemel's depolarised tauh_min (0.33 ms) --
        with the corrected ~20 um soma this is the preferred minimal choice. If
        ``tauh_max_ms`` is given (> tauh_min), the standard voltage-dependent
        fast-Nav form is used instead (GAP) and is reported as such.
        """
        _ensure_active_loaded()
        soma = self._soma_sec
        soma.insert("na_zemel_trans")
        soma.insert("kv3_dr")
        soma.ena = ena_mV
        soma.ek = ek_mV
        # Constant tauh unless a wider tauh_max is explicitly requested.
        tauh_max = tauh_max_ms if tauh_max_ms is not None else tauh_min_ms
        for seg in soma:
            seg.na_zemel_trans.gbar = gbar_na_S_cm2
            seg.na_zemel_trans.tauh_min = tauh_min_ms
            seg.na_zemel_trans.tauh_max = tauh_max
            seg.kv3_dr.gbar = gbar_k_S_cm2
            if taun_ms is not None:
                seg.kv3_dr.taun = taun_ms
        self._active = True
        self._gbar_na = gbar_na_S_cm2
        self._gbar_k = gbar_k_S_cm2
        self._ena = ena_mV
        self._ek = ek_mV
        self._taun = taun_ms if taun_ms is not None else float(soma(0.5).kv3_dr.taun)
        self._tauh_const = tauh_max == tauh_min_ms

    @property
    def soma_area_um2(self) -> float:
        return float(sum(seg.area() for seg in self._soma_sec))

    def soma_channel_nS(self) -> dict[str, float]:
        """Total somatic conductances in nS (gbar * soma area)."""
        a_cm2 = self.soma_area_um2 * 1e-8
        out = {
            "gNa_nS": self._gbar_na * a_cm2 * 1e9,
            "gK_nS": self._gbar_k * a_cm2 * 1e9,
        }
        if getattr(self, "_gnar", None) is not None:
            out["gNaR_nS"] = self._gnar * a_cm2 * 1e9
        if getattr(self, "_gnap", None) is not None:
            out["gNaP_nS"] = self._gnap * a_cm2 * 1e9
        if getattr(self, "_gih", None) is not None:
            out["gIh_nS"] = self._gih * a_cm2 * 1e9
        return out

    def insert_resurgent_persistent(
        self,
        gnar_S_cm2: float,
        gnap_S_cm2: float,
        ena_mV: float = ZEMEL_ENA_MV,
    ) -> None:
        """STEP 3: add resurgent (na_resurgent) + persistent (na_persistent) Na on the soma.

        Both are SEPARATE conductances added ON TOP of the step-2 transient
        na_zemel_trans (no transient double-counting). Ported from ModelDB
        127021 (resurgent carries Zemel's two s-particle edits).
        """
        _ensure_active_loaded()
        soma = self._soma_sec
        soma.insert("na_resurgent")
        soma.insert("na_persistent")
        soma.ena = ena_mV
        for seg in soma:
            seg.na_resurgent.gnabar = gnar_S_cm2
            seg.na_persistent.gbar = gnap_S_cm2
        self._gnar = gnar_S_cm2
        self._gnap = gnap_S_cm2

    def add_ais_stub(
        self, gbar_na_S_cm2: float, length_um: float = 25.0, diam_um: float = 1.2
    ) -> None:
        """Attach ONE short high-Na axon-initial-segment stub to the soma.

        DOCUMENTED ADDED COMPARTMENT: this section is NOT in the reconstruction.
        It is a standard device for reliable spike initiation when a soma-only
        model with no AIS cannot reach Zemel's max dV/dt. Only used if step-2
        validation shows soma-only max depol rate < ~400 V/s.
        """
        _ensure_active_loaded()
        ais = h.Section(name="ais_stub")
        ais.L = length_um
        ais.diam = diam_um
        ais.nseg = 5
        ais.cm = self._cm
        ais.Ra = self._ra
        ais.insert("pas")
        ais.insert("na_zemel_trans")
        ais.insert("kv3_dr")
        ais.ena = self._ena
        ais.ek = self._ek
        for seg in ais:
            seg.pas.g = self._g_pas
            seg.pas.e = self._e_pas
            seg.na_zemel_trans.gbar = gbar_na_S_cm2
            seg.kv3_dr.gbar = self._gbar_k
        ais.connect(self._soma_sec(1.0))
        self.all.append(ais)
        self._ais = ais

    # ------------------------------------------------- STEP 3c firing model
    def insert_firing_soma(
        self,
        gbar_na_S_cm2: float,
        gbar_kv3_S_cm2: float,
        gnar_S_cm2: float,
        gnap_S_cm2: float,
        gih_S_cm2: float,
        ena_mV: float = ZEMEL_ENA_MV,
        ek_mV: float = GAP_EK_MV,
        eh_mV: float = FIRE_IH_EH_MV,
        kv3_vh: float = FIRE_KV3_VH_MV,
        kv3_k: float = FIRE_KV3_K_MV,
        kv3_taun: float = FIRE_KV3_TAUN_MS,
        ih_vh: float = FIRE_IH_VH_MV,
        na_vhh: float = FIRE_NA_VHH_MV,
        tauh_min_ms: float = 0.33,
        tauh_max_ms: float = 8.0,
    ) -> None:
        """STEP 3c: insert the REAL-Kv3.1 + Ih firing channel set on the SOMA.

        Channels: transient ``na_zemel_trans`` (low somatic density),
        ``kv3`` (real high-threshold Kv3.1, REPLACES the guessed ``kv3_dr``),
        ``na_resurgent``, ``na_persistent``, and ``ih`` (HCN pacemaker). ``na_vhh``
        is the GAP window-reduction lever on the transient-Na inactivation.
        """
        _ensure_active_loaded()
        soma = self._soma_sec
        for mech in ("na_zemel_trans", "kv3", "na_resurgent", "na_persistent", "ih"):
            soma.insert(mech)
        soma.ena = ena_mV
        soma.ek = ek_mV
        for seg in soma:
            na = seg.na_zemel_trans
            na.gbar = gbar_na_S_cm2
            na.tauh_min = tauh_min_ms
            na.tauh_max = tauh_max_ms
            na.vh_h = na_vhh
            seg.kv3.gbar = gbar_kv3_S_cm2
            seg.kv3.vh_n = kv3_vh
            seg.kv3.k_n = kv3_k
            seg.kv3.taun = kv3_taun
            seg.na_resurgent.gnabar = gnar_S_cm2
            seg.na_persistent.gbar = gnap_S_cm2
            seg.ih.gbar = gih_S_cm2
            seg.ih.eh = eh_mV
            seg.ih.vh_n = ih_vh
        self._active = True
        self._firing = True
        self._gbar_na = gbar_na_S_cm2
        self._gbar_k = gbar_kv3_S_cm2
        self._gnar = gnar_S_cm2
        self._gnap = gnap_S_cm2
        self._gih = gih_S_cm2
        self._ena = ena_mV
        self._ek = ek_mV

    def add_ais_firing(
        self,
        gbar_na_S_cm2: float = FIRE_AIS_GNA_S_CM2,
        gbar_kv3_S_cm2: float = FIRE_AIS_GKV3_S_CM2,
        length_um: float = FIRE_AIS_L_UM,
        diam_um: float = FIRE_AIS_DIAM_UM,
        kv3_vh: float = FIRE_KV3_VH_MV,
        kv3_k: float = FIRE_KV3_K_MV,
        kv3_taun: float = FIRE_KV3_TAUN_MS,
        na_vhh: float = -58.0,
        tauh_min_ms: float = 0.33,
        tauh_max_ms: float = 8.0,
    ) -> None:
        """Attach a high-Na AIS stub (spike-initiation zone) using the new ``kv3``.

        DOCUMENTED ADDED COMPARTMENT (not in the reconstruction). Unlike
        ``add_ais_stub`` (which carries the step-2 ``kv3_dr``), this AIS carries
        the real Kv3.1 ``kv3`` and is the spike initiator for the firing model:
        low somatic Na + high AIS Na (Zemel 2021 biphasic upstroke). ``na_vhh``
        is kept LESS hyperpolarised than the soma so AIS Na stays available for
        ignition.
        """
        _ensure_active_loaded()
        ais = h.Section(name="ais_firing")
        ais.L = length_um
        ais.diam = diam_um
        ais.nseg = 9
        ais.cm = self._cm
        ais.Ra = self._ra
        ais.insert("pas")
        ais.insert("na_zemel_trans")
        ais.insert("kv3")
        ais.ena = self._ena
        ais.ek = self._ek
        for seg in ais:
            seg.pas.g = self._g_pas
            seg.pas.e = self._e_pas
            na = seg.na_zemel_trans
            na.gbar = gbar_na_S_cm2
            na.tauh_min = tauh_min_ms
            na.tauh_max = tauh_max_ms
            na.vh_h = na_vhh
            seg.kv3.gbar = gbar_kv3_S_cm2
            seg.kv3.vh_n = kv3_vh
            seg.kv3.k_n = kv3_k
            seg.kv3.taun = kv3_taun
        ais.connect(self._soma_sec(1.0))
        self.all.append(ais)
        self._ais = ais

    def measure_sag(
        self,
        amp_nA: float = -0.15,
        delay_ms: float = 200.0,
        dur_ms: float = 600.0,
        dt_ms: float = 0.025,
    ) -> dict[str, float]:
        """Ih voltage sag for a hyperpolarising step (Zemel 2021: ~5 mV @ -150 pA).

        Sag = (steady-state - trough) of the somatic Vm during the step.
        """
        iclamp = h.IClamp(self.soma_seg)
        iclamp.amp = amp_nA
        iclamp.delay = delay_ms
        iclamp.dur = dur_ms
        h.dt = dt_ms
        h.finitialize(self._e_pas)
        h.continuerun(delay_ms + dur_ms + 50.0)
        t = np.asarray(self._t_vec)
        v = np.asarray(self._v_soma)
        iclamp.amp = 0.0
        v_rest = float(v[(t >= delay_ms - 20.0) & (t < delay_ms)].mean())
        step = v[(t >= delay_ms) & (t <= delay_ms + dur_ms)]
        v_min = float(step.min())
        v_ss = float(v[(t >= delay_ms + dur_ms - 30.0) & (t < delay_ms + dur_ms)].mean())
        return {"sag_mV": v_ss - v_min, "V_rest": v_rest, "V_min": v_min, "V_ss": v_ss}

    # ----------------------------------------------------------- AP readouts
    def _run_step(
        self,
        amp_nA: float,
        delay_ms: float = 10.0,
        dur_ms: float = 50.0,
        pad_ms: float = 20.0,
        dt_ms: float = 0.0005,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Somatic current step at fine dt (for accurate dV/dt). Returns (t, v)."""
        iclamp = h.IClamp(self.soma_seg)
        iclamp.amp = amp_nA
        iclamp.delay = delay_ms
        iclamp.dur = dur_ms
        h.dt = dt_ms
        h.finitialize(self._e_pas)
        h.continuerun(delay_ms + dur_ms + pad_ms)
        t = np.asarray(self._t_vec)
        v = np.asarray(self._v_soma)
        iclamp.amp = 0.0
        return t, v

    @staticmethod
    def _crossings(t: np.ndarray, y: np.ndarray, level: float) -> list[float]:
        """Linearly-interpolated times where y crosses `level` (either direction)."""
        out: list[float] = []
        s = y - level
        idx = np.where(np.diff(np.signbit(s)))[0]
        for i in idx:
            if s[i + 1] == s[i]:
                continue
            frac = -s[i] / (s[i + 1] - s[i])
            out.append(float(t[i] + frac * (t[i + 1] - t[i])))
        return out

    # spike-detection level (mV): well above rest, below any AP peak.
    _SPIKE_LEVEL_MV: float = -20.0
    _DVDT_THRESH_VS: float = 20.0  # V/s criterion for AP voltage threshold

    def measure_ap(
        self,
        amp_nA: float,
        delay_ms: float = 10.0,
        dur_ms: float = 50.0,
        dt_ms: float = 0.0005,
    ) -> Optional[dict[str, float]]:
        """Evoke a step and characterise the FIRST action potential.

        Returns None if no spike. Metrics: threshold (V at the FIRST rising
        crossing of dV/dt >= 20 V/s), amplitude (peak - pre-stim baseline),
        half-width (FWHM at half the threshold->peak amplitude), max depol/repol
        rate (V/s).
        """
        t, v = self._run_step(amp_nA, delay_ms, dur_ms, dt_ms=dt_ms)
        if len(t) < 2:  # simulation aborted (e.g. numerical instability)
            return None
        baseline = float(v[(t >= delay_ms - 5.0) & (t < delay_ms)].mean())
        metrics = self._ap_metrics(t, v, search_from_ms=delay_ms, baseline=baseline)
        if metrics is not None:
            metrics["amp_nA"] = amp_nA
        return metrics

    def _ap_metrics(
        self,
        t: np.ndarray,
        v: np.ndarray,
        search_from_ms: float,
        baseline: Optional[float] = None,
    ) -> Optional[dict[str, float]]:
        """Characterise the first AP at/after ``search_from_ms`` in trace (t, v).

        Shared by evoked (measure_ap) and spontaneous (measure_spontaneous_ap)
        readout. If ``baseline`` is None it is taken as the pre-spike trough
        (the spontaneous inter-spike minimum).
        """
        dt = t[1] - t[0]
        dvdt = np.gradient(v, t)  # mV/ms == V/s
        win = np.where(t >= search_from_ms)[0]
        fast = win[dvdt[win] >= self._DVDT_THRESH_VS]
        if fast.size == 0:
            return None
        thr_idx = int(fast[0])
        v_thr = float(v[thr_idx])

        seg_end = min(len(v), thr_idx + int(3.0 / dt))
        ip = thr_idx + int(np.argmax(v[thr_idx:seg_end]))
        v_peak = float(v[ip])
        if v_peak < self._SPIKE_LEVEL_MV:
            return None

        if baseline is None:  # spontaneous: trough in the 15 ms before threshold
            pre = (t >= t[thr_idx] - 15.0) & (t <= t[thr_idx])
            baseline = float(v[pre].min())

        max_depol = float(dvdt[thr_idx : ip + 1].max())
        max_repol = float(dvdt[ip : min(len(v), ip + int(3.0 / dt))].min())

        half_level = v_thr + 0.5 * (v_peak - v_thr)
        cr = self._crossings(t, v, half_level)
        rise = [c for c in cr if c <= t[ip]]
        fall = [c for c in cr if c >= t[ip]]
        half_width = float(min(fall) - max(rise)) if rise and fall else float("nan")

        return {
            "threshold_mV": v_thr,
            "amplitude_mV": v_peak - baseline,
            "peak_mV": v_peak,
            "baseline_mV": baseline,
            "half_width_ms": half_width,
            "max_depol_Vs": max_depol,
            "max_repol_Vs": abs(max_repol),
        }

    def count_spikes(
        self,
        amp_nA: float,
        delay_ms: float = 10.0,
        dur_ms: float = 50.0,
        dt_ms: float = 0.0005,
    ) -> int:
        """Number of APs (upward crossings of the spike level) during the step."""
        t, v = self._run_step(amp_nA, delay_ms, dur_ms, dt_ms=dt_ms)
        if len(t) < 2:
            return 0
        win = (t >= delay_ms) & (t <= delay_ms + dur_ms)
        s = (v[win] > self._SPIKE_LEVEL_MV).astype(int)
        return int(np.sum(np.diff(s) == 1))

    def fi_curve(
        self, amps_nA, delay_ms: float = 10.0, dur_ms: float = 50.0
    ) -> tuple[np.ndarray, np.ndarray]:
        """Firing rate (Hz) vs injected current for each amp in amps_nA."""
        amps = np.asarray(list(amps_nA), dtype=float)
        rates = np.array([self.count_spikes(a, delay_ms, dur_ms) / (dur_ms * 1e-3) for a in amps])
        return amps, rates

    # ------------------------------------------------------- spontaneous (step 3)
    def run_free(
        self, tstop_ms: float = 2000.0, dt_ms: float = 0.01
    ) -> tuple[np.ndarray, np.ndarray]:
        """Run with NO injected current (free-running) from e_pas; return (t, v)."""
        h.dt = dt_ms
        h.finitialize(self._e_pas)
        h.continuerun(tstop_ms)
        return np.asarray(self._t_vec), np.asarray(self._v_soma)

    def spontaneous_rate_hz(
        self, tstop_ms: float = 2000.0, settle_ms: float = 300.0, dt_ms: float = 0.01
    ) -> float:
        """Free-running spontaneous firing rate (Hz), ignoring an initial settle."""
        t, v = self.run_free(tstop_ms, dt_ms)
        if len(t) < 2:
            return 0.0
        win = t >= settle_ms
        s = (v[win] > self._SPIKE_LEVEL_MV).astype(int)
        n = int(np.sum(np.diff(s) == 1))
        return n / ((tstop_ms - settle_ms) * 1e-3)

    def measure_spontaneous_ap(
        self, tstop_ms: float = 2000.0, settle_ms: float = 300.0, dt_ms: float = 0.0025
    ) -> Optional[dict[str, float]]:
        """Characterise a SPONTANEOUS AP (Zemel's actual measurement condition).

        Free-runs, then measures the first AP after the settle window, with the
        baseline taken as the inter-spike trough.
        """
        t, v = self.run_free(tstop_ms, dt_ms)
        if len(t) < 2:
            return None
        return self._ap_metrics(t, v, search_from_ms=settle_ms, baseline=None)


def build_tuned_cell(
    g_pas: Optional[float] = None,
    fit_rin: bool = True,
) -> "RAPNPhase1":
    """RAPNPhase1 with the TUNED step-2 active soma inserted (Na + Kv3-like K).

    Default: fit g_pas to R_in 190 MOhm, then insert na_zemel_trans + kv3_dr on
    the soma at the tuned magnitudes with the voltage-dependent tau_h (GAP).
    """
    cell = RAPNPhase1(
        g_pas=g_pas,
        fit_rin_target_mohm=(ZEMEL_RIN_MOHM if fit_rin and g_pas is None else None),
    )
    a_cm2 = cell.soma_area_um2 * 1e-8
    cell.insert_active_soma(
        gbar_na_S_cm2=TUNED_GNA_NS * 1e-9 / a_cm2,
        gbar_k_S_cm2=TUNED_GK_NS * 1e-9 / a_cm2,
        taun_ms=TUNED_KV3_TAUN_MS,
        tauh_max_ms=TUNED_TAUH_MAX_MS,
    )
    return cell


def build_spontaneous_cell(
    g_pas: Optional[float] = None,
    gnar_nS: float = TUNED_GNAR_NS,
    gnap_nS: float = TUNED_GNAP_NS,
) -> "RAPNPhase1":
    """STEP 3 cell: step-2 soma (transient Na + Kv3 K) + resurgent + persistent Na.

    Converts the phasic step-2 cell to a repetitively/spontaneously firing one.
    """
    cell = build_tuned_cell(g_pas=g_pas)
    a_cm2 = cell.soma_area_um2 * 1e-8
    cell.insert_resurgent_persistent(
        gnar_S_cm2=gnar_nS * 1e-9 / a_cm2,
        gnap_S_cm2=gnap_nS * 1e-9 / a_cm2,
    )
    return cell


# ===================================================================
# STEP 3c builders + validation (RA1 reconstruction + Kv3.1 + Ih)
# ===================================================================
def build_ra1_passive_cell(
    g_pas: Optional[float] = None,
    fit_rin_target_mohm: Optional[float] = ZEMEL23_RIN_MOHM,
) -> "RAPNPhase1":
    """RA1 reconstruction with the spine/truncation-corrected PASSIVE membrane.

    Loads ``RA1.CNG.swc`` with a stylised 1125 um^2 soma, cm = F (=1.575) so
    C_m ~115 pF, and (by default) g_pas fitted to R_in ~183 MOhm. No active
    channels. This is the passive substrate of the step-3c firing model.
    """
    return RAPNPhase1(
        swc_path=MORPH_SWC_RA1,
        cm=RA1_CM_F,
        e_pas=FIRE_EPAS_MV,
        g_pas=g_pas,
        soma_diam_um=RA1_SOMA_DIAM_UM,
        fit_rin_target_mohm=(fit_rin_target_mohm if g_pas is None else None),
    )


def build_firing_cell(
    g_pas: Optional[float] = None,
    gnap_nS: float = FIRE_SOMA_GNAP_NS,
    gih_nS: float = FIRE_SOMA_GIH_NS,
    gnar_nS: float = FIRE_SOMA_GNAR_NS,
    ais_gna_S_cm2: float = FIRE_AIS_GNA_S_CM2,
    with_ais: bool = True,
) -> "RAPNPhase1":
    """STEP 3c firing model: RA1 + low-soma-Na + high-Na AIS + Kv3.1 + Ih.

    Assembles the re-based firing architecture: the RA1 passive cell, the
    redistributed-Na firing channel set on the soma (MEASURED ~174 nS transient
    + Kv3.1 + resurgent + persistent + Ih), and a high-Na AIS stub for spike
    initiation.

    NOTE (characterised negative result; see module docstring): with the full
    pacemaker (Ih + persistent Na) this cell is driven into the m^3 h Na
    depolarisation-block trap at ~-40 mV and does NOT rest cleanly or fire
    repetitively. Build with ``gnap_nS=0, gih_nS=0`` (no pacemaker) to obtain the
    spike-machinery cell that RESTS near -70 mV and fires a single AIS-initiated
    evoked AP (then blocks). Use ``na_window_iv`` to see the window artifact. The
    fix (step 3c-B) is a state-based Na with no subthreshold window.
    """
    cell = build_ra1_passive_cell(g_pas=g_pas)
    a_cm2 = cell.soma_area_um2 * 1e-8
    cell.insert_firing_soma(
        gbar_na_S_cm2=FIRE_SOMA_GNA_NS * 1e-9 / a_cm2,
        gbar_kv3_S_cm2=FIRE_SOMA_GKV3_NS * 1e-9 / a_cm2,
        gnar_S_cm2=gnar_nS * 1e-9 / a_cm2,
        gnap_S_cm2=gnap_nS * 1e-9 / a_cm2,
        gih_S_cm2=gih_nS * 1e-9 / a_cm2,
    )
    if with_ais:
        cell.add_ais_firing(gbar_na_S_cm2=ais_gna_S_cm2)
    return cell


def voltage_clamp_kv3(
    holds_mV,
    gbar_total_nS: float = FIRE_SOMA_GKV3_NS,
    vh: float = FIRE_KV3_VH_MV,
    k: float = FIRE_KV3_K_MV,
    taun: float = FIRE_KV3_TAUN_MS,
    soma_area_um2: float = RA1_SOMA_AREA_UM2,
    ek_mV: float = GAP_EK_MV,
    dur_ms: float = 200.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Steady-state Kv3.1 current (nA) at each holding step (Zemel 2023 VC check).

    Builds an isolated soma-sized compartment carrying only ``kv3`` at the
    soma's total conductance, voltage-clamps to each level, and returns the
    end-of-step K current. Targets: ~12 nA at 0 mV, ~0.8 nA at -30 mV.
    """
    _ensure_active_loaded()
    sec = h.Section(name="vc_kv3")
    sec.L = sec.diam = math.sqrt(soma_area_um2 / math.pi)
    sec.nseg = 1
    sec.insert("kv3")
    sec.ek = ek_mV
    a_cm2 = sum(seg.area() for seg in sec) * 1e-8
    for seg in sec:
        seg.kv3.gbar = gbar_total_nS * 1e-9 / a_cm2
        seg.kv3.vh_n = vh
        seg.kv3.k_n = k
        seg.kv3.taun = taun
    clamp = h.SEClamp(sec(0.5))
    clamp.dur1 = 1e9
    clamp.rs = 1e-3
    ik = h.Vector()
    ik.record(sec(0.5)._ref_ik)
    holds = np.asarray(list(holds_mV), dtype=float)
    out = np.empty_like(holds)
    for i, V in enumerate(holds):
        clamp.amp1 = float(V)
        h.dt = 0.01
        h.finitialize(float(V))
        h.continuerun(dur_ms)
        out[i] = float(np.asarray(ik)[-1]) * a_cm2 * 1e6  # mA/cm2*cm2 -> nA
    return holds, out


def na_window_iv(
    holds_mV,
    gbar_total_nS: float = FIRE_SOMA_GNA_NS,
    vh_h: float = FIRE_NA_VHH_MV,
    soma_area_um2: float = RA1_SOMA_AREA_UM2,
    ena_mV: float = ZEMEL_ENA_MV,
    settle_ms: float = 60.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Steady-state TRANSIENT-Na current (nA) vs V -- the WINDOW-current diagnostic.

    Isolated soma-sized compartment carrying only ``na_zemel_trans`` clamped to
    each level; returns the steady (m_inf^3 h_inf) current. Used to DOCUMENT the
    spurious inward window peak near -40 mV that blocks firing (the artifact the
    state-based Na of step 3c-B removes).
    """
    _ensure_active_loaded()
    sec = h.Section(name="vc_nawin")
    sec.L = sec.diam = math.sqrt(soma_area_um2 / math.pi)
    sec.nseg = 1
    sec.insert("na_zemel_trans")
    sec.ena = ena_mV
    a_cm2 = sum(seg.area() for seg in sec) * 1e-8
    for seg in sec:
        seg.na_zemel_trans.gbar = gbar_total_nS * 1e-9 / a_cm2
        seg.na_zemel_trans.vh_h = vh_h
    clamp = h.SEClamp(sec(0.5))
    clamp.dur1 = 1e9
    clamp.rs = 1e-3
    ina = h.Vector()
    ina.record(sec(0.5)._ref_ina)
    holds = np.asarray(list(holds_mV), dtype=float)
    out = np.empty_like(holds)
    for i, V in enumerate(holds):
        clamp.amp1 = float(V)
        h.dt = 0.01
        h.finitialize(float(V))
        h.continuerun(settle_ms)
        out[i] = float(np.asarray(ina)[-1]) * a_cm2 * 1e6  # nA (negative = inward)
    return holds, out


def voltage_clamp_minf(holds_mV, mg_settle_ms: float = 3.0) -> tuple[np.ndarray, np.ndarray]:
    """Standalone VC check: steady-state Na activation m_inf(V) of na_zemel_trans.

    Returns (holds, m_steady). Used to confirm the channel reproduces Zemel's
    activation Boltzmann (V_half -44.6 mV, slope 6.6 mV) independent of the cell.
    """
    _ensure_active_loaded()
    sec = h.Section(name="vc_minf")
    sec.L = sec.diam = 10.0
    sec.nseg = 1
    sec.insert("pas")
    sec.insert("na_zemel_trans")
    sec.ena = ZEMEL_ENA_MV
    clamp = h.SEClamp(sec(0.5))
    clamp.dur1 = 1e9
    clamp.rs = 1e-3
    holds = np.asarray(list(holds_mV), dtype=float)
    m = np.empty_like(holds)
    for i, V in enumerate(holds):
        clamp.amp1 = float(V)
        h.dt = 0.005
        h.finitialize(float(V))
        h.continuerun(mg_settle_ms)
        m[i] = sec(0.5).na_zemel_trans.m
    return holds, m


def _provenance() -> dict:
    with open(MORPH_PROVENANCE) as fh:
        return json.load(fh)


def _pct_off(value: float, target: float) -> float:
    return (value - target) / target * 100.0


if __name__ == "__main__":
    prov = _provenance()
    print("=" * 78)
    print("RAPNPhase1 -- reconstructed (STAND-IN) morphology + passive fit @ 24 C")
    print("=" * 78)
    print(
        f"morphology : {prov['neuron_name']} (NeuroMorpho id {prov['neuron_id']}, "
        f"archive {prov['archive']})"
    )
    print(f"             {prov['species']} {prov['cell_type']}")
    print(f"             PMID {prov['reference_pmid']}  retrieved {prov['retrieved']}")
    print(f"STAND-IN   : {prov['STAND_IN']}  (mouse MSN analog; NOT an RA PN / NOT finch)")
    print()

    cell = RAPNPhase1()
    m = cell.measure_passive()

    print(f"sections (after d_lambda) : {m['n_sections']}")
    print(f"whole-cell area           : {m['area_um2']:.0f} um^2")
    print(
        f"passive params            : cm={m['cm_uF_per_cm2']} uF/cm^2, "
        f"Ra={m['Ra_ohm_cm']} ohm.cm, e_pas={m['e_pas_mV']} mV, "
        f"g_pas={m['g_pas_S_per_cm2']:.3e} S/cm^2, celsius={m['celsius']}"
    )
    print()
    print(f"{'metric':<14}{'achieved':>12}{'Zemel adult':>14}{'% off':>10}{'flag(>25%)':>12}")
    print("-" * 62)
    for label, ach, tgt in (
        ("R_in (MOhm)", m["R_in_MOhm"], ZEMEL_RIN_MOHM),
        ("C_m (pF)", m["C_m_pF"], ZEMEL_CM_PF),
        ("tau_m (ms)", m["tau_ms"], ZEMEL_TAU_MS),
    ):
        off = _pct_off(ach, tgt)
        flag = "  <-- FLAG" if abs(off) > 25.0 else ""
        print(f"{label:<14}{ach:>12.2f}{tgt:>14.1f}{off:>+9.1f}%{flag:>12}")
    print("-" * 62)
    print(f"cross-check  tau == R_in*C_m : {m['tau_over_Rin_Cm_check_ms']:.2f} ms")
    print(
        f"soma (stylised)           : L=diam={cell._soma_sec.L:.1f} um, "
        f"area={cell.soma_area_um2:.0f} um^2"
    )

    # ------------------------------------------------------------- STEP 2.1
    print("\n" + "=" * 78)
    print("STEP 2.1 -- evoked active spiking (Na + Kv3-like K on soma) @ 24 C")
    print("=" * 78)

    # Internal VC check: m_inf Boltzmann.
    holds, mss = voltage_clamp_minf(np.arange(-90, 1, 5.0))
    from scipy.optimize import curve_fit

    boltz = lambda V, vh, k: 1.0 / (1.0 + np.exp(-(V - vh) / k))  # noqa: E731
    (vh_fit, k_fit), _ = curve_fit(boltz, holds, mss, p0=[-44.6, 6.6])
    print(
        f"VC check  m_inf Boltzmann : V_half={vh_fit:.2f} mV (Zemel -44.6), "
        f"k={k_fit:.2f} mV (Zemel 6.6), m_inf(-44.6)={boltz(-44.6, vh_fit, k_fit):.3f}"
    )

    acell = build_tuned_cell()
    nS = acell.soma_channel_nS()
    print(
        f"channels   : gNa={nS['gNa_nS']:.0f} nS (start 174 nS), gK={nS['gK_nS']:.0f} nS, "
        f"Kv3 taun={TUNED_KV3_TAUN_MS} ms, ena={ZEMEL_ENA_MV}, ek={GAP_EK_MV} mV"
    )

    # Subthreshold R_in after channel insertion (active g ~ 0 at rest).
    rin_active = acell.measure_input_resistance()["R_in_MOhm"]
    print(f"subthreshold R_in (active inserted): {rin_active:.1f} MOhm (target ~190)")

    ap = acell.measure_ap(REPORT_AMP_NA)
    print(f"\nevoked AP at {REPORT_AMP_NA} nA (~4x rheobase):")
    print(f"{'metric':<16}{'achieved':>10}{'Zemel':>9}{'% off':>9}{'flag(>25%)':>12}")
    print("-" * 56)
    ap_targets = (
        ("threshold (mV)", ap["threshold_mV"], ZEMEL_AP_THRESHOLD_MV),
        ("amplitude (mV)", ap["amplitude_mV"], ZEMEL_AP_AMPLITUDE_MV),
        ("half-width (ms)", ap["half_width_ms"], ZEMEL_AP_HALFWIDTH_MS),
        ("max depol (V/s)", ap["max_depol_Vs"], ZEMEL_AP_MAX_DEPOL_VS),
        ("max repol (V/s)", ap["max_repol_Vs"], ZEMEL_AP_MAX_REPOL_VS),
    )
    for label, ach, tgt in ap_targets:
        off = _pct_off(ach, tgt)
        flag = "  <-- FLAG" if abs(off) > 25.0 else ""
        print(f"{label:<16}{ach:>10.2f}{tgt:>9.1f}{off:>+8.1f}%{flag:>12}")
    print("-" * 56)
    print(f"absolute peak = {ap['peak_mV']:.1f} mV (well below E_Na = {ZEMEL_ENA_MV} mV)")
    print(
        "NOTE: half-width is flagged: the passive stand-in dendrites produce an\n"
        "afterdepolarisation that inflates FWHM; it is irreducible by Na/K tuning\n"
        "(more K lowers the peak and worsens it). Awaits active dendrites / AIS."
    )

    ap_hi = acell.measure_ap(0.24)
    if ap_hi:
        print(
            f"max depol rate reaches {ap_hi['max_depol_Vs']:.0f} V/s at 0.24 nA "
            f"(~6x rheobase) -- matches Zemel 535 (gNa is not the ceiling; the\n"
            f"reported 0.16 nA value is just the characterisation current)."
        )

    # F-I curve (spike count / s vs current).
    amps = np.round(np.arange(0.0, 0.26, 0.02), 3)
    amps, rates = acell.fi_curve(amps)
    print("\nF-I (Hz): " + ", ".join(f"{a:.2f}:{r:.0f}" for a, r in zip(amps, rates)))
    print(
        "F-I is PHASIC (one onset spike across this range): the dendritic ADP keeps\n"
        "Na inactivated, so sustained repetitive firing is NOT produced. Repetitive/\n"
        "spontaneous firing depends on the step-3 resurgent/persistent Na -- deferred."
    )

    # ----------------------------------------------------------------- figure
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        t_ap, v_ap = acell._run_step(REPORT_AMP_NA, delay_ms=10.0, dur_ms=50.0)
        fig, ax = plt.subplots(1, 3, figsize=(13, 3.6))
        ax[0].plot(holds, mss, "o-", ms=3)
        ax[0].axvline(-44.6, ls=":", c="grey")
        ax[0].set(title="Na m_inf (VC check)", xlabel="V (mV)", ylabel="m_inf")
        ip = int(np.argmax(v_ap))
        sl = slice(max(0, ip - int(3 / 0.0005)), ip + int(6 / 0.0005))
        ax[1].plot(t_ap[sl] - t_ap[ip], v_ap[sl], lw=1.0)
        ax[1].axhline(-54, ls=":", c="grey", label="Zemel thr -54")
        ax[1].set(
            title=f"Evoked AP @ {REPORT_AMP_NA} nA", xlabel="t - t_peak (ms)", ylabel="Vm (mV)"
        )
        ax[1].legend(fontsize=7)
        ax[2].plot(amps, rates, "o-", ms=3)
        ax[2].set(title="F-I curve", xlabel="I (nA)", ylabel="rate (Hz)")
        for a in ax:
            a.spines[["top", "right"]].set_visible(False)
        fig.suptitle("RAPNPhase1 step 2: Zemel-parameterised Na + Kv3-like K (24 C)", fontsize=10)
        fig.tight_layout()
        out = os.path.join(
            os.path.dirname(_THIS_DIR), os.pardir, "docs", "figures", "fig4_phase1_active_ap.png"
        )
        out = os.path.abspath(out)
        fig.savefig(out, dpi=130)
        print(f"\nsaved figure: {out}")
    except Exception as exc:  # pragma: no cover - figure is best-effort
        print(f"\n(figure skipped: {exc})")
