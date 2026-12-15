# Does quantization help this CPU?

The recorded run reduced ONNX storage by 74.0% but increased mean single-image latency by 9.3%. The measurements favor FP32 for speed on this run. No population accuracy conclusion is justified.

## Inputs and independence

Run 514dd0a3-968e-439d-ab63-236fa3fde896 used a generated square contact sheet, four rows of four synthetic adult portraits. Adjacent columns 1–2 and 3–4 were prompted as two views of the same fictional person, neutral and smiling. These are intended labels, without independent identity evidence. Row 1 provided four calibration images, row 2 provided two validation identities, rows 3–4 provided four test identities. No images or embeddings are bundled. The preprocessed input digest in the JSON identifies this run. Generating a different sheet will change the inputs.

Every first view is compared to every second view in its own split. The four validation pairs contain two genuine and two impostor pairs. The 16 test pairs contain four genuine and twelve impostor pairs. Pairs share images. One false rejection would change FRR by 25 percentage points. The sheet is small, clean and generated together. It cannot establish robustness to lighting, devices, demographic differences, spoofing or real identity variation.

The initial MTCNN run returned a small second detection (confidence 0.745) alongside a 0.999999 detection on tile 12. The final-stage confidence threshold was increased from 0.7 to 0.9 for all images, including the API. This inspection of a test tile makes the pilot exploratory. Freeze detection on separate development data before a confirmatory test. A stricter cutoff can miss secondary faces. Detection failures abort the run instead of silently dropping samples.

## Procedure

1. Decode JPEG/PNG, apply EXIF orientation, downscale to at most 1024 px per side and detect with MTCNN at 0.6/0.7/0.9. Fit a partial affine transform to five landmarks. OpenCV samples a 160×160 RGB crop. Standardize by (pixel − 127.5)/128 and convert to contiguous float32 NCHW.
2. Load the VGGFace2 InceptionResnetV1 checkpoint in evaluation mode. Export the 512-dimensional encoder with opset 17 and batch one. ONNX checker passed. Maximum absolute difference from PyTorch across the four calibration views was 1.21e−7 against a 1e−4 tolerance.
3. Use ONNX Runtime static MinMax calibration, signed INT8 activations and per-channel signed weights in QDQ format for Conv, Gemm and MatMul. Quantization emitted a preprocessing recommendation. Graph inspection found both inputs coming from DequantizeLinear on 132/132 Conv and 1/1 MatMul nodes. There were no Gemm nodes. Other operations can remain floating point. No kernel profiling was done.
4. Minimize validation FAR + FRR over adjacent score midpoints and endpoints, taking the lowest tied threshold. Accept cosine ≥ cutoff. Compare independent cutoffs and a common FP32 cutoff. Accuracy counts correct pairs, FAR divides false accepts by impostors, FRR divides false rejects by genuine pairs. Compute ROC-AUC from scores, and interpolate FAR at the zero crossing of FAR − FRR for EER.
5. Run ORT 1.21.1 CPUExecutionProvider and PyTorch CPU with four threads on an AMD Ryzen 7 5700U, 16 logical processors, Windows x64. After scoring, warm each encoder five times, then time all eight test views five times each in identical shuffled order (NumPy seed 42). Use perf_counter_ns and include Python dispatch, tensor conversion and output validation. Exclude detection, model loading, disk and SQL. Measure the paired database timings separately with two forward calls. Latencies depend on background load and run order. PyTorch file size includes the unused classifier. Both ONNX files omit it.

## Results and replication

See [raw timings](../results/latency.csv), [metrics](../results/benchmark.csv) and [configuration](../results/benchmark.json). FP32 and mixed INT8 both classified all 16 intended labels correctly under both thresholds. The storage hypothesis was supported, speedup was not observed, and accuracy preservation remains unresolved.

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

Use 23–31 test identities for 529–961 comparisons, with larger independent calibration and validation sets. This exhaustive design has many more negatives than positives. Report the class counts and error rates alongside accuracy. A larger study should use multiple genuine views, group uncertainty by identity and test across devices. No authorized real corpus was supplied.

```powershell
python -m experiments.benchmark --manifest data/manifest.json --persist
python -m analytics.export_excel
```

Stop the API before rebuilding model files. Archive prior aggregate outputs if needed. The benchmark replaces ONNX files and current reports, and --persist appends a new run with a unique ID. Restart the API to refresh cached encoders. The API threshold is configured separately and does not silently adopt pilot cutoffs.
