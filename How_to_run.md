# How to Run

## Quick Start

Run these 3 scripts in order to generate all analysis results:

```bash
python3 regenerate_analysis.py
python3 analyze_datasets_benchmarks.py
python3 advanced_analysis.py
```

## What You Get

All results go to `analysis_results_final/` with 9 folders:

1. **1_basic_statistics/** - Category distribution, papers per year, top venues, citations
2. **2_cooccurrence_analysis/** - How categories appear together
3. **3_correlation_association/** - Correlation matrix, chi-square tests
4. **4_temporal_analysis/** - Trends over time, growth rates
5. **5_clustering_patterns/** - PCA, dendrograms, paper archetypes
6. **6_citation_impact/** - Citation stats by category, year, venue
7. **7_dataset_benchmark_infrastructure/** - Dataset/benchmark usage analysis
8. **8_advanced_categorical/** - Advanced stats, regressions, clustering
9. **9_final_datasets_benchmarks/** - Cleaned dataset/benchmark tables (2023-2025)

**Total:** 120 files (69 CSV + 43 PNG + 2 TXT + 2 JSON + 4 MD)

Check `analysis_results_final/ANALYSIS_SUMMARY.md` for full summary.
