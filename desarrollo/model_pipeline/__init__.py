"""PRONOSEQ model pipeline: seasonal split, imputation and XGBoost training.

Post-processing stage that runs AFTER ``dataset-build``:

1. ``prepare`` — cuts ``data/curado/PRONOSEQ_dataset.csv`` into the three seasonal
   datasets (NDJF/MAMJ/JASO), imputes interior gaps, drops the unobserved tail and
   writes per-season train/test CSVs (last ``TEST_YEARS_N`` season-years held out).
2. ``train`` — per season: Optuna hyperparameter search for XGBoost with a
   leave-one-month-out temporal CV, weighted-threshold selection on out-of-fold
   predictions, final fit and a single test evaluation.

Both stages are cached (hash of the upstream artifact) so re-running is a no-op
unless the data changed or ``--force`` is passed.
"""
