# DiWaM 2.1 · RG-DIPR

Read the [Vietnamese progress report](advance_v2/MASTER_STATUS_V2_1.md), [locked protocol](advance_v2/locks/protocol_v2.1.json), [evidence matrix](advance_v2/CLAIM_EVIDENCE_MATRIX_V2_1.csv), [development ledger](advance_v2/ALL_DEV_RUNS.csv) and [RTX 3050 runbook](advance_v2/LOCAL_RTX3050_RUNBOOK.md).

Only numerical evidence, code, locks and paper assets are public. DocHighlight is restricted to noncommercial research under the [rights register](advance_v2/RIGHTS.md). The private companion archive is supplied separately to the author. Historical v2.0 material is preserved at commit `acb21e3`. Legacy unversioned score files, the asymmetric diagnostic and papers under the old paths are separate from the v2.1 evidence under `advance_v2/metrics/lean`.

## Reproduce the analysis

Use Python 3.12 and the packages in `advance_v2/replay_requirements.txt`. From a clean checkout run `bash src/advance_v2_replay.sh`. It verifies SHA-256 before and after the numerical replay, grouping, paired confidence intervals, the L0 exact-loss bounds and the scope of partial panels. It checks hashes of figures and model receipts. It does not download data, execute models, verify private weight bytes or evaluate TEST.

## Continue private development

The existing Linux DiWaM workspace uses `DIWAM_V1` and `RG_PRIVATE` as described in the earlier archive. The retriable CPU queue is `bash src/queue_rgdipr.sh`. Start it only when existing workers have stopped. It reuses per-page numerical checkpoints and completed fits. To refresh a snapshot while workers run, use `python src/rg21_report.py` with the project environment active. Review the evidence and rebuild `SHA256SUMS` with `python src/rg21_audit.py --manifest` before release. Linux tasks never evaluate either holdout.

## Local confirmation

Use the three steps in the runbook. The Windows coordinator verifies input hashes, fits three independent NAFNet models and re-evaluates VAL, including lightweight arms, to avoid mixing platforms when selecting thresholds. It fails closed if the safety, coverage or quality checks fail. Preserve the private one-shot receipt and do not create a fresh checkout or reset the private directory to repeat a consumed evaluation.
