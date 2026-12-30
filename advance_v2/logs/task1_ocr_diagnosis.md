# v2.0 OCR diagnostic on the original VAL layout

This is a diagnostic of the original, asymmetric input. It cannot calibrate v2.1.
The CP95 column is one-sided and appears only for complete L0. With incomplete coverage, the best possible final upper bound assumes zero additional losses. It can reject, never certify. Limits are 4/2074 (PP) and 6/2376 (Tess).
Positive gains equal Input minus output, expressed as proportions. English whitespace WER only. Intervals require all 120 paired pages, 10,000 page bootstrap draws.

|Reader|Method|L0 pages|Lost|Best possible CP95|Safety|L3 / L4 / L5 pages|
|---|---|---:|---:|---:|---|---|
|PP|Input|120|0|0.14434%|PASS|120 / 120 / 120|
|PP|CLAHE|82|8|0.69490%|FAIL|0 / 0 / 0|
|PP|R6|82|4|0.44080%|PENDING|0 / 0 / 0|
|PP|R6Combined|82|4|0.44080%|PENDING|0 / 0 / 0|
|PP|M4|82|2|0.30324%|PENDING|0 / 0 / 0|
|PP|M5_32_-1|82|2|0.30324%|PENDING|0 / 0 / 0|
|PP|M5_32_0.04|82|1|0.22852%|PENDING|0 / 0 / 0|
|PP|M5_32_0.12|81|0|0.14434%|PENDING|0 / 0 / 0|
|PP|M5_32_0.28|81|0|0.14434%|PENDING|0 / 0 / 0|
|PP|M5_32_0.6|81|0|0.14434%|PENDING|0 / 0 / 0|
|PP|M5_64_-1|81|2|0.30324%|PENDING|0 / 0 / 0|
|PP|M5_64_0.04|81|1|0.22852%|PENDING|0 / 0 / 0|
|PP|M5_64_0.12|81|0|0.14434%|PENDING|0 / 0 / 0|
|PP|M5_64_0.28|81|0|0.14434%|PENDING|0 / 0 / 0|
|PP|M5_64_0.6|81|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_R6Combined_32_-1|81|4|0.44080%|PENDING|0 / 0 / 0|
|PP|wrap_CLAHE_32_-1|81|7|0.63301%|FAIL|0 / 0 / 0|
|PP|wrap_R6Combined_32_0.04|81|4|0.44080%|PENDING|0 / 0 / 0|
|PP|wrap_CLAHE_32_0.04|81|1|0.22852%|PENDING|0 / 0 / 0|
|PP|wrap_R6Combined_32_0.12|81|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_CLAHE_32_0.12|81|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_R6Combined_32_0.28|81|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_CLAHE_32_0.28|81|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_R6Combined_32_0.6|81|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_CLAHE_32_0.6|81|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_R6Combined_64_-1|81|4|0.44080%|PENDING|0 / 0 / 0|
|PP|wrap_CLAHE_64_-1|81|7|0.63301%|FAIL|0 / 0 / 0|
|PP|wrap_R6Combined_64_0.04|81|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_CLAHE_64_0.04|81|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_R6Combined_64_0.12|81|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_CLAHE_64_0.12|81|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_R6Combined_64_0.28|81|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_CLAHE_64_0.28|81|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_R6Combined_64_0.6|81|0|0.14434%|PENDING|0 / 0 / 0|
|PP|wrap_CLAHE_64_0.6|81|0|0.14434%|PENDING|0 / 0 / 0|
|Tess|Input|120|0|0.12600%|PASS|120 / 120 / 120|
|Tess|CLAHE|120|1|0.19950%|PASS|12 / 0 / 0|
|Tess|R6|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|R6Combined|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|M4|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|M5_32_-1|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|M5_32_0.04|120|1|0.19950%|PASS|12 / 0 / 0|
|Tess|M5_32_0.12|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|M5_32_0.28|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|M5_32_0.6|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|M5_64_-1|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|M5_64_0.04|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|M5_64_0.12|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|M5_64_0.28|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|M5_64_0.6|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|wrap_R6Combined_32_-1|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|wrap_CLAHE_32_-1|120|1|0.19950%|PASS|12 / 0 / 0|
|Tess|wrap_R6Combined_32_0.04|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|wrap_CLAHE_32_0.04|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|wrap_R6Combined_32_0.12|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|wrap_CLAHE_32_0.12|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|wrap_R6Combined_32_0.28|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|wrap_CLAHE_32_0.28|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|wrap_R6Combined_32_0.6|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|wrap_CLAHE_32_0.6|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|wrap_R6Combined_64_-1|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|wrap_CLAHE_64_-1|120|1|0.19950%|PASS|12 / 0 / 0|
|Tess|wrap_R6Combined_64_0.04|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|wrap_CLAHE_64_0.04|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|wrap_R6Combined_64_0.12|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|wrap_CLAHE_64_0.12|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|wrap_R6Combined_64_0.28|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|wrap_CLAHE_64_0.28|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|wrap_R6Combined_64_0.6|120|0|0.12600%|PASS|12 / 0 / 0|
|Tess|wrap_CLAHE_64_0.6|120|0|0.12600%|PASS|12 / 0 / 0|
