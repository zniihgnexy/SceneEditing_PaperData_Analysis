#!/usr/bin/env python3
# Count datasets and benchmarks from papers in the past 3 years (2023-2025)

import pandas as pd
from pathlib import Path

excel_file = '../../data/thesis_362_final.xlsx'
output_dir = Path('../../analysis_results_final/8_advanced_categorical')
output_dir.mkdir(parents=True, exist_ok=True)

print("Loading data...")
df = pd.read_excel(excel_file)

df['Year'] = pd.to_numeric(df['Year'], errors='coerce')
df_recent = df[df['Year'] >= 2023].copy()

print(f"Total papers from 2023-2025: {len(df_recent)}")

dataset_counts = {}
benchmark_counts = {}

for idx, row in df_recent.iterrows():
    datasets_str = row.get('Dataset', '')
    if pd.notna(datasets_str) and str(datasets_str).strip():
        datasets = [d.strip() for d in str(datasets_str).split(';')]
        for ds in datasets:
            if ds:
                dataset_counts[ds] = dataset_counts.get(ds, 0) + 1

    benchmarks_str = row.get('Benchmark', '')
    if pd.notna(benchmarks_str) and str(benchmarks_str).strip():
        benchmarks = [b.strip() for b in str(benchmarks_str).split(';')]
        for bm in benchmarks:
            if bm:
                benchmark_counts[bm] = benchmark_counts.get(bm, 0) + 1

dataset_list = sorted(dataset_counts.items(), key=lambda x: x[0].lower())
benchmark_list = sorted(benchmark_counts.items(), key=lambda x: x[0].lower())

dataset_df = pd.DataFrame(dataset_list, columns=['Dataset', 'Count'])
benchmark_df = pd.DataFrame(benchmark_list, columns=['Benchmark', 'Count'])

dataset_df.to_csv(output_dir / 'recent_datasets_count.csv', index=False)
benchmark_df.to_csv(output_dir / 'recent_benchmarks_count.csv', index=False)

print(f"\nDatasets (2023-2025): {len(dataset_list)} unique datasets")
print(f"Benchmarks (2023-2025): {len(benchmark_list)} unique benchmarks")

print("\nTop 10 Datasets:")
top_datasets = sorted(dataset_counts.items(), key=lambda x: x[1], reverse=True)[:10]
for name, count in top_datasets:
    print(f"  {name}: {count}")

print("\nTop 10 Benchmarks:")
top_benchmarks = sorted(benchmark_counts.items(), key=lambda x: x[1], reverse=True)[:10]
for name, count in top_benchmarks:
    print(f"  {name}: {count}")

print(f"\nResults saved to:")
print(f"  {output_dir / 'recent_datasets_count.csv'}")
print(f"  {output_dir / 'recent_benchmarks_count.csv'}")
