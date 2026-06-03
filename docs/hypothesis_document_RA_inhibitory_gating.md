# Hypothesis: Cell-Type-Specific Inhibitory Reorganisation Gates LMAN-Driven Variability in Developing RA

**Author:** Andreea Aldea, Kornfeld Lab, MRC LMB Cambridge
**Date:** May 2026
**Status:** Pre-data hypothesis document — predictions to be tested against pilot LICONN data (P25, P50, P70, P90)

---

## Core claim

During sensorimotor learning (P25 → P90), RA inhibitory interneurons (INs) undergo disproportionate loss of LMAN inputs relative to HVC inputs. The resulting HVC-driven inhibitory population becomes spatially positioned on PN dendrites to shunt LMAN-mediated excitation, suppressing LMAN's contribution to motor variability without disrupting HVC-driven motor command.

## 1. Structural prediction (testable by LICONN)

**On INs** *(predicted — no published measurements at this resolution)*
- LMAN→IN synapse density decreases 30–70% between P25 and P90
- HVC→IN synapse density stable, or increases 0–50%, over the same interval
- Resulting log(LMAN:HVC) ratio on INs decreases by ≥0.5

**On PNs** *(partially literature-anchored)*
- HVC→PN single-fibre AMPA current increases ~2.6× from P40 to adult (Garst-Orozco et al. 2014)
- LMAN→PN single-fibre strength approximately stable across development (Garst-Orozco et al. 2014; the authors explicitly note low statistical power on this null)

**Spatial** *(predicted, mechanism-derived)*
- Inhibitory synapses from HVC-driven INs onto PNs cluster within cable distance X of LMAN input sites, where X is the model-derived effective shunting range. Mammalian cortical priors suggest X ≈ 20–50 μm; the RA-specific value will be computed from the compartmental model parameterised on reconstructed morphology.

## 2. Functional prediction (testable by biophysical model)

Compartmental models of PNs parameterised with successively older connectomes (P25 → P90) should show monotonically decreasing variability of PN output across simulated renditions driven by identical mean LMAN input.

**Operational quantification:** variance of spike-timing across 100 model renditions per architecture, holding HVC and LMAN drive statistics constant. Predicted reduction: ≥30% from P25 to P90 parameterisation.

This recapitulates, at the structural level, the experimentally documented finding that pharmacological or lesion-based LMAN silencing reduces song variability (Kao et al. 2005; Ölveczky et al. 2005).

## 3. Mechanism

Because LMAN→PN transmission is NMDA-dominated (Stark & Perkel 1999), its postsynaptic effect is voltage-dependent and integrates over longer timescales than HVC→PN AMPA-dominated transmission. The cable equation predicts that local shunting inhibition near an NMDA-dominated synapse selectively attenuates its contribution to somatic depolarisation while leaving distant AMPA-mediated currents largely intact.

A two-population rate model treats each cell as a point and must assume the gating effect as a fixed effective weight parameter. The compartmental model *derives* the gating from measurable synapse positions. **The spatial structural prediction (§1) is therefore a testable consequence of the model — not an assumption.**

## 4. Falsification conditions

The hypothesis is rejected if any of the following are observed:

- **F1.** LICONN data show statistically uniform LMAN trajectory across cell types (no timepoint × cell-type interaction). → Rejects cell-type-specific reorganisation.
- **F2.** Inhibitory synapse positions on PN dendrites show no spatial association with LMAN input sites beyond chance, tested by pair-correlation function g(r) and cable-distance nearest-neighbour analysis. → Rejects proximity mechanism; reduces hypothesis to a regime in which a rate model would have been sufficient.
- **F3.** Compartmental model with P90 architecture fails to produce a ≥30% variance reduction relative to P25 architecture under matched LMAN drive. → Rejects structural-to-functional sufficiency.

Each falsifier is independently informative: F1 rejects the cell-type story; F2 rejects the necessity of dendritic detail; F3 rejects the model's structural-to-functional translation. A partial outcome (e.g., F1 supported, F2 rejected) constrains the hypothesis rather than killing it outright and indicates which sub-claim to revise.

## 5. Caveats

LICONN measures structural synapse counts, not functional strengths. The relationship between these is non-trivial: synapse counts could be stable while individual synapses strengthen (Garst-Orozco's actual finding — strengthening and pruning, net direction unclear). So plugging the EPSC-derived log-ratio change directly into a model of synapse-count log-ratios is an approximation. If anything, the synapse-count change will be smaller than the functional-strength change, because functional changes include both count and strength contributions.
---

## Appendix: priors, sources, and confidence flags

| Claim | Source | Confidence |
|---|---|---|
| HVC→PN SF current increases ~2.6× P40→P90 | Garst-Orozco et al. 2014, *eLife* | [VERIFIED direction; medium confidence on exact magnitude pending direct read] |
| LMAN→PN SF current approximately unchanged across development | Garst-Orozco et al. 2014, *eLife* | [VERIFIED, with low-power caveat from authors] |
| LMAN→PN transmission is NMDA-dominated (≥9:1 NMDA:AMPA) | Stark & Perkel 1999, *J Neurosci* | [STANDARD; widely cited] |
| LMAN silencing reduces song variability | Kao et al. 2005; Ölveczky et al. 2005 | [STANDARD] |
| GJD2 expression in RA PNs and INs | Alcami et al. 2021, *Biology* | [VERIFIED — mRNA level; functional coupling not directly measured] |
| LMAN→IN and HVC→IN trajectories | No published measurement | [GAP — this is what the project measures] |
| Shunting inhibition cable-distance range ~20–50 μm | Mammalian cortical literature | [REASONING — borrowed from rodent cortex; not RA-validated] |
| RA-specific Rm, Ra, GABA-A conductance | Not measured in zebra finch | [GAP — project will constrain via model fitting] |
| log(LMAN:HVC) ratio reduction of ≥0.5 on INs | Hypothesis prediction | [PREDICTED — planning range, not literature value] |
| ≥30% variance reduction in model output P25 → P90 | Hypothesis prediction | [PREDICTED — derived from cable-equation reasoning, magnitude is a planning threshold] |

**Confidence key:**
[VERIFIED] = primary source read directly; [STANDARD] = canonical, widely cited; [REASONING] = extrapolation from adjacent literature; [PREDICTED] = hypothesis-derived planning value, not a measurement; [GAP] = unmeasured in the literature, to be addressed by this project.
