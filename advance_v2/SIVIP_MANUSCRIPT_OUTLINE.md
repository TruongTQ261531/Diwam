# When improved page fidelity still loses text

Working outline for Signal, Image and Video Processing. Development protocol and feasibility evidence only. No confirmatory conclusion, performance lead or claim of priority.

## Research question

Can a bounded illumination correction, a learned dual reconstruction and a calibrated identity gate jointly improve fidelity and character recovery at a stated risk of breaking initially legible fields? A constant identity mapping is the reference for zero change. A candidate needs measurable recovery as well as low risk.

## Position relative to previous work

- [Li et al., ICCV 2023](https://arxiv.org/abs/2308.14221) introduced a large real document shadow dataset and a frequency-aware shadow erasing network. The proposed comparison requires the separate image permissions and documents in SD7K.
- [DocRes](https://arxiv.org/abs/2405.04408) addresses unified restoration with task-specific prompts. Its background cues motivate a clean implementation of a morphological envelope. Estimating background alone is insufficient evidence of novelty.
- [ShadowRefiner](https://arxiv.org/abs/2406.02559) already studies mask-free shadow removal. [NAFNet](https://arxiv.org/abs/2204.04676) and [Restormer](https://arxiv.org/abs/2111.09881) are general restoration controls. Cross-paper scores cannot replace same-split training.
- [DocHighlight](https://huggingface.co/datasets/shallwei/DocHighlight/tree/94165eab2ea24bd9c4b533f1847c4450fc5ef378) supplies the glare domain. The historical f13 case motivates paired reporting of fidelity, blanks and clean damage. A single example cannot establish a general mechanism.
- The candidate contribution is the joint evaluation of a field-derived abstention score, local contrast preservation and clean-risk-constrained operating points on both domains. A systematic comparison to the closest risk-controlled and selective-restoration methods is outstanding. Priority remains unverified.

## Methods and results plan

1. Explain the bounded multiplicative field, additive veil and local residual. The decomposition is non-identifiable from one image. A saturated signal need not contain recoverable character information. Evaluate reconstruction without claiming unique physical fields.
2. Detail the visual filter, bounded detail branch, soft mixture, absolute contrast floor and 18% identity sampling. The coarse score uses field departures and estimated paper headroom. Readers remain outside inference and training.
3. Use one fixed schedule for M1 through M4. M5 shares M4 weights. Compare against the unprocessed input and retain the ineffective and detrimental settings. Model selection requires the full reader grid, matched image roster and qualified baselines.
4. Report exact reference errors for generated English and simplified Chinese, with whitespace WER only for English. Report Reference-Anchored Proxy-CER and Proxy Clean-Regression for real data with anchor coverage. Report blanks separately. Average matched seeds within document groups before 10,000 paired bootstrap draws.
5. Separate calibration from confirmation. Clopper–Pearson limits are per reader and seed for initially correct fields. Field dependence within a page can make the binomial approximation optimistic. Include page-cluster sensitivity checks. Calibration on VAL alone cannot establish out-of-sample safety.
6. Include the four figures and five tables only when their captions match the measurements. An engineering fixture does not measure page latency. Do not report any sealed panel as a failed model or an observed zero.

## Rebuttal Defense Notes

1. **Human labels.** Generated reference text is exact by construction. For real pages, correlated OCR errors and selecting high-confidence regions can bias coverage. Keep both denominators, rejection counts and reader-specific changes. Avoid claims of human transcription accuracy.
2. **Synthetic realism.** The five levels are controlled interventions with blur, noise, shadow and a clipped veil. They cannot substitute for real reflections, camera processing or cast shadows. Claims across domains require both licensed held-out sets.
3. **Recent baselines.** Use revision-pinned source, actual matched checkpoints and recorded budgets. An estimated training shortfall cannot count as defeating a competing network. Recheck relevant new work before submission.
4. **Trivial abstention.** Compare identity, ungated refinement and the full grid. Require recovery at levels 3–5, one-sided risk bounds on clean fields and separate image quality. Returning the input everywhere achieves no recovery.
5. **Selection bias.** Exclude legacy groups, retain complete attempt logs, average seeds by group and forbid repeated use of confirmatory data. The VAL grid is exploratory. The independent one-shot freeze remains mandatory.
