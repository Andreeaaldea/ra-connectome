"""Minimal biophysical compartmental model of a single RA projection neuron.

Geometry
--------
Four sections in an unbranched cable, soma as root::

    soma -> dend_a -> dend_b -> dend_c

`dend_a` is the proximal dendrite (attached to soma), `dend_c` the most
distal. The dendrites are EQUIVALENT, shared excitatory targets. The linear
arrangement exists ONLY so that inhibition can be placed at distinct
electrotonic positions for the placement sweep -- it is NOT an
excitatory-input axis.

Intermingled-excitation design
------------------------------
Both HVC (AMPA) and LMAN (NMDA) synapses are distributed across the SAME
shared dendrites (dend_a/dend_b/dend_c). There is deliberately no
proximal-HVC / distal-LMAN segregation (see REASONING comments below). The
two pathways are distinguished by receptor kinetics and synapse number, not
by location.

Inhibition-placement sweep (the central prediction)
---------------------------------------------------
The somatodendritic position of GABAergic synapses on RA PNs is UNMEASURED.
This model therefore treats inhibition placement as a swept variable
(`place_gaba`: perisomatic / on_path / off_path) rather than an assumption,
and asks which placement WOULD produce LMAN-selective shunting. That makes
the missing datum the model's central testable prediction and names the
EM/LICONN measurement that would constrain it.

Parameter sources and confidence
---------------------------------
- Intrinsic R_in ~125 MOhm, C_m ~95 pF at 35 C: Garst-Orozco 2014 [STANDARD].
- HVC = AMPA-dominated, LMAN = NMDA-dominated: Stark & Perkel 1999 [STANDARD].
- HVC:LMAN synapse ratio >20:1: Canady 1988, Herrmann & Arnold 1991 [STANDARD].
- E_GABA = -70 mV: mammalian import [LOW confidence], swept magnitude.
- V_rest: exact 35 C Garst-Orozco value not read directly; HH-compatible
  -65 mV used as planning value (# CITATION_NEEDED below).

Three deliberate assumptions
----------------------------
1. Morphology: a 4-compartment unbranched cable, not a reconstructed RA PN.
2. GABA conductance magnitude (nS): unmeasured in finch RA -> swept free
   parameter (`set_gaba_conductance`), kinetics provisional.
3. No fast-spiking machinery, and F-I realism out of scope: the soma uses
   standard Hodgkin-Huxley. The resurgent-Na+/fast-spiking apparatus
   (Zemel 2021) is NOT modelled. Separately, stock hh at celsius=35 is
   type-II and fires only in a ~350-600 Hz band (a squid-Q10 artifact, not
   RA biology), so no quantitative F-I curve is claimed; densities are
   tuned only for plausible rest, R_in, C_m, and rheobase. See REASONING in
   _set_intrinsic_properties and forward dependency 4.

Custom mechanism
----------------
LMAN input uses a custom Mg2+-blocked NMDA point process defined in
``src/models/mod/nmda.mod``. It MUST be compiled with ``nrnivmodl`` (run once
inside ``src/models/mod``) before this model can be instantiated; this module
locates and loads the compiled library automatically if NEURON has not
already registered the ``NMDA`` mechanism.

Forward dependencies (NOT modelled in Phase 4)
----------------------------------------------
1. Presynaptic neuromodulation -- GABA-B on HVC terminals, and an
   adrenoceptor/alpha2 juvenile->adult switch on LMAN/collateral terminals
   (Sizemore & Perkel 2008). This model has no presynaptic dynamics.
2. Two IN morphotypes -- small fast-spiking vs large NPY+/SK3+, with GABRE in
   PNs vs GABRG1 in the NPY+ cluster (Nevue et al. 2023, Cell Reports
   42:113344). Inhibition here is a single undifferentiated GABA-A source.
3. RA collateral excitation (AMPA + NMDA between PNs) is not represented.
4. Realistic spike generator: stock hh at 35C cannot produce a plausible
   firing-rate regime (type-II, ~350-600 Hz). Spike-timing-variance output,
   needed for the F3 comparison to Zemel 2021 / Olveczky 2011 trial-to-trial
   variability, requires a temperature-corrected HH-formalism mechanism or a
   finch-specific channel model. Deferred to the phase that makes that
   comparison.

# === CRITICAL SCIENTIFIC CONSTRAINTS ===
# REASONING: HVC and LMAN terminals form ADJACENT synapses on the SAME
#   dendrites of RA PNs (Canady et al. 1988, serial EM, canary; Mooney 2009
#   review, Learning & Memory 16:655) -- intermingled, NOT radially
#   segregated. This model therefore distributes both HVC and LMAN synapses
#   across SHARED dendritic compartments. There is deliberately NO
#   proximal-HVC/distal-LMAN axis.
# REASONING: The established HVC vs LMAN distinctions, which this model
#   encodes, are: (a) receptor kinetics -- HVC AMPA-dominated, LMAN
#   NMDA-dominated (Stark & Perkel 1999); (b) synapse number -- HVC:LMAN
#   ratio >20:1, ~1000 HVC vs ~50 LMAN per PN (Canady 1988; Herrmann &
#   Arnold 1991).
# REASONING/GAP: The somatodendritic position of GABAergic synapses on RA PNs
#   is UNMEASURED (no EM/physiology localizes inhibition to soma vs proximal
#   vs distal, nor relative to HVC/LMAN inputs). Inhibition placement is
#   therefore a SWEPT VARIABLE (perisomatic / on_path / off_path), not an
#   assumption. This converts the missing datum into the model's central
#   testable prediction; the model identifies which placement WOULD produce
#   LMAN-selective shunting, naming the EM/LICONN measurement that constrains
#   it. Cable theory (Koch 1983) favors on-path; Gidon & Segev 2012 show
#   off-path can be equally effective depending on E_GABA and active
#   conductances -- so we sweep without prejudging.
"""

from __future__ import annotations

import glob
import os
from typing import Literal

import numpy as np
from neuron import h

# Mirror the smoke-test pattern: stdrun.hoc provides finitialize/continuerun.
h.load_file("stdrun.hoc")

_GabaPosition = Literal["perisomatic", "on_path", "off_path"]

# Segment-centre locations for an nseg=3 section.
_SEG_CENTERS: tuple[float, float, float] = (1.0 / 6.0, 0.5, 5.0 / 6.0)


def _ensure_nmda_loaded() -> None:
    """Load the compiled NMDA mechanism if NEURON has not registered it.

    Searches ``src/models/mod`` (relative to this file) for a compiled
    ``libnrnmech`` library produced by ``nrnivmodl`` and loads it via
    ``h.nrn_load_dll``. Raises a clear error if the mechanism is missing,
    because the model cannot run without a Mg-blocked NMDA point process.
    """
    if hasattr(h, "NMDA"):
        return
    mod_dir = os.path.join(os.path.dirname(__file__), "mod")
    patterns = [
        os.path.join(mod_dir, "**", "libnrnmech.so"),
        os.path.join(mod_dir, "**", "libnrnmech.dylib"),
        os.path.join(mod_dir, "**", "*.dll"),
    ]
    for pattern in patterns:
        for lib in glob.glob(pattern, recursive=True):
            h.nrn_load_dll(lib)
            if hasattr(h, "NMDA"):
                return
    raise RuntimeError(
        f"NMDA mechanism not found. Compile it first:\n    cd {mod_dir} && nrnivmodl"
    )


class RAPNMinimal:
    """A single RA projection neuron, minimal biophysical compartmental model.

    Excitatory inputs (HVC=AMPA, LMAN=NMDA) are intermingled on shared
    dendrites; the inhibitory (GABA-A) synapse position is swept via
    :meth:`place_gaba`.

    Events are delivered with NetStim + NetCon rather than ``Vector.play``.
    Rationale: a NetStim configured for a single pulse (``number=1``) regenerates
    its event on every ``h.finitialize`` and feeds NET_RECEIVE directly, which is
    exactly how synaptic point processes (Exp2Syn, our NMDA) are meant to be
    driven. ``Vector.play`` is for continuous waveforms onto a RANGE variable and
    would not exercise the NET_RECEIVE conductance kinetics. The intrinsic
    current step still uses IClamp, matching the smoke test.
    """

    # Scaled-down representative synapse counts. NOTE: these are NOT the literal
    # ~1000 HVC : ~50 LMAN. The true ratio is >20:1; here it is compressed to
    # keep a handful of LMAN synapses present and the model tractable. Only the
    # qualitative HVC > LMAN ordering and the receptor-kinetic distinction are
    # meant to be load-bearing.
    DEFAULT_N_HVC: int = 15
    DEFAULT_N_LMAN: int = 5

    def __init__(self, n_hvc: int = DEFAULT_N_HVC, n_lman: int = DEFAULT_N_LMAN) -> None:
        # --- Temperature: Garst-Orozco 35 C set (NOT Meng room-temperature). ---
        # REASONING: V_rest -59 mV, tau_m ~28 ms, R_in ~296 MOhm are Meng 2016
        #   ROOM-TEMPERATURE values and are NOT used here -- we are on the 35 C
        #   Garst-Orozco set and must not mix slice/in-vivo sets.
        h.celsius = 35.0

        _ensure_nmda_loaded()

        self._n_hvc = n_hvc
        self._n_lman = n_lman

        self._build_morphology()
        self._set_intrinsic_properties()
        self._build_excitatory_synapses()

        # Inhibition: created on demand by place_gaba. Defaults to perisomatic.
        self._gaba_syn: object | None = None
        self._gaba_position: _GabaPosition | None = None
        self._gaba_gmax: float = 1.0  # multiplier applied to gaba event weights
        self._gaba_event_specs: list[tuple[float, float]] = []  # (t_ms, weight)
        self._gaba_netstims: list[object] = []
        self._gaba_netcons: list[object] = []
        self.place_gaba("perisomatic")

        # Persistent handles for excitatory events (NetStim + NetCon per event).
        self._netstims: list[object] = []
        self._netcons: list[object] = []

        # IClamp handle (one re-usable clamp).
        self._iclamp: object | None = None

        # Recording vectors.
        self._t_vec = h.Vector()
        self._t_vec.record(h._ref_t)
        self._v_soma = h.Vector()
        self._v_soma.record(self.soma(0.5)._ref_v)
        self._recordings: dict[str, object] = {"soma": self._v_soma}

    # ------------------------------------------------------------------ build
    def _build_morphology(self) -> None:
        """Create soma -> dend_a -> dend_b -> dend_c as an unbranched cable."""
        self.soma = h.Section(name="soma")
        self.dend_a = h.Section(name="dend_a")
        self.dend_b = h.Section(name="dend_b")
        self.dend_c = h.Section(name="dend_c")

        # Connect distal-end (1) of parent to proximal-end (0) of child.
        self.dend_a.connect(self.soma(1))
        self.dend_b.connect(self.dend_a(1))
        self.dend_c.connect(self.dend_b(1))

        # A 15 um soma (not 20 um): with standard "hh" resting conductance,
        # this is what lets the somatic R_in reach the ~125 MOhm target rather
        # than sitting near ~70 MOhm. Verified empirically (see comment in
        # _set_intrinsic_properties).
        self.soma.L = 15.0
        self.soma.diam = 15.0
        self.soma.nseg = 1

        for dend in (self.dend_a, self.dend_b, self.dend_c):
            dend.L = 300.0
            dend.diam = 3.0
            dend.nseg = 3  # odd, so a true mid-segment exists

        self._dends: tuple[object, object, object] = (
            self.dend_a,
            self.dend_b,
            self.dend_c,
        )

    def _set_intrinsic_properties(self) -> None:
        """Set passive + active properties targeting Garst-Orozco 35 C values.

        Knobs:
        - C_m (~95 pF target) is set by ``cm`` (1 uF/cm^2) times total membrane
          area; the geometry (soma 15x15 um + 3 dends 300x3 um ~= 9.2e3 um^2)
          gives ~92 pF.
        - R_in (~125 MOhm target) is set primarily by the soma leak ``gl_hh``,
          the dominant resting conductance once the HH gating densities are
          tuned, with the 15 um soma diameter and dendritic ``g_pas`` as
          secondary contributors. This set gives measured R_in ~125 MOhm.
        - V_rest (~-65 mV) is pinned by ``el_hh`` (and ``e_pas`` on the dends)
          against the residual HH window currents.
        """
        # Single resting potential. e_pas = -65 mV used as the model's V_rest.
        # CITATION_NEEDED: exact 35 C Garst-Orozco resting potential not read
        #   directly; -65 mV is an HH-compatible planning value (the Meng RT
        #   -59 mV is explicitly NOT used here).
        e_rest = -65.0
        cm = 1.0  # uF/cm^2 -> sets C_m via total area
        g_pas = 1.0e-5  # S/cm^2 (R_m ~ 100 kOhm.cm^2) -> secondary R_in trim
        ra = 150.0  # ohm.cm axial resistance -> electrotonic separation

        # Tuned standard-HH soma densities (the most stable set found; see
        # REASONING below). Defaults would be squid-axon 6.3 C values.
        gnabar = 0.6  # S/cm^2 -> Na+ density, sets spike amplitude
        gkbar = 0.05  # S/cm^2 -> K+ density
        gl_hh = 1.02e-3  # S/cm^2 -> primary R_in knob (dominant resting g)
        el_hh = -65.0  # mV -> pins V_rest against HH window currents

        # Soma: standard Hodgkin-Huxley spike generator with tuned densities.
        # REASONING: The soma uses standard Hodgkin-Huxley ("hh") as a generic,
        #   least-assumption spike generator. Channel DENSITIES are tuned so
        #   resting potential (~-65 mV), R_in (~125 MOhm), C_m (~95 pF), and
        #   rheobase (~0.05-0.3 nA) are plausible at celsius=35. A quantitative
        #   F-I curve is OUT OF SCOPE: NEURON's stock hh applies a squid Q10
        #   referenced to 6.3C, so at 35C the gating runs ~22x faster, making
        #   the cell type-II (finite-frequency onset) and confining repetitive
        #   firing to a ~350-600 Hz band (the Zemel 2021 burst range this model
        #   does NOT claim to reproduce). Density tuning sets rheobase and
        #   amplitude but cannot change the gating timescale or excitability
        #   class, so no stock-hh density set yields a plausible tens-of-Hz F-I.
        #   We retain hh as a spike generator without claiming F-I realism, and
        #   read out the Phase 4 placement sweep at the SUBTHRESHOLD level
        #   (variance of somatic depolarisation under matched noisy LMAN drive
        #   across inhibition placements), which is where the shunting mechanism
        #   acts. Spike-timing output (for the later F3 vs Zemel/Olveczky
        #   comparison) requires a realistic spike generator and is forward
        #   dependency 4 below.
        self.soma.insert("hh")
        self.soma.cm = cm
        self.soma.Ra = ra
        self.soma.gnabar_hh = gnabar
        self.soma.gkbar_hh = gkbar
        self.soma.gl_hh = gl_hh
        self.soma.el_hh = el_hh

        # Dendrites: passive only.
        for dend in self._dends:
            dend.insert("pas")
            dend.cm = cm
            dend.Ra = ra
            for seg in dend:
                seg.pas.g = g_pas
                seg.pas.e = e_rest

    def _build_excitatory_synapses(self) -> None:
        """Distribute HVC (AMPA) and LMAN (NMDA) synapses across shared dends.

        Both populations are spread round-robin over dend_a/dend_b/dend_c at
        segment centres -- intermingled, with no radial segregation.
        """
        self.hvc_syns: list[object] = []
        for i in range(self._n_hvc):
            seg = self._distributed_seg(i)
            syn = h.Exp2Syn(seg)
            # HVC = AMPA-dominated: fast kinetics, excitatory reversal.
            syn.tau1 = 0.2  # ms rise
            syn.tau2 = 2.0  # ms decay
            syn.e = 0.0  # mV
            self.hvc_syns.append(syn)

        self.lman_syns: list[object] = []
        for i in range(self._n_lman):
            seg = self._distributed_seg(i)
            syn = h.NMDA(seg)
            # LMAN = NMDA-dominated: slow kinetics + Mg2+ voltage block.
            syn.tau1 = 2.0  # ms rise
            syn.tau2 = 100.0  # ms decay
            syn.e = 0.0  # mV
            syn.mg = 1.0  # mM extracellular Mg2+
            self.lman_syns.append(syn)

    def _distributed_seg(self, i: int) -> object:
        """Return a segment, round-robin across the 3 dends and seg centres."""
        dend = self._dends[i % 3]
        pos = _SEG_CENTERS[(i // 3) % 3]
        return dend(pos)

    # ----------------------------------------------------------- gaba placement
    def place_gaba(self, position: _GabaPosition) -> None:
        """Place the swept GABA-A synapse at a chosen electrotonic position.

        - ``"perisomatic"``: GABA-A on the soma. Inhibition at the spike
          initiation zone / common output node; shunts all dendritic inputs
          roughly equally as they converge on the soma.
        - ``"on_path"``: GABA-A on dend_a, the proximal dendrite that all
          current from dend_b/dend_c LMAN synapses MUST traverse to reach the
          soma. Cable theory (Koch 1983) predicts on-path shunt is maximally
          effective against the inputs distal to it -> candidate for
          LMAN-selective gating.
        - ``"off_path"``: GABA-A on dend_c, the most distal dendrite, off the
          direct soma-ward path of more proximal LMAN inputs. Gidon & Segev
          2012 show off-path inhibition can still be effective depending on
          E_GABA and active conductances, so it is NOT assumed inert.
        """
        if position == "perisomatic":
            seg = self.soma(0.5)
        elif position == "on_path":
            seg = self.dend_a(0.5)
        elif position == "off_path":
            seg = self.dend_c(0.5)
        else:  # pragma: no cover - guarded by Literal typing
            raise ValueError(f"unknown GABA position: {position!r}")

        # GABA-A: Exp2Syn with inhibitory (Cl-) reversal.
        # REASONING/GAP: E_GABA = -70 mV is a mammalian import (LOW confidence);
        #   finch RA E_GABA, decay tau, and per-cell conductance (nS) are
        #   unmeasured at every age. Magnitude is a swept free parameter
        #   (sensitivity analysis); kinetics provisional. Pharmacology IS
        #   constrained: GABA-A, bicuculline-sensitive, with a GABA-B component
        #   (Sizemore & Perkel 2008).
        syn = h.Exp2Syn(seg)
        syn.tau1 = 0.5  # ms rise (provisional)
        syn.tau2 = 10.0  # ms decay (provisional)
        syn.e = -70.0  # mV (LOW confidence import)
        self._gaba_syn = syn
        self._gaba_position = position

        # Re-wire any already-scheduled GABA events onto the new synapse.
        self._rebuild_gaba_netcons()

    def set_gaba_conductance(self, gmax: float) -> None:
        """Set a conductance multiplier applied to all GABA event weights.

        Lets a sensitivity sweep fix the event pattern and scale only the
        inhibitory magnitude (the unmeasured, swept free parameter). Effective
        peak conductance per event = ``gmax * weight`` (uS).
        """
        self._gaba_gmax = gmax
        self._rebuild_gaba_netcons()

    def _rebuild_gaba_netcons(self) -> None:
        """Recreate NetStim/NetCon for every scheduled GABA event."""
        self._gaba_netstims = []
        self._gaba_netcons = []
        if self._gaba_syn is None:
            return
        for t_ms, weight in self._gaba_event_specs:
            ns = h.NetStim()
            ns.number = 1
            ns.start = t_ms
            ns.noise = 0
            nc = h.NetCon(ns, self._gaba_syn)
            nc.delay = 0.0
            nc.weight[0] = self._gaba_gmax * weight
            self._gaba_netstims.append(ns)
            self._gaba_netcons.append(nc)

    # ---------------------------------------------------------------- stimuli
    def add_iclamp(self, amp_nA: float, delay_ms: float, dur_ms: float) -> None:
        """Attach (or reconfigure) a somatic current clamp."""
        if self._iclamp is None:
            self._iclamp = h.IClamp(self.soma(0.5))
        self._iclamp.amp = amp_nA
        self._iclamp.delay = delay_ms
        self._iclamp.dur = dur_ms

    def _add_volley(self, synapses: list[object], t_ms: float, weight: float) -> None:
        """Deliver a synchronous event to every synapse in a population.

        One NetStim (single pulse at ``t_ms``) drives all synapses of the
        population through individual NetCons, i.e. a synchronous volley
        producing a population PSP.
        """
        ns = h.NetStim()
        ns.number = 1
        ns.start = t_ms
        ns.noise = 0
        self._netstims.append(ns)
        for syn in synapses:
            nc = h.NetCon(ns, syn)
            nc.delay = 0.0
            nc.weight[0] = weight
            self._netcons.append(nc)

    def add_ampa_event(self, t_ms: float, weight: float) -> None:
        """Deliver an HVC (AMPA) volley to all HVC synapses at ``t_ms``."""
        self._add_volley(self.hvc_syns, t_ms, weight)

    def add_nmda_event(self, t_ms: float, weight: float) -> None:
        """Deliver an LMAN (NMDA) volley to all LMAN synapses at ``t_ms``."""
        self._add_volley(self.lman_syns, t_ms, weight)

    def add_gaba_event(self, t_ms: float, weight: float) -> None:
        """Schedule a GABA-A event on the swept inhibitory synapse at ``t_ms``.

        Effective conductance is scaled by the current ``set_gaba_conductance``
        multiplier. The event is bound to whichever position ``place_gaba``
        last selected.
        """
        self._gaba_event_specs.append((t_ms, weight))
        self._rebuild_gaba_netcons()

    # -------------------------------------------------------------- recording
    def record_v(self, section_name: str) -> None:
        """Record membrane potential at the middle of a named section.

        Recognised names: ``"soma"``, ``"dend_a"``, ``"dend_b"``, ``"dend_c"``.
        The recording is retrievable after :meth:`run` via
        ``self.recordings[section_name]``.
        """
        sections = {
            "soma": self.soma,
            "dend_a": self.dend_a,
            "dend_b": self.dend_b,
            "dend_c": self.dend_c,
        }
        if section_name not in sections:
            raise ValueError(f"unknown section name: {section_name!r}")
        vec = h.Vector()
        vec.record(sections[section_name](0.5)._ref_v)
        self._recordings[section_name] = vec

    @property
    def recordings(self) -> dict[str, np.ndarray]:
        """All recorded voltage traces as numpy arrays, keyed by section name."""
        return {name: np.asarray(vec) for name, vec in self._recordings.items()}

    # --------------------------------------------------------------------- run
    def run(self, tstop_ms: float) -> tuple[np.ndarray, np.ndarray]:
        """Run a fixed-step simulation; return ``(t, v_soma)`` as numpy arrays.

        Uses the same integration pattern as the smoke test: explicit ``h.dt``,
        ``h.finitialize(-65)``, then ``h.continuerun``.
        """
        h.dt = 0.025  # ms, explicit fixed time step (matches smoke test)
        h.finitialize(-65.0)
        h.continuerun(tstop_ms)
        return np.asarray(self._t_vec), np.asarray(self._v_soma)
