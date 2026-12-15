# VerifiKYC Power BI report

Open [VerifiKYC.pbip](VerifiKYC.pbip) in a recent Power BI Desktop for Windows. Keep the .pbip file and both sibling folders together. Enable Power BI project and enhanced report format support in Desktop’s preview settings if your version requires it. Select **Home → Refresh** to load the included snapshot. The project contains no data cache. If Desktop is unavailable, open [Preview.html](Preview.html) in a browser. It is an offline HTML companion with a working model filter, not a capture of the Power BI engine.

| Page | What to check after refresh |
|---|---|
| Verification Overview | 50 comparisons, 14 verified, 36 rejected, 28% acceptance. All 48 labeled comparisons came from the earlier 16-pair pilot run on three models. Both uploads have unknown labels. Selecting FP32 should show 18 attempts and 6 accepted. |
| Model Performance | The same 1,000 DigiFace pairs per model, split evenly between genuine and impostor pairs. Each model achieved 89.8% accuracy at its own cutoff. Mean latency was 18.10 ms for FP32 and 32.46 ms for mixed INT8. The final table also shows accuracy at the shared FP32 cutoff. |

The two pages use independent tables. A history selection cannot change the test set. The history chart bins cosine scores in increments of 0.1, with the upper bound excluded except at 1.0. The benchmark excluded 21 candidate views during preprocessing across all splits. These are separate from verification errors. Use the [experiment report](../../docs/EXPERIMENTS.md) for methodology and the non-commercial research restriction.

## Refresh from local files

1. From the repository root, run `python -m analytics.export_excel` with the migrated PostgreSQL database running and the DigiFace benchmark results in place. Use `python -m analytics.verify_exports` to check the saved results against the README.
2. In Desktop, use **Transform data → Edit parameters**. Change **DataFolder** from `Snapshot` to the absolute path of `results\private` without a trailing slash. That folder must contain both `Verifications.csv` and `Evaluation.csv` from the current exporter. Apply changes and refresh.
3. Power Query groups history by model, decision and score band before loading. Only counts enter the history table. The evaluation query reads the two model summaries. No data is sent to an external service. Keep the folder path, Desktop caches and any saved PBIX local. Restore `Snapshot` before sharing the project.

The project and HTML preview include the aggregate counts and model metrics from the saved run. Changing DataFolder refreshes the Desktop model only. The browser preview stays on the recorded snapshot.

## Verification and file format

This is an editable [Power BI report project](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-report) with a [local semantic model](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-dataset). The report definitions passed Microsoft JSON schema validation, the model loaded and serialized with Microsoft Analysis Services TOM, and the M expressions parsed with Microsoft's Power Query parser. Run `python -m pytest tests/test_powerbi.py -q` for snapshot, field and layout checks. Desktop was unavailable on the build host. Native rendering, refresh and DAX execution still need verification in Desktop. No PBIX is included.

## Optional manual import

For the 1,000-pair benchmark alone, import [Evaluation.csv](Evaluation.csv) with Get data → Text/CSV. The two rows describe FP32 and mixed INT8 on the **same** 500 genuine and 500 impostor pairs. Use Max of pairs for the test-set size. Summing across models would double-count the pairs. DigiFace-1M is synthetic and restricted to non-commercial research.

For local history as well, run `python -m analytics.export_excel` after migrations. Choose Get data → Excel workbook → results/verification_analytics.xlsx. Select all four sheets, promote headers if needed and choose Transform Data. Alternatively import the matching UTF-8 CSV files in results/private using comma delimiters and English (United States) decimal parsing. Refresh after regenerating. Keep the workbook and any PBIX local.

Run `python -m analytics.verify_exports` from the project root to compare the saved benchmark exports with the README, source metrics, class counts and latency samples. The published CSV is a snapshot. Review the aggregate fields before replacing it from results/private/Evaluation.csv. Never copy verification history into this directory.

## Data dictionary

| Table | Fields and types | Grain and interpretation |
|---|---|---|
| Verifications | id, experiment_id, pair_id (text), timestamp (UTC date/time) | One completed pair comparison. Missing experiment and pair IDs indicate uploads. A pair can recur across models. Timestamps for experiment rows are insertion times. |
| Verifications | model_type, decision (text), accepted (whole) | pytorch, fp32 or int8. VERIFIED maps to 1 and REJECTED to 0. |
| Verifications | similarity_score, threshold (decimal), inference_latency_ms (decimal) | Cosine and cutoff in [−1,1]. Time covers two encoder calls excluding detection. |
| Verifications | ground_truth, is_correct (nullable whole) | 1 for genuine or correct respectively, 0 for impostor or incorrect. Preserve blanks on unlabeled uploads. |
| ModelSummary | model_type, attempts, labeled, acceptance_rate, accuracy | All completed rows grouped by model. Counts and fractions. Use for reconciliation only. |
| PairLatency | model_type, mean_ms, median_ms, p95_ms | All logged two-image timings grouped by model. |
| Evaluation | experiment_id, model (text), pairs (whole), size_mb (decimal) | Latest offline run, one row per variant. Decimal megabytes. |
| Evaluation | mean_ms, median_ms, p95_ms | Single-image warm inference. |
| Evaluation | threshold, accuracy, far, frr, roc_auc, eer | Validation cutoff and test fractions. FAR counts accepted impostors among impostors. FRR counts rejected genuine pairs among genuine pairs. |
| Evaluation | fixed_threshold, fixed_accuracy, fixed_far, fixed_frr | Same test pairs using FP32 validation cutoff for every model. |
| Evaluation | test_genuine, test_impostor, rejected_views (whole) | Denominators for FRR and FAR respectively. The 21 excluded views span preprocessing across all three splits and are separate from pair errors. |
| Evaluation | false_accepts, false_rejects, fixed_false_accepts, fixed_false_rejects (whole) | Error counts at each model’s own cutoff and at the common FP32 cutoff. |

Keep tables independent. Disable automatic relationships to avoid many-to-many joins. Use the indicated page-local slicers. Format rates as percentages, ROC-AUC as decimal and times in ms. Avoid summing percentages across variants.

## Measures for a separate row-level import

The supplied project already defines measures for grouped History and Evaluation. Use these alternatives only when building a separate report directly from the row-level Verifications export.

```dax
Attempts = COUNTROWS(Verifications)
Accepted = SUM(Verifications[accepted])
Acceptance Rate = DIVIDE([Accepted], [Attempts])
Labeled = COUNT(Verifications[is_correct])
Labeled Accuracy = DIVIDE(SUM(Verifications[is_correct]), [Labeled])
Mean Pair ms = AVERAGE(Verifications[inference_latency_ms])
P95 Pair ms = PERCENTILE.INC(Verifications, Verifications[inference_latency_ms], 0.95)
```

## Suggested layout for manual import

1. **Verification Overview**. Use 16:9. Place model_type and experiment_id slicers at the top. Use four cards for attempts, acceptance, labeled count and labeled accuracy. Put a column chart of attempts by decision beside a histogram of similarity_score with 0.05 bins. Add a footer explaining that invalid requests are excluded, blank accuracy means no labels and experiment comparisons count once per model.
2. **Model Performance**. Use Evaluation only. Show experiment_id and pairs, filter model to fp32 and int8, then plot size_mb and clustered mean_ms versus p95_ms by model. Below, show a matrix of accuracy, far, frr, roc_auc and eer and a scatter of mean_ms against accuracy with model as legend. Use Max per variant. Include threshold and fixed_accuracy in tooltips. Label the included DigiFace-1M run as synthetic, non-commercial research.

The DigiFace runner exports aggregate metrics without inserting pair records. For runs saved with --persist, reconcile by filtering Verifications to the Evaluation experiment_id. Each model should have the same count as pairs and matching labeled accuracy. Upload-only rows must leave labeled accuracy blank. No PBIX was authored on this host.
