#!/usr/bin/env python3
# Generates analysis_results_final folder 7 (dataset/benchmark infrastructure)

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import networkx as nx
from scipy import stats
from collections import Counter, defaultdict
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

# Configuration
plt.rcParams['figure.figsize'] = (12, 8)
plt.rcParams['font.size'] = 10
plt.rcParams['axes.labelsize'] = 11
plt.rcParams['axes.titlesize'] = 13
plt.rcParams['xtick.labelsize'] = 9
plt.rcParams['ytick.labelsize'] = 9
plt.rcParams['legend.fontsize'] = 9
sns.set_palette("husl")

# Generic metrics that should be separated from evaluation tasks
GENERIC_METRICS = {
    'accuracy', 'precision', 'recall', 'f1', 'f1-score', 'f-measure',
    'lpips', 'ssim', 'psnr', 'mse', 'mae', 'rmse',
    'meteor', 'cider', 'bleu', 'rouge', 'spice',
    'fid', 'inception score', 'is',
    'iou', 'miou', 'ap', 'map', 'dice',
    'success rate', 'sr', 'spl', 'success weighted by path length',
    'auc', 'accuracy@k', 'top-1', 'top-5', 'top-k',
    'perplexity', 'cross-entropy', 'kl divergence',
    'chamfer distance', 'hausdorff distance',
    'trajectory length', 'tl', 'navigation error', 'ne',
    'clip score', 'clip-i', 'clip-t', 'clip similarity',
    'coherence', 'alignment', 'consistency',
    'l1 loss', 'l2 loss', 'bertscore'
}


class DatasetBenchmarkAnalysis:

    def __init__(self, excel_file, output_dir):
        self.excel_file = excel_file
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

        print(f"Loading data from {excel_file}...")
        self.df = pd.read_excel(excel_file)
        self.df = self.df[self.df['Year'].isin([2023, 2024, 2025])]
        print(f"Loaded {len(self.df)} papers")

        self.sr_cols = [col for col in self.df.columns if col.startswith('SR-')]
        self.ti_cols = [col for col in self.df.columns if col.startswith('TI-')]
        self.ad_cols = [col for col in self.df.columns if col.startswith('AD-')]
        self.se_cols = [col for col in self.df.columns if col.startswith('SE-')]
        self.all_cat_cols = self.sr_cols + self.ti_cols + self.ad_cols + self.se_cols

        print(f"Found {len(self.sr_cols)} SR, {len(self.ti_cols)} TI, "
              f"{len(self.ad_cols)} AD, {len(self.se_cols)} SE categories")

        self._preprocess_data()

    def _preprocess_data(self):
        print("\nPreprocessing datasets and benchmarks...")

        self.df['Datasets_List'] = self.df['Dataset'].apply(self.parse_entries)
        self.df['Num_Datasets'] = self.df['Datasets_List'].apply(len)

        self.df['Benchmarks_List'] = self.df['Benchmark'].apply(self.parse_entries)
        self.df['Num_Benchmarks'] = self.df['Benchmarks_List'].apply(len)

        self.df['Metrics_List'] = self.df['Benchmarks_List'].apply(
            lambda benchmarks: [b for b in benchmarks if self.is_metric(b)]
        )
        self.df['Tasks_List'] = self.df['Benchmarks_List'].apply(
            lambda benchmarks: [b for b in benchmarks if not self.is_metric(b)]
        )
        self.df['Num_Metrics'] = self.df['Metrics_List'].apply(len)
        self.df['Num_Tasks'] = self.df['Tasks_List'].apply(len)

        self.df['Has_Dataset'] = self.df['Num_Datasets'] > 0
        self.df['Has_Benchmark'] = self.df['Num_Benchmarks'] > 0
        self.df['Has_Both'] = self.df['Has_Dataset'] & self.df['Has_Benchmark']

        print(f"  Papers with datasets: {self.df['Has_Dataset'].sum()} "
              f"({self.df['Has_Dataset'].sum() / len(self.df) * 100:.1f}%)")
        print(f"  Papers with benchmarks: {self.df['Has_Benchmark'].sum()} "
              f"({self.df['Has_Benchmark'].sum() / len(self.df) * 100:.1f}%)")
        print(f"  Papers with both: {self.df['Has_Both'].sum()} "
              f"({self.df['Has_Both'].sum() / len(self.df) * 100:.1f}%)")

    @staticmethod
    def parse_entries(text):
        if pd.isna(text):
            return []
        entries = [e.strip() for e in str(text).split(';') if e.strip()]
        return entries

    @staticmethod
    def is_metric(benchmark_text):
        text_lower = benchmark_text.lower().strip()
        for metric in GENERIC_METRICS:
            if metric in text_lower:
                return True
        return False

    def create_output_dir(self):
        subdir = self.output_dir / '7_dataset_benchmark_infrastructure'
        subdir.mkdir(exist_ok=True)
        return subdir


    def basic_statistics(self):
        print()
        print("  7.1 BASIC STATISTICS & DISTRIBUTION")
        

        outdir = self.create_output_dir()

        # basic stats
        print("  Generating dataset distribution...")
        all_datasets = []
        for datasets_list in self.df['Datasets_List']:
            all_datasets.extend(datasets_list)

        dataset_counts = Counter(all_datasets)
        top_30_datasets = dataset_counts.most_common(30)

        dataset_df = pd.DataFrame(top_30_datasets, columns=['Dataset', 'Count'])
        dataset_df['Percentage'] = dataset_df['Count'] / len(self.df) * 100
        dataset_df.to_csv(outdir / 'dataset_distribution.csv', index=False)

        fig, ax = plt.subplots(figsize=(12, 10))
        datasets = dataset_df['Dataset'].values
        counts = dataset_df['Count'].values

        bars = ax.barh(range(len(datasets)), counts, color='steelblue')
        ax.set_yticks(range(len(datasets)))
        ax.set_yticklabels(datasets, fontsize=9)
        ax.set_xlabel('Number of Papers', fontsize=11)
        ax.set_title('Top 30 Most Common Datasets', fontsize=14, fontweight='bold')
        ax.grid(axis='x', alpha=0.3)
        ax.invert_yaxis()

        for i, (bar, count, pct) in enumerate(zip(bars, counts, dataset_df['Percentage'])):
            ax.text(count + 0.3, bar.get_y() + bar.get_height()/2,
                   f'{count} ({pct:.1f}%)',
                   va='center', fontsize=8)

        plt.tight_layout()
        plt.savefig(outdir / 'dataset_distribution.png', dpi=300, bbox_inches='tight')
        plt.close()

        print("  Generating benchmark metrics distribution...")
        all_metrics = []
        for metrics_list in self.df['Metrics_List']:
            all_metrics.extend(metrics_list)

        metrics_counts = Counter(all_metrics)
        top_30_metrics = metrics_counts.most_common(30)

        metrics_df = pd.DataFrame(top_30_metrics, columns=['Metric', 'Count'])
        metrics_df['Percentage'] = metrics_df['Count'] / len(self.df) * 100
        metrics_df.to_csv(outdir / 'benchmark_metrics_distribution.csv', index=False)

        fig, ax = plt.subplots(figsize=(12, 10))
        metrics = metrics_df['Metric'].values
        counts = metrics_df['Count'].values

        bars = ax.barh(range(len(metrics)), counts, color='coral')
        ax.set_yticks(range(len(metrics)))
        ax.set_yticklabels(metrics, fontsize=9)
        ax.set_xlabel('Number of Papers', fontsize=11)
        ax.set_title('Top 30 Most Common Benchmark Metrics', fontsize=14, fontweight='bold')
        ax.grid(axis='x', alpha=0.3)
        ax.invert_yaxis()


        for i, (bar, count, pct) in enumerate(zip(bars, counts, metrics_df['Percentage'])):
            ax.text(count + 0.3, bar.get_y() + bar.get_height()/2,
                   f'{count} ({pct:.1f}%)',
                   va='center', fontsize=8)

        plt.tight_layout()
        plt.savefig(outdir / 'benchmark_metrics_distribution.png', dpi=300, bbox_inches='tight')
        plt.close()

        # Benchmark tasks distribution
        print("  Generating benchmark tasks distribution...")
        all_tasks = []
        for tasks_list in self.df['Tasks_List']:
            all_tasks.extend(tasks_list)

        tasks_counts = Counter(all_tasks)
        top_30_tasks = tasks_counts.most_common(30)

        tasks_df = pd.DataFrame(top_30_tasks, columns=['Task', 'Count'])
        tasks_df['Percentage'] = tasks_df['Count'] / len(self.df) * 100
        tasks_df.to_csv(outdir / 'benchmark_tasks_distribution.csv', index=False)

        # Plot tasks distribution
        fig, ax = plt.subplots(figsize=(12, 10))
        tasks = tasks_df['Task'].values
        counts = tasks_df['Count'].values

        bars = ax.barh(range(len(tasks)), counts, color='mediumseagreen')
        ax.set_yticks(range(len(tasks)))
        ax.set_yticklabels(tasks, fontsize=9)
        ax.set_xlabel('Number of Papers', fontsize=11)
        ax.set_title('Top 30 Most Common Evaluation Tasks', fontsize=14, fontweight='bold')
        ax.grid(axis='x', alpha=0.3)
        ax.invert_yaxis()

        # Add value labels
        for i, (bar, count, pct) in enumerate(zip(bars, counts, tasks_df['Percentage'])):
            ax.text(count + 0.3, bar.get_y() + bar.get_height()/2,
                   f'{count} ({pct:.1f}%)',
                   va='center', fontsize=8)

        plt.tight_layout()
        plt.savefig(outdir / 'benchmark_tasks_distribution.png', dpi=300, bbox_inches='tight')
        plt.close()

        # Coverage statistics
        print("  Generating coverage statistics...")
        coverage_stats = {
            'Category': ['Papers with Datasets', 'Papers with Benchmarks',
                        'Papers with Both', 'Papers with Neither'],
            'Count': [
                self.df['Has_Dataset'].sum(),
                self.df['Has_Benchmark'].sum(),
                self.df['Has_Both'].sum(),
                (~self.df['Has_Dataset'] & ~self.df['Has_Benchmark']).sum()
            ]
        }
        coverage_df = pd.DataFrame(coverage_stats)
        coverage_df['Percentage'] = coverage_df['Count'] / len(self.df) * 100
        coverage_df.to_csv(outdir / 'dataset_benchmark_coverage.csv', index=False)

        print(f"  ✓ Generated 6 files for basic statistics")


    def category_specific_analysis(self):
        print()
        print("  7.2 CATEGORY-SPECIFIC DATASET/BENCHMARK USAGE")
        

        outdir = self.create_output_dir()

        # Prepare category groups
        category_groups = {
            'SR': self.sr_cols,
            'TI': self.ti_cols,
            'AD': self.ad_cols,
            'SE': self.se_cols
        }

        # Datasets by category
        print("  Analyzing datasets by category...")
        category_dataset_data = []

        for group_name, cols in category_groups.items():
            for col in cols:
                # Get papers in this category
                papers_in_cat = self.df[self.df[col] == 'Y']

                # Collect all datasets from these papers
                all_datasets = []
                for datasets_list in papers_in_cat['Datasets_List']:
                    all_datasets.extend(datasets_list)

                # Count datasets
                dataset_counts = Counter(all_datasets)
                top_10 = dataset_counts.most_common(10)

                for dataset, count in top_10:
                    category_dataset_data.append({
                        'Category_Group': group_name,
                        'Category': col,
                        'Dataset': dataset,
                        'Count': count,
                        'Papers_in_Category': len(papers_in_cat),
                        'Percentage': count / len(papers_in_cat) * 100 if len(papers_in_cat) > 0 else 0
                    })

        cat_dataset_df = pd.DataFrame(category_dataset_data)
        cat_dataset_df.to_csv(outdir / 'datasets_by_category.csv', index=False)

        # Create heatmap of top datasets across major categories
        # Get top 15 overall datasets
        all_datasets = []
        for datasets_list in self.df['Datasets_List']:
            all_datasets.extend(datasets_list)
        top_datasets = [d for d, _ in Counter(all_datasets).most_common(15)]

        # Build matrix
        heatmap_data = []
        categories_for_heatmap = []

        for group_name, cols in category_groups.items():
            for col in cols:
                categories_for_heatmap.append(col.split(':')[0])
                row = []
                papers_in_cat = self.df[self.df[col] == 'Y']

                for dataset in top_datasets:
                    count = sum(1 for dlist in papers_in_cat['Datasets_List'] if dataset in dlist)
                    row.append(count)

                heatmap_data.append(row)

        # Plot heatmap
        fig, ax = plt.subplots(figsize=(14, 10))
        heatmap_array = np.array(heatmap_data)

        sns.heatmap(heatmap_array, annot=True, fmt='d', cmap='YlOrRd',
                   xticklabels=top_datasets, yticklabels=categories_for_heatmap,
                   cbar_kws={'label': 'Number of Papers'}, ax=ax)

        ax.set_title('Dataset Usage Across Research Categories (Top 15 Datasets)',
                    fontsize=14, fontweight='bold')
        ax.set_xlabel('Dataset', fontsize=11)
        ax.set_ylabel('Category', fontsize=11)
        plt.xticks(rotation=45, ha='right')
        plt.tight_layout()
        plt.savefig(outdir / 'datasets_by_category.png', dpi=300, bbox_inches='tight')
        plt.close()

        # Benchmark tasks by category
        print("  Analyzing benchmark tasks by category...")
        category_task_data = []

        for group_name, cols in category_groups.items():
            for col in cols:
                papers_in_cat = self.df[self.df[col] == 'Y']

                # Collect all tasks from these papers
                all_tasks = []
                for tasks_list in papers_in_cat['Tasks_List']:
                    all_tasks.extend(tasks_list)

                # Count tasks
                task_counts = Counter(all_tasks)
                top_10 = task_counts.most_common(10)

                for task, count in top_10:
                    category_task_data.append({
                        'Category_Group': group_name,
                        'Category': col,
                        'Task': task,
                        'Count': count,
                        'Papers_in_Category': len(papers_in_cat),
                        'Percentage': count / len(papers_in_cat) * 100 if len(papers_in_cat) > 0 else 0
                    })

        cat_task_df = pd.DataFrame(category_task_data)
        cat_task_df.to_csv(outdir / 'benchmark_tasks_by_category.csv', index=False)

        # Create heatmap for tasks
        all_tasks = []
        for tasks_list in self.df['Tasks_List']:
            all_tasks.extend(tasks_list)
        top_tasks = [t for t, _ in Counter(all_tasks).most_common(15)]

        # Build matrix
        heatmap_data = []
        for group_name, cols in category_groups.items():
            for col in cols:
                row = []
                papers_in_cat = self.df[self.df[col] == 'Y']

                for task in top_tasks:
                    count = sum(1 for tlist in papers_in_cat['Tasks_List'] if task in tlist)
                    row.append(count)

                heatmap_data.append(row)

        # Plot heatmap
        fig, ax = plt.subplots(figsize=(14, 10))
        heatmap_array = np.array(heatmap_data)

        sns.heatmap(heatmap_array, annot=True, fmt='d', cmap='YlGnBu',
                   xticklabels=top_tasks, yticklabels=categories_for_heatmap,
                   cbar_kws={'label': 'Number of Papers'}, ax=ax)

        ax.set_title('Evaluation Task Usage Across Research Categories (Top 15 Tasks)',
                    fontsize=14, fontweight='bold')
        ax.set_xlabel('Evaluation Task', fontsize=11)
        ax.set_ylabel('Category', fontsize=11)
        plt.xticks(rotation=45, ha='right')
        plt.tight_layout()
        plt.savefig(outdir / 'benchmark_tasks_by_category.png', dpi=300, bbox_inches='tight')
        plt.close()

        # Benchmark metrics by category
        print("  Analyzing benchmark metrics by category...")
        category_metric_data = []

        for group_name, cols in category_groups.items():
            for col in cols:
                papers_in_cat = self.df[self.df[col] == 'Y']

                # Collect all metrics from these papers
                all_metrics = []
                for metrics_list in papers_in_cat['Metrics_List']:
                    all_metrics.extend(metrics_list)

                # Count metrics
                metric_counts = Counter(all_metrics)
                top_10 = metric_counts.most_common(10)

                for metric, count in top_10:
                    category_metric_data.append({
                        'Category_Group': group_name,
                        'Category': col,
                        'Metric': metric,
                        'Count': count,
                        'Papers_in_Category': len(papers_in_cat),
                        'Percentage': count / len(papers_in_cat) * 100 if len(papers_in_cat) > 0 else 0
                    })

        cat_metric_df = pd.DataFrame(category_metric_data)
        cat_metric_df.to_csv(outdir / 'benchmark_metrics_by_category.csv', index=False)

        # Create heatmap for metrics
        all_metrics = []
        for metrics_list in self.df['Metrics_List']:
            all_metrics.extend(metrics_list)
        top_metrics = [m for m, _ in Counter(all_metrics).most_common(15)]

        # Build matrix
        heatmap_data = []
        for group_name, cols in category_groups.items():
            for col in cols:
                row = []
                papers_in_cat = self.df[self.df[col] == 'Y']

                for metric in top_metrics:
                    count = sum(1 for mlist in papers_in_cat['Metrics_List'] if metric in mlist)
                    row.append(count)

                heatmap_data.append(row)

        # Plot heatmap
        fig, ax = plt.subplots(figsize=(14, 10))
        heatmap_array = np.array(heatmap_data)

        sns.heatmap(heatmap_array, annot=True, fmt='d', cmap='BuPu',
                   xticklabels=top_metrics, yticklabels=categories_for_heatmap,
                   cbar_kws={'label': 'Number of Papers'}, ax=ax)

        ax.set_title('Benchmark Metric Usage Across Research Categories (Top 15 Metrics)',
                    fontsize=14, fontweight='bold')
        ax.set_xlabel('Metric', fontsize=11)
        ax.set_ylabel('Category', fontsize=11)
        plt.xticks(rotation=45, ha='right')
        plt.tight_layout()
        plt.savefig(outdir / 'benchmark_metrics_by_category.png', dpi=300, bbox_inches='tight')
        plt.close()

        print(f"  ✓ Generated 6 files for category-specific analysis")


    def temporal_evolution(self):
        print()
        print("  7.3 TEMPORAL EVOLUTION")
        

        outdir = self.create_output_dir()

        # Dataset adoption over time
        print("  Analyzing dataset adoption trends...")
        year_stats = self.df.groupby('Year').agg({
            'Num_Datasets': 'mean',
            'Num_Benchmarks': 'mean',
            'Num_Metrics': 'mean',
            'Num_Tasks': 'mean',
            'Has_Dataset': 'sum',
            'Has_Benchmark': 'sum'
        }).round(2)

        year_stats['Papers'] = self.df.groupby('Year').size()
        year_stats['Pct_With_Dataset'] = (year_stats['Has_Dataset'] / year_stats['Papers'] * 100).round(1)
        year_stats['Pct_With_Benchmark'] = (year_stats['Has_Benchmark'] / year_stats['Papers'] * 100).round(1)

        year_stats.to_csv(outdir / 'dataset_benchmark_evolution.csv')

        # Plot adoption trends
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10))

        # Average counts per paper
        years = year_stats.index
        ax1.plot(years, year_stats['Num_Datasets'], marker='o', linewidth=2,
                label='Avg Datasets per Paper', color='steelblue')
        ax1.plot(years, year_stats['Num_Benchmarks'], marker='s', linewidth=2,
                label='Avg Benchmarks per Paper', color='coral')
        ax1.set_xlabel('Year', fontsize=11)
        ax1.set_ylabel('Average Count per Paper', fontsize=11)
        ax1.set_title('Dataset & Benchmark Usage Over Time (Average per Paper)',
                     fontsize=14, fontweight='bold')
        ax1.legend()
        ax1.grid(alpha=0.3)

        # Percentage with datasets/benchmarks
        ax2.plot(years, year_stats['Pct_With_Dataset'], marker='o', linewidth=2,
                label='% Papers with Datasets', color='steelblue')
        ax2.plot(years, year_stats['Pct_With_Benchmark'], marker='s', linewidth=2,
                label='% Papers with Benchmarks', color='coral')
        ax2.set_xlabel('Year', fontsize=11)
        ax2.set_ylabel('Percentage (%)', fontsize=11)
        ax2.set_title('Dataset & Benchmark Coverage Over Time',
                     fontsize=14, fontweight='bold')
        ax2.legend()
        ax2.grid(alpha=0.3)

        plt.tight_layout()
        plt.savefig(outdir / 'dataset_benchmark_evolution.png', dpi=300, bbox_inches='tight')
        plt.close()

        # Top datasets by era
        print("  Analyzing dominant datasets by era...")
        eras = [
            ('Early (2007-2021)', 2007, 2021),
            ('Transition (2022-2023)', 2022, 2023),
            ('Recent (2024-2025)', 2024, 2025)
        ]

        era_data = []
        for era_name, start_year, end_year in eras:
            era_papers = self.df[(self.df['Year'] >= start_year) & (self.df['Year'] <= end_year)]

            all_datasets = []
            for datasets_list in era_papers['Datasets_List']:
                all_datasets.extend(datasets_list)

            dataset_counts = Counter(all_datasets)
            top_10 = dataset_counts.most_common(10)

            for dataset, count in top_10:
                era_data.append({
                    'Era': era_name,
                    'Dataset': dataset,
                    'Count': count,
                    'Papers_in_Era': len(era_papers),
                    'Percentage': count / len(era_papers) * 100 if len(era_papers) > 0 else 0
                })

        era_df = pd.DataFrame(era_data)
        era_df.to_csv(outdir / 'top_datasets_by_era.csv', index=False)

        # Metrics vs Tasks evolution
        print("  Analyzing metrics vs tasks evolution...")
        fig, ax = plt.subplots(figsize=(12, 6))

        ax.plot(years, year_stats['Num_Metrics'], marker='o', linewidth=2,
               label='Avg Metrics per Paper', color='mediumorchid')
        ax.plot(years, year_stats['Num_Tasks'], marker='s', linewidth=2,
               label='Avg Evaluation Tasks per Paper', color='mediumseagreen')
        ax.set_xlabel('Year', fontsize=11)
        ax.set_ylabel('Average Count per Paper', fontsize=11)
        ax.set_title('Evolution of Metrics vs Evaluation Tasks Over Time',
                    fontsize=14, fontweight='bold')
        ax.legend()
        ax.grid(alpha=0.3)

        plt.tight_layout()
        plt.savefig(outdir / 'metrics_vs_tasks_evolution.png', dpi=300, bbox_inches='tight')
        plt.close()

        print(f"  ✓ Generated 5 files for temporal evolution")


    def relationship_analysis(self):
        print()
        print("  7.4 DATASET-BENCHMARK RELATIONSHIPS")
        

        outdir = self.create_output_dir()

        # Dataset-benchmark pairs
        print("  Analyzing dataset-benchmark pairs...")
        pairs = []

        for _, row in self.df.iterrows():
            datasets = row['Datasets_List']
            tasks = row['Tasks_List']  # Use tasks only, not generic metrics

            # Create all pairs
            for dataset in datasets:
                for task in tasks:
                    pairs.append((dataset, task))

        pair_counts = Counter(pairs)
        top_30_pairs = pair_counts.most_common(30)

        pairs_df = pd.DataFrame(top_30_pairs, columns=['Pair', 'Count'])
        pairs_df['Dataset'] = pairs_df['Pair'].apply(lambda x: x[0])
        pairs_df['Task'] = pairs_df['Pair'].apply(lambda x: x[1])
        pairs_df = pairs_df[['Dataset', 'Task', 'Count']]
        pairs_df.to_csv(outdir / 'dataset_task_pairs.csv', index=False)

        # Dataset co-occurrence
        print("  Analyzing dataset co-occurrence...")
        dataset_cooccur = []

        for _, row in self.df.iterrows():
            datasets = row['Datasets_List']
            if len(datasets) >= 2:
                # Create pairs of datasets used together
                for i in range(len(datasets)):
                    for j in range(i + 1, len(datasets)):
                        pair = tuple(sorted([datasets[i], datasets[j]]))
                        dataset_cooccur.append(pair)

        cooccur_counts = Counter(dataset_cooccur)
        top_30_cooccur = cooccur_counts.most_common(30)

        cooccur_df = pd.DataFrame(top_30_cooccur, columns=['Pair', 'Count'])
        cooccur_df['Dataset_1'] = cooccur_df['Pair'].apply(lambda x: x[0])
        cooccur_df['Dataset_2'] = cooccur_df['Pair'].apply(lambda x: x[1])
        cooccur_df = cooccur_df[['Dataset_1', 'Dataset_2', 'Count']]
        cooccur_df.to_csv(outdir / 'dataset_cooccurrence.csv', index=False)

        # Network visualization: Dataset-Benchmark network
        print("  Creating dataset-benchmark network visualization...")

        # Get top datasets and tasks
        all_datasets = []
        for dlist in self.df['Datasets_List']:
            all_datasets.extend(dlist)
        top_20_datasets = [d for d, _ in Counter(all_datasets).most_common(20)]

        all_tasks = []
        for tlist in self.df['Tasks_List']:
            all_tasks.extend(tlist)
        top_20_tasks = [t for t, _ in Counter(all_tasks).most_common(20)]

        # Build network graph
        G = nx.Graph()

        # Add nodes
        for dataset in top_20_datasets:
            G.add_node(dataset, node_type='dataset')
        for task in top_20_tasks:
            G.add_node(task, node_type='task')

        # Add edges based on co-occurrence
        edge_weights = {}
        for _, row in self.df.iterrows():
            datasets = [d for d in row['Datasets_List'] if d in top_20_datasets]
            tasks = [t for t in row['Tasks_List'] if t in top_20_tasks]

            for dataset in datasets:
                for task in tasks:
                    edge = (dataset, task)
                    edge_weights[edge] = edge_weights.get(edge, 0) + 1

        # Add edges with weight >= 2
        for (dataset, task), weight in edge_weights.items():
            if weight >= 2:
                G.add_edge(dataset, task, weight=weight)

        # Draw network
        fig, ax = plt.subplots(figsize=(16, 12))

        pos = nx.spring_layout(G, k=2, iterations=50, seed=42)

        # Color nodes by type
        node_colors = []
        node_sizes = []
        for node in G.nodes():
            if G.nodes[node]['node_type'] == 'dataset':
                node_colors.append('steelblue')
                # Size by frequency
                count = sum(1 for dlist in self.df['Datasets_List'] if node in dlist)
                node_sizes.append(count * 30)
            else:  # task
                node_colors.append('coral')
                count = sum(1 for tlist in self.df['Tasks_List'] if node in tlist)
                node_sizes.append(count * 30)

        # Draw
        nx.draw_networkx_nodes(G, pos, node_color=node_colors, node_size=node_sizes,
                              alpha=0.7, ax=ax)
        nx.draw_networkx_edges(G, pos, width=1, alpha=0.3, ax=ax)
        nx.draw_networkx_labels(G, pos, font_size=8, ax=ax)

        # Add legend
        from matplotlib.patches import Patch
        legend_elements = [
            Patch(facecolor='steelblue', label='Dataset'),
            Patch(facecolor='coral', label='Evaluation Task')
        ]
        ax.legend(handles=legend_elements, loc='upper left', fontsize=10)

        ax.set_title('Dataset-Benchmark Ecosystem Network (Top 20 Each)',
                    fontsize=14, fontweight='bold')
        ax.axis('off')

        plt.tight_layout()
        plt.savefig(outdir / 'dataset_benchmark_network.png', dpi=300, bbox_inches='tight')
        plt.close()

        # Dataset co-occurrence network
        print("  Creating dataset co-occurrence network...")

        G2 = nx.Graph()

        # Add top 15 datasets as nodes
        top_15_datasets = [d for d, _ in Counter(all_datasets).most_common(15)]
        for dataset in top_15_datasets:
            G2.add_node(dataset)

        # Add edges from co-occurrence
        for (d1, d2), count in cooccur_counts.items():
            if d1 in top_15_datasets and d2 in top_15_datasets and count >= 2:
                G2.add_edge(d1, d2, weight=count)

        # Draw
        fig, ax = plt.subplots(figsize=(14, 10))

        pos = nx.spring_layout(G2, k=1.5, iterations=50, seed=42)

        # Node sizes by frequency
        node_sizes = []
        for node in G2.nodes():
            count = sum(1 for dlist in self.df['Datasets_List'] if node in dlist)
            node_sizes.append(count * 40)

        # Edge widths by co-occurrence count
        edge_widths = [G2[u][v]['weight'] * 0.5 for u, v in G2.edges()]

        nx.draw_networkx_nodes(G2, pos, node_color='mediumseagreen',
                              node_size=node_sizes, alpha=0.7, ax=ax)
        nx.draw_networkx_edges(G2, pos, width=edge_widths, alpha=0.4, ax=ax)
        nx.draw_networkx_labels(G2, pos, font_size=9, ax=ax)

        ax.set_title('Dataset Co-occurrence Network (Top 15 Datasets)',
                    fontsize=14, fontweight='bold')
        ax.axis('off')

        plt.tight_layout()
        plt.savefig(outdir / 'dataset_cooccurrence_network.png', dpi=300, bbox_inches='tight')
        plt.close()

        print(f"  ✓ Generated 4 files for relationship analysis")


    def citation_impact(self):
        print()
        print("  7.5 CITATION IMPACT ANALYSIS")
        

        outdir = self.create_output_dir()

        # Citation by dataset count
        print("  Analyzing citation correlation with dataset count...")

        # Group by number of datasets
        count_bins = [0, 1, 2, 3, 4, 5, 100]  # 0, 1, 2, 3, 4, 5+
        bin_labels = ['0', '1', '2', '3', '4', '5+']

        self.df['Dataset_Bin'] = pd.cut(self.df['Num_Datasets'],
                                        bins=count_bins,
                                        labels=bin_labels,
                                        include_lowest=True)

        citation_by_count = self.df.groupby('Dataset_Bin').agg({
            'No. of Citations': ['mean', 'median', 'std', 'count']
        }).round(2)

        citation_by_count.columns = ['Mean_Citations', 'Median_Citations', 'Std_Citations', 'Paper_Count']
        citation_by_count.to_csv(outdir / 'citation_by_dataset_count.csv')

        # Plot
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))

        # Bar chart of mean citations
        x_pos = range(len(bin_labels))
        ax1.bar(x_pos, citation_by_count['Mean_Citations'], color='steelblue', alpha=0.7)
        ax1.set_xticks(x_pos)
        ax1.set_xticklabels(bin_labels)
        ax1.set_xlabel('Number of Datasets Used', fontsize=11)
        ax1.set_ylabel('Mean Citations', fontsize=11)
        ax1.set_title('Citation Impact by Number of Datasets', fontsize=13, fontweight='bold')
        ax1.grid(axis='y', alpha=0.3)

        # Add value labels
        for i, v in enumerate(citation_by_count['Mean_Citations']):
            ax1.text(i, v + 0.5, f'{v:.1f}', ha='center', fontsize=9)

        # Scatter plot of all papers
        ax2.scatter(self.df['Num_Datasets'], self.df['No. of Citations'],
                   alpha=0.3, s=20, color='steelblue')

        # Add trend line
        z = np.polyfit(self.df['Num_Datasets'], self.df['No. of Citations'], 1)
        p = np.poly1d(z)
        x_line = np.linspace(0, self.df['Num_Datasets'].max(), 100)
        ax2.plot(x_line, p(x_line), "r--", linewidth=2, label=f'Trend: y={z[0]:.2f}x+{z[1]:.2f}')

        ax2.set_xlabel('Number of Datasets Used', fontsize=11)
        ax2.set_ylabel('Citations', fontsize=11)
        ax2.set_title('Citation vs Dataset Count (All Papers)', fontsize=13, fontweight='bold')
        ax2.legend()
        ax2.grid(alpha=0.3)

        plt.tight_layout()
        plt.savefig(outdir / 'citation_by_dataset_count.png', dpi=300, bbox_inches='tight')
        plt.close()

        # High-impact datasets
        print("  Identifying high-impact datasets...")

        # Calculate average citations for papers using each dataset
        dataset_impact = []

        all_datasets = []
        for dlist in self.df['Datasets_List']:
            all_datasets.extend(dlist)
        top_datasets = [d for d, _ in Counter(all_datasets).most_common(30)]

        for dataset in top_datasets:
            papers_with_dataset = self.df[self.df['Datasets_List'].apply(lambda x: dataset in x)]

            if len(papers_with_dataset) >= 3:  # At least 3 papers
                dataset_impact.append({
                    'Dataset': dataset,
                    'Paper_Count': len(papers_with_dataset),
                    'Mean_Citations': papers_with_dataset['No. of Citations'].mean(),
                    'Median_Citations': papers_with_dataset['No. of Citations'].median(),
                    'Total_Citations': papers_with_dataset['No. of Citations'].sum()
                })

        impact_df = pd.DataFrame(dataset_impact)
        impact_df = impact_df.sort_values('Mean_Citations', ascending=False)
        impact_df = impact_df.round(2)
        impact_df.to_csv(outdir / 'high_impact_datasets.csv', index=False)

        # Plot top 15 by mean citations
        top_15_impact = impact_df.head(15)

        fig, ax = plt.subplots(figsize=(12, 8))
        datasets = top_15_impact['Dataset'].values
        means = top_15_impact['Mean_Citations'].values

        bars = ax.barh(range(len(datasets)), means, color='coral')
        ax.set_yticks(range(len(datasets)))
        ax.set_yticklabels(datasets, fontsize=9)
        ax.set_xlabel('Mean Citations per Paper', fontsize=11)
        ax.set_title('Top 15 High-Impact Datasets (by Mean Citations)',
                    fontsize=14, fontweight='bold')
        ax.grid(axis='x', alpha=0.3)
        ax.invert_yaxis()

        # Add value labels
        for i, (bar, mean, count) in enumerate(zip(bars, means, top_15_impact['Paper_Count'].values)):
            ax.text(mean + 0.5, bar.get_y() + bar.get_height()/2,
                   f'{mean:.1f} (n={count})',
                   va='center', fontsize=8)

        plt.tight_layout()
        plt.savefig(outdir / 'high_impact_datasets.png', dpi=300, bbox_inches='tight')
        plt.close()

        # Impact of empirical validation
        print("  Analyzing impact of empirical validation...")

        validation_stats = {
            'Validation_Type': [
                'With Dataset & Benchmark',
                'With Dataset Only',
                'With Benchmark Only',
                'Neither'
            ],
            'Paper_Count': [
                self.df['Has_Both'].sum(),
                (self.df['Has_Dataset'] & ~self.df['Has_Benchmark']).sum(),
                (~self.df['Has_Dataset'] & self.df['Has_Benchmark']).sum(),
                (~self.df['Has_Dataset'] & ~self.df['Has_Benchmark']).sum()
            ],
            'Mean_Citations': [
                self.df[self.df['Has_Both']]['No. of Citations'].mean(),
                self.df[self.df['Has_Dataset'] & ~self.df['Has_Benchmark']]['No. of Citations'].mean(),
                self.df[~self.df['Has_Dataset'] & self.df['Has_Benchmark']]['No. of Citations'].mean(),
                self.df[~self.df['Has_Dataset'] & ~self.df['Has_Benchmark']]['No. of Citations'].mean()
            ]
        }

        validation_df = pd.DataFrame(validation_stats)
        validation_df = validation_df.round(2)
        validation_df.to_csv(outdir / 'citation_by_validation_type.csv', index=False)

        # Plot
        fig, ax = plt.subplots(figsize=(10, 6))

        x_pos = range(len(validation_df))
        bars = ax.bar(x_pos, validation_df['Mean_Citations'], color='mediumseagreen', alpha=0.7)
        ax.set_xticks(x_pos)
        ax.set_xticklabels(validation_df['Validation_Type'], rotation=15, ha='right')
        ax.set_ylabel('Mean Citations', fontsize=11)
        ax.set_title('Citation Impact by Validation Type', fontsize=14, fontweight='bold')
        ax.grid(axis='y', alpha=0.3)

        # Add value labels
        for i, (bar, mean, count) in enumerate(zip(bars, validation_df['Mean_Citations'], validation_df['Paper_Count'])):
            ax.text(bar.get_x() + bar.get_width()/2, mean + 0.5,
                   f'{mean:.1f}\n(n={count})',
                   ha='center', va='bottom', fontsize=9)

        plt.tight_layout()
        plt.savefig(outdir / 'citation_by_validation_type.png', dpi=300, bbox_inches='tight')
        plt.close()

        print(f"  ✓ Generated 5 files for citation impact analysis")


    def research_gaps(self):
        print()
        print("  7.6 RESEARCH GAPS & OPPORTUNITIES")
        

        outdir = self.create_output_dir()

        # Category dataset diversity
        print("  Analyzing dataset diversity by category...")

        category_diversity = []

        category_groups = {
            'SR': self.sr_cols,
            'TI': self.ti_cols,
            'AD': self.ad_cols,
            'SE': self.se_cols
        }

        for group_name, cols in category_groups.items():
            for col in cols:
                papers_in_cat = self.df[self.df[col] == 'Y']

                if len(papers_in_cat) == 0:
                    continue

                # Collect all unique datasets
                all_datasets = []
                for dlist in papers_in_cat['Datasets_List']:
                    all_datasets.extend(dlist)

                unique_datasets = len(set(all_datasets))
                total_mentions = len(all_datasets)

                # Calculate diversity index (unique / total)
                diversity_score = unique_datasets / total_mentions if total_mentions > 0 else 0

                category_diversity.append({
                    'Category_Group': group_name,
                    'Category': col.split(':')[0],
                    'Papers': len(papers_in_cat),
                    'Papers_With_Dataset': papers_in_cat['Has_Dataset'].sum(),
                    'Unique_Datasets': unique_datasets,
                    'Total_Dataset_Mentions': total_mentions,
                    'Diversity_Score': diversity_score,
                    'Avg_Datasets_Per_Paper': total_mentions / len(papers_in_cat)
                })

        diversity_df = pd.DataFrame(category_diversity)
        diversity_df = diversity_df.round(3)
        diversity_df.to_csv(outdir / 'category_dataset_diversity.csv', index=False)

        # Plot diversity scores
        fig, ax = plt.subplots(figsize=(12, 8))

        categories = diversity_df['Category'].values
        scores = diversity_df['Diversity_Score'].values

        bars = ax.barh(range(len(categories)), scores, color='mediumorchid')
        ax.set_yticks(range(len(categories)))
        ax.set_yticklabels(categories, fontsize=9)
        ax.set_xlabel('Diversity Score (Unique Datasets / Total Mentions)', fontsize=11)
        ax.set_title('Dataset Diversity by Research Category', fontsize=14, fontweight='bold')
        ax.grid(axis='x', alpha=0.3)
        ax.invert_yaxis()

        # Add value labels
        for i, (bar, score, unique, total) in enumerate(zip(bars, scores,
                                                             diversity_df['Unique_Datasets'].values,
                                                             diversity_df['Total_Dataset_Mentions'].values)):
            ax.text(score + 0.01, bar.get_y() + bar.get_height()/2,
                   f'{score:.3f} ({unique}/{total})',
                   va='center', fontsize=8)

        plt.tight_layout()
        plt.savefig(outdir / 'category_dataset_diversity.png', dpi=300, bbox_inches='tight')
        plt.close()

        # Underutilized datasets
        print("  Identifying underutilized datasets...")

        all_datasets = []
        for dlist in self.df['Datasets_List']:
            all_datasets.extend(dlist)

        dataset_counts = Counter(all_datasets)

        # Find datasets used in only 1-2 papers
        underutilized = [(d, c) for d, c in dataset_counts.items() if 1 <= c <= 2]
        underutilized.sort(key=lambda x: x[1], reverse=True)

        underutil_df = pd.DataFrame(underutilized, columns=['Dataset', 'Usage_Count'])
        underutil_df.to_csv(outdir / 'underutilized_datasets.csv', index=False)

        print(f"  ✓ Generated 3 files for research gaps analysis")


    def ecosystem_analysis(self):
        print()
        print("  7.7 DATASET ECOSYSTEM ANALYSIS")
        

        outdir = self.create_output_dir()

        print("  Calculating ecosystem health metrics...")

        # Collect all datasets and benchmarks
        all_datasets = []
        for dlist in self.df['Datasets_List']:
            all_datasets.extend(dlist)

        all_benchmarks = []
        for blist in self.df['Benchmarks_List']:
            all_benchmarks.extend(blist)

        dataset_counts = Counter(all_datasets)
        benchmark_counts = Counter(all_benchmarks)

        # Calculate metrics
        total_papers = len(self.df)
        unique_datasets = len(dataset_counts)
        unique_benchmarks = len(benchmark_counts)

        # Concentration metrics
        top_10_dataset_coverage = sum([c for _, c in dataset_counts.most_common(10)]) / len(all_datasets)
        top_10_benchmark_coverage = sum([c for _, c in benchmark_counts.most_common(10)]) / len(all_benchmarks)

        # Single-use vs shared
        single_use_datasets = sum(1 for c in dataset_counts.values() if c == 1)
        widely_shared_datasets = sum(1 for c in dataset_counts.values() if c >= 5)

        single_use_benchmarks = sum(1 for c in benchmark_counts.values() if c == 1)
        widely_shared_benchmarks = sum(1 for c in benchmark_counts.values() if c >= 5)

        # Research maturity indicators
        avg_datasets_per_paper = self.df['Num_Datasets'].mean()
        avg_benchmarks_per_paper = self.df['Num_Benchmarks'].mean()

        pct_with_datasets = self.df['Has_Dataset'].sum() / total_papers * 100
        pct_with_benchmarks = self.df['Has_Benchmark'].sum() / total_papers * 100

        ecosystem_metrics = {
            'Metric': [
                'Total Papers',
                'Unique Datasets',
                'Unique Benchmarks',
                'Avg Datasets per Paper',
                'Avg Benchmarks per Paper',
                '% Papers with Datasets',
                '% Papers with Benchmarks',
                'Top 10 Dataset Coverage (%)',
                'Top 10 Benchmark Coverage (%)',
                'Single-Use Datasets',
                'Widely-Shared Datasets (5+ papers)',
                'Single-Use Benchmarks',
                'Widely-Shared Benchmarks (5+ papers)',
                'Dataset Fragmentation Index',
                'Benchmark Fragmentation Index'
            ],
            'Value': [
                total_papers,
                unique_datasets,
                unique_benchmarks,
                round(avg_datasets_per_paper, 2),
                round(avg_benchmarks_per_paper, 2),
                round(pct_with_datasets, 1),
                round(pct_with_benchmarks, 1),
                round(top_10_dataset_coverage * 100, 1),
                round(top_10_benchmark_coverage * 100, 1),
                single_use_datasets,
                widely_shared_datasets,
                single_use_benchmarks,
                widely_shared_benchmarks,
                round(unique_datasets / len(all_datasets), 3),
                round(unique_benchmarks / len(all_benchmarks), 3)
            ]
        }

        ecosystem_df = pd.DataFrame(ecosystem_metrics)
        ecosystem_df.to_csv(outdir / 'research_infrastructure_health.csv', index=False)

        print(f"  ✓ Generated 1 file for ecosystem analysis")

    def run_all(self):
        print()
        print("DATASET & BENCHMARK INFRASTRUCTURE ANALYSIS")
        
        print(f"Input: {self.excel_file}")
        print(f"Output: {self.output_dir}/7_dataset_benchmark_infrastructure/")
        

        self.basic_statistics()
        self.category_specific_analysis()
        self.temporal_evolution()
        self.relationship_analysis()
        self.citation_impact()
        self.research_gaps()
        self.ecosystem_analysis()

        print()
        print("ANALYSIS COMPLETE!")
        
        print(f"\nAll outputs saved to: {self.output_dir}/7_dataset_benchmark_infrastructure/")
        print("Review the generated CSV files and visualizations for insights.")
        print("\nNext step: Update ANALYSIS_SUMMARY.md with key findings.")


def main():
    """Main execution"""
    excel_file = 'data/thesis_362_final.xlsx'
    output_dir = 'analysis_results_final'

    analyzer = DatasetBenchmarkAnalysis(excel_file, output_dir)
    analyzer.run_all()


if __name__ == '__main__':
    main()
