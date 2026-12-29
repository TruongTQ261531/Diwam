# DiWaM v2 · RG-DIPR

The development branch starts at `6c600f6`. See the [Vietnamese status report](advance_v2/MASTER_STATUS_V2.md), [protocol](advance_v2/locks/protocol_v2.json), [evidence](advance_v2/CLAIM_EVIDENCE_MATRIX_V2.csv), [permissions](advance_v2/RIGHTS.md) and [attempt ledger](advance_v2/ALL_DEV_RUNS.csv). Previous work is documented in [DIWAM_STATUS.md](DIWAM_STATUS.md).

## Public statistical replay

Use CPython 3.12 on Linux, the versions in `advance_v2/replay_requirements.txt` and Matplotlib's bundled DejaVu fonts. Run `bash src/advance_v2_replay.sh` from a clean snapshot. It audits the manifests, checks the development gates, recomputes the numerical summaries, intervals, figures, tables and report, and compares SHA-256 before and after. There is no network or private image access in replay. SHA-256 covers this branch's research payload, excluding the manifest itself and inherited project files.

## Private computation

In the original DiWaM environment, activate the existing virtual environment and run `bash src/queue_rgdipr.sh`. Set `DIWAM_V1` to the private sibling DiWaM folder if the default path differs. The default `RG_PRIVATE` is its `private/v2` folder. Acquisition and the private archive require the existing DiWaM V1 manifests, checked index, traineddata, RAR reader, SSIM extension and digital master package. This public release contains no such third-party assets. Do not route private files into this checkout.

The queue uses the original CPU Torch 2.9.1, torchvision 0.24.1, einops 0.8.1, LPIPS 0.1.4, Tesseract 5.5, Poppler and the already provisioned DejaVu Sans and Noto CJK fonts. PaddleOCR 3.7.0 and PaddlePaddle 3.2.2 use a separate environment at `$RG_PRIVATE/ocr`. The hash-checked downloader reads only approved training ranges. Original third-party code and weights stay private. The last completed private page and optimizer state are reused.

Step 4 is a prerequisite check only in this release. There is no authorized SD7K image release available to this workspace and there is no qualified three-seed freeze. No path in this queue opens a TEST image. The publication assets show only available measurements and mark missing evidence explicitly.
