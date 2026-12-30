# v2.0 OCR diagnostic on the original VAL layout

This is a diagnostic of the original, asymmetric input. It cannot calibrate v2.1.
The CP95 column is one-sided and appears only for complete L0. With incomplete coverage, the best possible final upper bound assumes zero additional losses. It can reject, never certify. Limits are 4/2074 (PP) and 6/2376 (Tess).
Positive gains equal Input minus output, expressed as proportions. English whitespace WER only. Intervals require all 120 paired pages, 10,000 page bootstrap draws.

|Reader|Method|L0 pages|Lost|Best possible CP95|Safety|L3 / L4 / L5 pages|
|---|---|---:|---:|---:|---|---|
|PP|Input|120|0|0.14434%|PASS|120 / 120 / 120|
|PP|CLAHE|25|2|0.30324%|PENDING|0 / 0 / 0|
|PP|R6|24|1|0.22852%|PENDING|0 / 0 / 0|
|PP|R6Combined|24|1|0.22852%|PENDING|0 / 0 / 0|
|PP|M4|57|1|0.22852%|PENDING|0 / 0 / 0|
|PP|M5_32_-1|57|1|0.22852%|PENDING|0 / 0 / 0|
|PP|M5_32_0.04|57|0|0.14434%|PENDING|0 / 0 / 0|
|PP|M5_32_0.12|57|0|0.14434%|PENDING|0 / 0 / 0|
|PP|M5_32_0.28|57|0|0.14434%|PENDING|0 / 0 / 0|
|PP|M5_32_0.6|57|0|0.14434%|PENDING|0 / 0 / 0|
|PP|M5_64_-1|57|1|0.22852%|PENDING|0 / 0 / 0|
|PP|M5_64_0.04|56|0|0.14434%|PENDING|0 / 0 / 0|
|PP|M5_64_0.12|56|0|0.14434%|PENDING|0 / 0 / 0|
|PP|M5_64_0.28|56|0|0.14434%|PENDING|0 / 0 / 0|
|PP|M5_64_0.6|56|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_R6Combined_32_-1|24|1|0.22852%|PENDING|0 / 0 / 0|
|PP|wrap_CLAHE_32_-1|24|2|0.30324%|PENDING|0 / 0 / 0|
|PP|wrap_R6Combined_32_0.04|24|1|0.22852%|PENDING|0 / 0 / 0|
|PP|wrap_CLAHE_32_0.04|24|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_R6Combined_32_0.12|24|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_CLAHE_32_0.12|24|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_R6Combined_32_0.28|24|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_CLAHE_32_0.28|24|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_R6Combined_32_0.6|24|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_CLAHE_32_0.6|24|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_R6Combined_64_-1|24|1|0.22852%|PENDING|0 / 0 / 0|
|PP|wrap_CLAHE_64_-1|24|2|0.30324%|PENDING|0 / 0 / 0|
|PP|wrap_R6Combined_64_0.04|24|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_CLAHE_64_0.04|24|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_R6Combined_64_0.12|24|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_CLAHE_64_0.12|24|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_R6Combined_64_0.28|24|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_CLAHE_64_0.28|24|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_R6Combined_64_0.6|24|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_CLAHE_64_0.6|24|0|0.14434%|PENDING|0 / 0 / 0|
|Tess|Input|120|0|0.12600%|PASS|120 / 120 / 120|
|Tess|CLAHE|56|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|R6|56|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|R6Combined|55|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|M4|57|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|M5_32_-1|57|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|M5_32_0.04|57|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|M5_32_0.12|57|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|M5_32_0.28|57|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|M5_32_0.6|57|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|M5_64_-1|57|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|M5_64_0.04|56|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|M5_64_0.12|56|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|M5_64_0.28|56|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|M5_64_0.6|56|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|wrap_R6Combined_32_-1|55|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|wrap_CLAHE_32_-1|55|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|wrap_R6Combined_32_0.04|55|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|wrap_CLAHE_32_0.04|55|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|wrap_R6Combined_32_0.12|55|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|wrap_CLAHE_32_0.12|55|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|wrap_R6Combined_32_0.28|55|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|wrap_CLAHE_32_0.28|55|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|wrap_R6Combined_32_0.6|55|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|wrap_CLAHE_32_0.6|55|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|wrap_R6Combined_64_-1|55|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|wrap_CLAHE_64_-1|55|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|wrap_R6Combined_64_0.04|55|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|wrap_CLAHE_64_0.04|55|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|wrap_R6Combined_64_0.12|55|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|wrap_CLAHE_64_0.12|55|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|wrap_R6Combined_64_0.28|55|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|wrap_CLAHE_64_0.28|55|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|wrap_R6Combined_64_0.6|55|0|0.12600%|PENDING|0 / 0 / 0|
|Tess|wrap_CLAHE_64_0.6|55|0|0.12600%|PENDING|0 / 0 / 0|
