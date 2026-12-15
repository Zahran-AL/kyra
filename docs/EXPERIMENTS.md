# FaceNet on DigiFace-1M

**FP32 was faster in every pass on the Ryzen 7 5700U.** Mixed INT8 reduced storage by 69.53 MB (74.0%) and raised mean single-image latency by 14.36 ms (79.4%). For this CPU, prefer FP32 when latency matters. The smaller graph is useful when storage is the binding constraint.

Run `9ec4129b-6c1f-4459-86fc-f095fe5ec028` evaluated 500 genuine and 500 impostor pairs. Each variant used its own validation cutoff for the primary comparison.

| ONNX model | Size (MB) | Mean (ms) | Median (ms) | P95 (ms) | Cutoff | Accuracy | FAR | FRR | ROC-AUC | EER |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| FP32 | 93.96 | 18.10 | 17.36 | 23.23 | 0.406007 | 89.8% | 4.4% | 16.0% | 0.9572 | 10.0% |
| Mixed INT8 | 24.43 | 32.46 | 31.55 | 38.57 | 0.383416 | 89.8% | 6.2% | 14.2% | 0.9531 | 10.8% |

## What equal accuracy hides

Each model classified 898 of 1,000 pairs correctly. INT8 accepted nine more impostor pairs and rejected nine fewer genuine pairs. This matters whenever the two errors have different costs. The validation objective weights the rates equally.

| Operating point | True accepts | True rejects | False accepts | False rejects | Accuracy | FAR | FRR |
|---|---:|---:|---:|---:|---:|---:|---:|
| FP32 at FP32 cutoff | 420 | 478 | 22 | 80 | 89.8% | 4.4% | 16.0% |
| INT8 at INT8 cutoff | 429 | 469 | 31 | 71 | 89.8% | 6.2% | 14.2% |
| INT8 at FP32 cutoff | 414 | 478 | 22 | 86 | 89.2% | 4.4% | 17.2% |

At the common cutoff, INT8 introduced six additional false rejections in aggregate. Its ROC-AUC was also lower by 0.0041. This sample does not establish statistical equivalence. The cutoffs are experimental and do not change the API default.

| Mean milliseconds per image | Pass 1 | Pass 2 | Pass 3 | Pass 4 |
|---|---:|---:|---:|---:|
| FP32 | 18.13 | 18.12 | 18.09 | 18.07 |
| Mixed INT8 | 31.97 | 31.87 | 33.15 | 32.86 |

## Source and permitted use

Bae et al., [DigiFace-1M: 1 Million Digital Face Images for Face Recognition](https://microsoft.github.io/DigiFace1M/), WACV 2023. The [official repository](https://github.com/microsoft/DigiFace1M) publishes computer-rendered faces grouped by synthetic identity. Microsoft’s [Research Use of Data Agreement v1.0](https://github.com/microsoft/DigiFace1M/blob/main/LICENSE) limits use to non-commercial computational research. Keep the data, derived model and results out of commercial offerings. The repository includes aggregate evaluation results and timings only.

The runner reads [part 1 of the 72-view collection](https://facesyntheticspubwedata.z6.web.core.windows.net/wacv-2023/subjects_0-1999_72_imgs.zip) using HTTP ranges. It checks the archive ETag and length, reads ZIP members with CRC verification and keeps images and embeddings in memory. The benchmark JSON records the checkpoint hash, archive version and a digest over the ordered preprocessed tensors. An archive version change requires a new provenance check.

## Sampling and exclusions

Use the first 80 distinct identity folders in ZIP physical order, a convenience sample. Within each folder, NumPy default_rng(42) permutes all 72 members. Accept the first five that pass the same preprocessing as the API. Check candidate image bytes for duplicates across the run. No identity appears in two splits.

| Partition | Identities in archive order | Accepted images | Genuine pairs | Impostor pairs |
|---|---:|---:|---:|---:|
| Calibration | First 10 | 50 | — | — |
| Threshold validation | Next 20 | 100 | 200 | 200 |
| Held-out test | Last 50 of the 80 | 250 | 500 | 500 |

The pipeline accepted 400 of 421 attempted views. It skipped 21 (4.99%) after image or face validation and took the next seeded candidate. Metrics are conditional on successful preprocessing. These exclusions are separate from false rejections by the verifier.

Each identity contributes all ten unordered pairs of its five views. For impostors, arrange identities in a ring within each split. Compare view j to views j and (j + 1) mod 5 of the next identity. This gives 1,000 unique test pairs. Each test image appears four times in each class. The negative pairs cover only 50 distinct identity combinations. Reuse of images makes pairs dependent.

## Inference and evaluation

- Apply EXIF orientation and RGB conversion. MTCNN uses the existing 0.6/0.7/0.9 detector thresholds and requires exactly one face. Fit five landmarks with OpenCV, resample to 160×160 and standardize by (pixel − 127.5)/128. The detector settings were frozen before this run.
- Export the VGGFace2 InceptionResnetV1 encoder in evaluation mode at ONNX opset 17. Check graph validity and compare 512-dimensional FP32 outputs with PyTorch on the 50 calibration views. Maximum absolute deviation was 1.42 × 10⁻⁷ against a 10⁻⁴ tolerance.
- Apply ONNX Runtime static MinMax calibration with signed INT8 activations and per-channel signed weights in QDQ format. The quantizer recommended additional preprocessing. Both graphs passed ONNX checker. Both inputs to 132/132 Conv and 1/1 MatMul nodes passed through DequantizeLinear. No Gemm nodes were present. Graph coverage cannot establish actual CPU kernel precision.
- Accept a cosine score at or above the cutoff. For each model, minimize validation FAR + FRR over midpoints of adjacent distinct scores plus −1 and 1, taking the lowest tied cutoff. Freeze both thresholds before test inference. Also evaluate both models at the FP32 cutoff.
- Compute accuracy over all 1,000 test pairs. FAR divides false accepts by 500 impostors and FRR divides false rejects by 500 genuine pairs. Calculate ROC-AUC from continuous scores and interpolate EER at the zero crossing of FAR − FRR.
- Use ONNX Runtime 1.21.1 CPUExecutionProvider, four intra-op threads and batch one on Windows x64, AMD Ryzen 7 5700U with 16 logical processors. After validation, warm each encoder with ten calls. Time four passes over the same 250 images per model. Reset the seed to 42 for timing permutations, use identical order for both models within a pass and alternate which model goes first. Use the first pass for scores. Timing covers Python dispatch, encoder inference and output checks. It excludes decoding, detection, alignment, pair scoring, network and SQL.

## Reproduction

After [setup and checkpoint installation](../README.md#weights), run the following from the repository root with the virtual environment active. Review the license before using the data.

```powershell
python -m experiments.digiface
python -m pytest -q tests/test_digiface.py tests/test_evaluate.py
```

The runner writes isolated graphs to ignored `models/digiface/` and replaces the current [benchmark JSON](../results/benchmark.json), [model summary](../results/benchmark.csv) and [single-image timings](../results/latency.csv). It leaves the API weights, interactive threshold and PostgreSQL history unchanged. Refresh the Benchmark page to see the latest report. Hardware load and scheduling affect latency.

## Limits

The dataset is synthetic, the sample is narrow and the class balance is artificial. The results do not estimate customer acceptance, real-world verification accuracy, demographic fairness or spoof resistance. A subsequent study should include more identity combinations, broader calibration, repeated hardware trials and independent authorized capture data.

## Other workflows

The [earlier 16-pair pilot](https://github.com/Zahran-AL/kyra/blob/f3d0b38cf710e5047a78ee27e76b5780b7550874/docs/EXPERIMENTS.md) used a different protocol. Its timings should not be pooled with this run. The following instructions apply only to the original runner.

For a new authorized dataset, use a local JSON manifest. The outer groups are identities and each inner array holds two distinct image paths relative to the manifest. Supply non-overlapping identities across splits. File duplication is checked by SHA-256. Identity independence and authorization must be established by the curator. Use anonymous filenames and a non-sensitive source description. Only the description is included in reports.

```json
{
  "source": "Replace with authorized source and sampling procedure",
  "splits": {
    "calibration": [["a1.jpg","a2.jpg"],["b1.jpg","b2.jpg"]],
    "validation": [["c1.jpg","c2.jpg"],["d1.jpg","d2.jpg"]],
    "test": [["e1.jpg","e2.jpg"],["f1.jpg","f2.jpg"]]
  }
}
```

Use 23–31 test identities for 529–961 comparisons, with larger independent calibration and validation sets. This exhaustive design has many more negatives than positives. Report the class counts and error rates alongside accuracy. A larger study should use multiple genuine views, group uncertainty by identity and test across devices. No real customer images are needed.

```powershell
python -m experiments.benchmark --manifest data/manifest.json --persist
python -m analytics.export_excel
```

Stop the API before rebuilding model files. Archive prior aggregate outputs if needed. The benchmark replaces ONNX files and current reports, and --persist appends a new run with a unique ID. Restart the API to refresh cached encoders. The API threshold is configured separately and does not silently adopt pilot cutoffs.
