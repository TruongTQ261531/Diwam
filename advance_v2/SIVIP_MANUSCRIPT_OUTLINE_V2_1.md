# Working outline for Signal, Image and Video Processing

## Research question

Can a residual illumination estimate and a common, OCR-independent gate improve fidelity and preserve characters relative to R6Combined? Evaluate the internal method and the wrapper separately. A low latency result alone cannot establish image or reading quality.

## Material and design

Use only the pinned, noncommercial DocHighlight split and the bilingual synthetic stress test. Document the exclusions, frozen page identities, pairing heuristics, uncertainties about acquisition sessions, sRGB scaling and possible residual misalignment. Explain the symmetric L1–L5 mirror pairs and the distinction between exact text and Reference-Anchored Proxy-CER. Report coverage of reference boxes alongside Proxy Clean-Regression. The f13 example illustrates a historical failure, not a new replication.

## Methods and comparisons

Describe the random-feature ridge fit, bounded residual on a 128 × 128 grid, luminance edge blending, contrast floor, identity warmup and the smoothed gate. Contrast M1 through M4 on the same seeds, then add the VAL-selected M5. Compare gate-on and gate-off for CLAHE, R6Combined and original NAFNet. Report fixed baselines once. State different training schedules. Compare relevant prior work before claiming novelty.

## Analysis and results

Average seed differences inside the 303 real groups, then bootstrap groups 10,000 times. For synthetic recovery use matched illumination pairs. Report CP95 on initially exact fields separately per reader and seed, including the dependence caveat for fields from the same page. Keep all losses and empty recognitions. Apply multiplicity correction for secondary confirmatory claims. Show wall time, model sizes, convolution and dense-layer GFLOPs, GPU memory, unsupported devices and mixed CPU/GPU paths.

## Limitations and release

The current snapshot supports a development report. Independent confirmation, broad generalization to photographed documents and claims of state-of-the-art recognition remain unestablished. Do not publish photographs, recognized text or third-party checkpoints. Consult the status report and machine-readable evidence matrix before drafting an abstract.
