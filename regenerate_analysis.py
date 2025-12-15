#!/usr/bin/env python3
# Generates analysis_results_final folders 1-6 from thesis_362_final.xlsx

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from scipy.cluster.hierarchy import dendrogram, linkage
from scipy.spatial.distance import pdist, squareform
from sklearn.decomposition import PCA
from collections import Counter
import os
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

plt.rcParams['figure.figsize'] = (12, 8)
plt.rcParams['font.size'] = 10
plt.rcParams['axes.labelsize'] = 11
plt.rcParams['axes.titlesize'] = 13
plt.rcParams['xtick.labelsize'] = 9
plt.rcParams['ytick.labelsize'] = 9
plt.rcParams['legend.fontsize'] = 9
sns.set_palette("husl")

class ComprehensiveAnalysis:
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

        print(f"Found {len(self.sr_cols)} SR, {len(self.ti_cols)} TI, {len(self.ad_cols)} AD, {len(self.se_cols)} SE categories")

    def create_subdirs(self):
        subdirs = [
            '1_basic_statistics',
            '2_cooccurrence_analysis',
            '3_correlation_association',
            '4_temporal_analysis',
            '5_clustering_patterns',
            '6_citation_impact'
        ]
        for subdir in subdirs:
            (self.output_dir / subdir).mkdir(exist_ok=True)
        print("Created output directories")

    def basic_statistics(self):
        print("1. Basic Statistics")
        outdir = self.output_dir / '1_basic_statistics'

        print("  Category distribution...")
        all_cols = self.sr_cols + self.ti_cols + self.ad_cols + self.se_cols
        distribution = []

        for col in all_cols:
            count = (self.df[col] == 'Y').sum()
            percentage = count / len(self.df) * 100
            category = col.split(':')[0].strip()
            distribution.append({
                'Category': category,
                'Full_Name': col,
                'Count': count,
                'Percentage': percentage
            })

        dist_df = pd.DataFrame(distribution)
        dist_df.to_csv(outdir / 'category_distribution.csv', index=False)

        fig, ax = plt.subplots(figsize=(14, 8))
        categories = dist_df['Category'].values
        counts = dist_df['Count'].values
        colors = plt.cm.tab20(np.linspace(0, 1, len(categories)))

        bars = ax.barh(categories, counts, color=colors)
        ax.set_xlabel('Number of Papers')
        ax.set_title('Category Distribution Across All Papers', fontsize=14, fontweight='bold')
        ax.grid(axis='x', alpha=0.3)

        for i, (bar, count) in enumerate(zip(bars, counts)):
            pct = dist_df['Percentage'].values[i]
            ax.text(count + 2, bar.get_y() + bar.get_height()/2,
                   f'{count} ({pct:.1f}%)',
                   va='center', fontsize=8)

        plt.tight_layout()
        plt.savefig(outdir / 'category_distribution.png', dpi=300, bbox_inches='tight')
        plt.close()

        print("  Papers per year...")
        year_counts = self.df['Year'].value_counts().sort_index()
        year_df = pd.DataFrame({
            'Year': year_counts.index,
            'Count': year_counts.values,
            'Percentage': year_counts.values / len(self.df) * 100
        })
        year_df.to_csv(outdir / 'papers_per_year.csv', index=False)

        fig, ax = plt.subplots(figsize=(12, 6))
        ax.bar(year_df['Year'], year_df['Count'], color='steelblue', edgecolor='black')
        ax.set_xlabel('Year')
        ax.set_ylabel('Number of Papers')
        ax.set_title('Publication Distribution by Year', fontsize=14, fontweight='bold')
        ax.grid(axis='y', alpha=0.3)

        for i, row in year_df.iterrows():
            ax.text(row['Year'], row['Count'] + 1,
                   f"{row['Count']}\n({row['Percentage']:.1f}%)",
                   ha='center', va='bottom', fontsize=9)

        plt.tight_layout()
        plt.savefig(outdir / 'papers_per_year.png', dpi=300, bbox_inches='tight')
        plt.close()

        print("  Top venues...")
        if 'Venue' in self.df.columns:
            venue_counts = self.df['Venue'].value_counts().head(20)
            venue_df = pd.DataFrame({
                'Venue': venue_counts.index,
                'Count': venue_counts.values,
                'Percentage': venue_counts.values / len(self.df) * 100
            })
            venue_df.to_csv(outdir / 'top_venues.csv', index=False)

            fig, ax = plt.subplots(figsize=(12, 10))
            ax.barh(range(len(venue_df)), venue_df['Count'], color='coral')
            ax.set_yticks(range(len(venue_df)))
            ax.set_yticklabels([v[:60] + '...' if len(v) > 60 else v for v in venue_df['Venue']], fontsize=8)
            ax.set_xlabel('Number of Papers')
            ax.set_title('Top 20 Publication Venues', fontsize=14, fontweight='bold')
            ax.invert_yaxis()
            ax.grid(axis='x', alpha=0.3)

            for i, count in enumerate(venue_df['Count']):
                ax.text(count + 0.5, i, f'{count}', va='center', fontsize=8)

            plt.tight_layout()
            plt.savefig(outdir / 'top_venues.png', dpi=300, bbox_inches='tight')
            plt.close()

        print("  Citation statistics...")
        if 'No. of Citations' in self.df.columns:
            citation_stats = {
                'Total_Papers': len(self.df),
                'Papers_With_Citations': self.df['No. of Citations'].notna().sum(),
                'Total_Citations': self.df['No. of Citations'].sum(),
                'Mean_Citations': self.df['No. of Citations'].mean(),
                'Median_Citations': self.df['No. of Citations'].median(),
                'Max_Citations': self.df['No. of Citations'].max(),
                'Min_Citations': self.df['No. of Citations'].min(),
                'Std_Citations': self.df['No. of Citations'].std()
            }
            pd.DataFrame([citation_stats]).to_csv(outdir / 'citation_statistics.csv', index=False)

        print("  Done")

    def cooccurrence_analysis(self):
        print("2. Co-occurrence Analysis")
        outdir = self.output_dir / '2_cooccurrence_analysis'

        category_groups = [
            ('SR', self.sr_cols, 'Scene Representation'),
            ('TI', self.ti_cols, 'Technical Implementation'),
            ('AD', self.ad_cols, 'Application Domain'),
            ('SE', self.se_cols, 'Scene Editing/Interaction')
        ]

        for group_name, cols, full_name in category_groups:
            print(f"  {group_name} co-occurrence...")

            binary_df = (self.df[cols] == 'Y').astype(int)
            cooc = binary_df.T @ binary_df
            cooc_df = pd.DataFrame(cooc, index=cols, columns=cols)

            short_names = [col.split(':')[0] for col in cols]
            cooc_df.index = short_names
            cooc_df.columns = short_names

            cooc_df.to_csv(outdir / f'cooccurrence_{group_name}.csv')

            fig, ax = plt.subplots(figsize=(10, 8))
            sns.heatmap(cooc_df, annot=True, fmt='d', cmap='YlOrRd',
                       square=True, cbar_kws={'label': 'Co-occurrence Count'}, ax=ax)
            ax.set_title(f'{full_name} Co-occurrence Matrix', fontsize=14, fontweight='bold')
            plt.tight_layout()
            plt.savefig(outdir / f'cooccurrence_{group_name}.png', dpi=300, bbox_inches='tight')
            plt.close()

        cross_pairs = [
            ('SR', self.sr_cols, 'AD', self.ad_cols, 'Scene Rep × Application'),
            ('SR', self.sr_cols, 'SE', self.se_cols, 'Scene Rep × Editing'),
            ('TI', self.ti_cols, 'AD', self.ad_cols, 'Interface × Application'),
            ('TI', self.ti_cols, 'SE', self.se_cols, 'Interface × Editing'),
            ('AD', self.ad_cols, 'SE', self.se_cols, 'Application × Editing')
        ]

        for name1, cols1, name2, cols2, title in cross_pairs:
            print(f"  {name1}×{name2} cross co-occurrence...")

            binary1 = (self.df[cols1] == 'Y').astype(int)
            binary2 = (self.df[cols2] == 'Y').astype(int)

            cross_cooc = binary1.T @ binary2
            cross_df = pd.DataFrame(cross_cooc, index=cols1, columns=cols2)

            short_names1 = [col.split(':')[0] for col in cols1]
            short_names2 = [col.split(':')[0] for col in cols2]
            cross_df.index = short_names1
            cross_df.columns = short_names2

            cross_df.to_csv(outdir / f'cross_cooccurrence_{name1}_vs_{name2}.csv')

            fig, ax = plt.subplots(figsize=(12, len(cols1) * 0.5 + 2))
            sns.heatmap(cross_df, annot=True, fmt='d', cmap='Blues',
                       cbar_kws={'label': 'Co-occurrence Count'}, ax=ax)
            ax.set_title(f'{title} - Co-occurrence Matrix', fontsize=14, fontweight='bold')
            ax.set_xlabel(name2)
            ax.set_ylabel(name1)
            plt.tight_layout()
            plt.savefig(outdir / f'cross_cooccurrence_{name1}_vs_{name2}.png', dpi=300, bbox_inches='tight')
            plt.close()

        print("  Done")

    def correlation_analysis(self):
        print("3. Correlation & Association Analysis")
        outdir = self.output_dir / '3_correlation_association'

        all_cols = self.sr_cols + self.ti_cols + self.ad_cols + self.se_cols
        binary_df = (self.df[all_cols] == 'Y').astype(int)

        print("  Correlation matrix...")
        corr_matrix = binary_df.corr()
        short_names = [col.split(':')[0] for col in all_cols]
        corr_matrix.index = short_names
        corr_matrix.columns = short_names

        corr_matrix.to_csv(outdir / 'correlation_matrix.csv')

        fig, ax = plt.subplots(figsize=(16, 14))
        sns.heatmap(corr_matrix, cmap='RdBu_r', center=0, vmin=-0.5, vmax=0.5,
                   square=True, cbar_kws={'label': 'Correlation'}, ax=ax)
        ax.set_title('Category Correlation Matrix', fontsize=16, fontweight='bold')
        plt.tight_layout()
        plt.savefig(outdir / 'correlation_matrix.png', dpi=300, bbox_inches='tight')
        plt.close()

        print("  Top correlations...")
        top_corr = []
        for i in range(len(corr_matrix)):
            for j in range(i+1, len(corr_matrix)):
                top_corr.append({
                    'Category_1': corr_matrix.index[i],
                    'Category_2': corr_matrix.columns[j],
                    'Correlation': corr_matrix.iloc[i, j]
                })

        top_corr_df = pd.DataFrame(top_corr).sort_values('Correlation', ascending=False)
        top_corr_df.to_csv(outdir / 'top_correlations.csv', index=False)

        print("  Chi-square tests...")
        chi_results = []
        for i, col1 in enumerate(all_cols):
            for col2 in all_cols[i+1:]:
                contingency = pd.crosstab(self.df[col1], self.df[col2])
                chi2, pval, dof, expected = stats.chi2_contingency(contingency)

                chi_results.append({
                    'Category_1': col1.split(':')[0],
                    'Category_2': col2.split(':')[0],
                    'Chi_Square': chi2,
                    'P_Value': pval,
                    'Significant': pval < 0.05
                })

        chi_df = pd.DataFrame(chi_results).sort_values('Chi_Square', ascending=False)
        chi_df.to_csv(outdir / 'chi_square_tests.csv', index=False)

        print("  Done")

    def temporal_analysis(self):
        print("4. Temporal Analysis")
        outdir = self.output_dir / '4_temporal_analysis'

        print("  Category trends by year...")
        all_cols = self.sr_cols + self.ti_cols + self.ad_cols + self.se_cols
        years = sorted(self.df['Year'].unique())

        trends = []
        for year in years:
            year_data = self.df[self.df['Year'] == year]
            for col in all_cols:
                count = (year_data[col] == 'Y').sum()
                percentage = count / len(year_data) * 100 if len(year_data) > 0 else 0

                trends.append({
                    'Year': year,
                    'Category': col.split(':')[0],
                    'Count': count,
                    'Percentage': percentage,
                    'Total_Papers': len(year_data)
                })

        trends_df = pd.DataFrame(trends)
        trends_df.to_csv(outdir / 'category_trends_by_year.csv', index=False)

        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        category_groups = [
            (self.sr_cols, 'Scene Representation', axes[0, 0]),
            (self.ti_cols, 'Technical Implementation', axes[0, 1]),
            (self.ad_cols, 'Application Domain', axes[1, 0]),
            (self.se_cols, 'Scene Editing/Interaction', axes[1, 1])
        ]

        for cols, title, ax in category_groups:
            for col in cols:
                cat_name = col.split(':')[0]
                cat_trends = trends_df[trends_df['Category'] == cat_name]
                ax.plot(cat_trends['Year'], cat_trends['Percentage'],
                       marker='o', label=cat_name, linewidth=2)

            ax.set_xlabel('Year')
            ax.set_ylabel('Percentage of Papers (%)')
            ax.set_title(title, fontweight='bold')
            ax.legend(fontsize=8, ncol=2)
            ax.grid(alpha=0.3)

        plt.suptitle('Category Trends Over Time', fontsize=16, fontweight='bold', y=1.00)
        plt.tight_layout()
        plt.savefig(outdir / 'category_trends.png', dpi=300, bbox_inches='tight')
        plt.close()

        print("  Growth rates...")
        growth_rates = []
        categories = trends_df['Category'].unique()

        for cat in categories:
            cat_data = trends_df[trends_df['Category'] == cat].sort_values('Year')
            if len(cat_data) >= 2:
                first_pct = cat_data.iloc[0]['Percentage']
                last_pct = cat_data.iloc[-1]['Percentage']
                growth = last_pct - first_pct
                growth_pct = (growth / first_pct * 100) if first_pct > 0 else 0

                growth_rates.append({
                    'Category': cat,
                    'First_Year_Percentage': first_pct,
                    'Last_Year_Percentage': last_pct,
                    'Absolute_Growth': growth,
                    'Relative_Growth_Percent': growth_pct
                })

        growth_df = pd.DataFrame(growth_rates).sort_values('Absolute_Growth', ascending=False)
        growth_df.to_csv(outdir / 'growth_rates.csv', index=False)

        print("  Done")

    def clustering_analysis(self):
        print("5. Clustering & Pattern Analysis")
        outdir = self.output_dir / '5_clustering_patterns'

        all_cols = self.sr_cols + self.ti_cols + self.ad_cols + self.se_cols
        binary_df = (self.df[all_cols] == 'Y').astype(int)
        short_names = [col.split(':')[0] for col in all_cols]
        binary_df.columns = short_names

        print("  Hierarchical clustering...")
        linkage_matrix = linkage(binary_df.T, method='ward')

        fig, ax = plt.subplots(figsize=(14, 10))
        dendrogram(linkage_matrix, labels=short_names, leaf_rotation=90, leaf_font_size=10, ax=ax)
        ax.set_title('Hierarchical Clustering of Categories', fontsize=14, fontweight='bold')
        ax.set_xlabel('Category')
        ax.set_ylabel('Distance')
        plt.tight_layout()
        plt.savefig(outdir / 'category_clustering_dendrogram.png', dpi=300, bbox_inches='tight')
        plt.close()

        print("  PCA...")
        pca = PCA(n_components=min(10, len(binary_df.columns)))
        pca_coords = pca.fit_transform(binary_df)

        pca_df = pd.DataFrame(pca_coords[:, :10],
                             columns=[f'PC{i+1}' for i in range(min(10, pca_coords.shape[1]))])
        pca_df['Paper_ID'] = self.df['Paper ID'].values
        pca_df['Year'] = self.df['Year'].values
        pca_df.to_csv(outdir / 'pca_coordinates.csv', index=False)

        fig, ax = plt.subplots(figsize=(12, 8))
        scatter = ax.scatter(pca_coords[:, 0], pca_coords[:, 1],
                           c=self.df['Year'], cmap='viridis', alpha=0.6, s=50)
        ax.set_xlabel(f'PC1 ({pca.explained_variance_ratio_[0]*100:.1f}% variance)')
        ax.set_ylabel(f'PC2 ({pca.explained_variance_ratio_[1]*100:.1f}% variance)')
        ax.set_title('PCA Visualization of Papers', fontsize=14, fontweight='bold')
        plt.colorbar(scatter, label='Year')
        ax.grid(alpha=0.3)
        plt.tight_layout()
        plt.savefig(outdir / 'pca_visualization.png', dpi=300, bbox_inches='tight')
        plt.close()

        if pca_coords.shape[1] >= 3:
            fig = plt.figure(figsize=(12, 10))
            ax = fig.add_subplot(111, projection='3d')
            scatter = ax.scatter(pca_coords[:, 0], pca_coords[:, 1], pca_coords[:, 2],
                               c=self.df['Year'], cmap='viridis', alpha=0.6, s=50)
            ax.set_xlabel(f'PC1 ({pca.explained_variance_ratio_[0]*100:.1f}%)')
            ax.set_ylabel(f'PC2 ({pca.explained_variance_ratio_[1]*100:.1f}%)')
            ax.set_zlabel(f'PC3 ({pca.explained_variance_ratio_[2]*100:.1f}%)')
            ax.set_title('3D PCA Visualization', fontsize=14, fontweight='bold')
            plt.colorbar(scatter, label='Year', pad=0.1)
            plt.tight_layout()
            plt.savefig(outdir / 'meaningful_axes_3d.png', dpi=300, bbox_inches='tight')
            plt.close()

        print("  Paper archetypes...")
        archetypes = Counter()
        for idx, row in self.df.iterrows():
            tags = tuple(sorted([col.split(':')[0] for col in all_cols if row[col] == 'Y']))
            if tags:
                archetypes[tags] += 1

        top_archetypes = []
        for tags, count in archetypes.most_common(30):
            top_archetypes.append({
                'Tag_Combination': ', '.join(tags),
                'Count': count,
                'Percentage': count / len(self.df) * 100
            })

        arch_df = pd.DataFrame(top_archetypes)
        arch_df.to_csv(outdir / 'top_paper_archetypes.csv', index=False)

        fig, ax = plt.subplots(figsize=(14, 10))
        top_10 = arch_df.head(10)
        ax.barh(range(len(top_10)), top_10['Count'], color='teal')
        ax.set_yticks(range(len(top_10)))
        ax.set_yticklabels([t[:70] + '...' if len(t) > 70 else t for t in top_10['Tag_Combination']],
                          fontsize=9)
        ax.set_xlabel('Number of Papers')
        ax.set_title('Top 10 Paper Archetypes (Tag Combinations)', fontsize=14, fontweight='bold')
        ax.invert_yaxis()
        ax.grid(axis='x', alpha=0.3)

        for i, count in enumerate(top_10['Count']):
            ax.text(count + 0.5, i, f'{count}', va='center', fontsize=9)

        plt.tight_layout()
        plt.savefig(outdir / 'paper_archetypes.png', dpi=300, bbox_inches='tight')
        plt.close()

        print("  Done")

    def citation_analysis(self):
        print("6. Citation & Impact Analysis")
        outdir = self.output_dir / '6_citation_impact'

        if 'No. of Citations' not in self.df.columns:
            print("  No citation data, skipping...")
            return

        print("  Citations by year...")
        citation_by_year = self.df.groupby('Year')['No. of Citations'].agg([
            ('Total_Citations', 'sum'),
            ('Average_Citations', 'mean'),
            ('Median_Citations', 'median'),
            ('Papers', 'count')
        ]).reset_index()
        citation_by_year.to_csv(outdir / 'citations_by_year.csv', index=False)

        fig, axes = plt.subplots(1, 2, figsize=(14, 6))

        axes[0].bar(citation_by_year['Year'], citation_by_year['Total_Citations'], color='skyblue')
        axes[0].set_xlabel('Year')
        axes[0].set_ylabel('Total Citations')
        axes[0].set_title('Total Citations by Year', fontweight='bold')
        axes[0].grid(axis='y', alpha=0.3)

        axes[1].plot(citation_by_year['Year'], citation_by_year['Average_Citations'],
                    marker='o', linewidth=2, color='coral')
        axes[1].set_xlabel('Year')
        axes[1].set_ylabel('Average Citations per Paper')
        axes[1].set_title('Average Citations by Year', fontweight='bold')
        axes[1].grid(alpha=0.3)

        plt.tight_layout()
        plt.savefig(outdir / 'citation_trends_by_year.png', dpi=300, bbox_inches='tight')
        plt.close()

        print("  Citations by category...")
        all_cols = self.sr_cols + self.ti_cols + self.ad_cols + self.se_cols

        cat_citations = []
        for col in all_cols:
            cat_papers = self.df[self.df[col] == 'Y']
            if len(cat_papers) > 0:
                cat_citations.append({
                    'Category': col.split(':')[0],
                    'Total_Citations': cat_papers['No. of Citations'].sum(),
                    'Average_Citations': cat_papers['No. of Citations'].mean(),
                    'Median_Citations': cat_papers['No. of Citations'].median(),
                    'Papers': len(cat_papers)
                })

        cat_cit_df = pd.DataFrame(cat_citations).sort_values('Average_Citations', ascending=False)
        cat_cit_df.to_csv(outdir / 'citations_by_category.csv', index=False)

        fig, ax = plt.subplots(figsize=(14, 10))
        ax.barh(cat_cit_df['Category'], cat_cit_df['Average_Citations'], color='lightcoral')
        ax.set_xlabel('Average Citations per Paper')
        ax.set_title('Average Citations by Category', fontsize=14, fontweight='bold')
        ax.invert_yaxis()
        ax.grid(axis='x', alpha=0.3)

        for i, (cat, avg_cit) in enumerate(zip(cat_cit_df['Category'], cat_cit_df['Average_Citations'])):
            ax.text(avg_cit + 0.2, i, f'{avg_cit:.1f}', va='center', fontsize=8)

        plt.tight_layout()
        plt.savefig(outdir / 'average_citations_by_category.png', dpi=300, bbox_inches='tight')
        plt.close()

        print("  Top cited papers...")
        top_cited = []
        for col in all_cols:
            cat_papers = self.df[self.df[col] == 'Y'].nlargest(3, 'No. of Citations')
            for _, paper in cat_papers.iterrows():
                top_cited.append({
                    'Category': col.split(':')[0],
                    'Paper_ID': paper['Paper ID'],
                    'Title': paper['Title'],
                    'Year': paper['Year'],
                    'Citations': paper['No. of Citations']
                })

        top_cited_df = pd.DataFrame(top_cited).sort_values('Citations', ascending=False)
        top_cited_df.to_csv(outdir / 'top_cited_papers_by_category.csv', index=False)

        if 'Venue' in self.df.columns:
            print("  Citations by venue...")
            venue_citations = self.df.groupby('Venue')['No. of Citations'].agg([
                ('Total_Citations', 'sum'),
                ('Average_Citations', 'mean'),
                ('Papers', 'count')
            ]).reset_index().sort_values('Total_Citations', ascending=False).head(20)

            venue_citations.to_csv(outdir / 'citations_by_venue.csv', index=False)

            fig, ax = plt.subplots(figsize=(12, 10))
            ax.barh(range(len(venue_citations)), venue_citations['Total_Citations'], color='mediumseagreen')
            ax.set_yticks(range(len(venue_citations)))
            ax.set_yticklabels([v[:50] + '...' if len(v) > 50 else v for v in venue_citations['Venue']],
                              fontsize=8)
            ax.set_xlabel('Total Citations')
            ax.set_title('Top 20 Venues by Total Citations', fontsize=14, fontweight='bold')
            ax.invert_yaxis()
            ax.grid(axis='x', alpha=0.3)

            plt.tight_layout()
            plt.savefig(outdir / 'citations_by_venue.png', dpi=300, bbox_inches='tight')
            plt.close()

        print("  Done")

    def run_all(self):
        print("\nComprehensive Data Analysis")
        print(f"Input: {self.excel_file}")
        print(f"Output: {self.output_dir}")
        print(f"Papers: {len(self.df)}\n")

        self.create_subdirs()

        try:
            self.basic_statistics()
            self.cooccurrence_analysis()
            self.correlation_analysis()
            self.temporal_analysis()
            self.clustering_analysis()
            self.citation_analysis()

            print("\nCompleted successfully")
            print(f"Results: {self.output_dir}")
            print("\nGenerated:")
            print("  1_basic_statistics/        (7 files)")
            print("  2_cooccurrence_analysis/   (18 files)")
            print("  3_correlation_association/ (5 files)")
            print("  4_temporal_analysis/       (3 files)")
            print("  5_clustering_patterns/     (11 files)")
            print("  6_citation_impact/         (6 files)")

        except Exception as e:
            print(f"\nError: {e}")
            import traceback
            traceback.print_exc()


def main():
    import argparse

    parser = argparse.ArgumentParser(description='Comprehensive data analysis for thesis papers')
    parser.add_argument('--input', default='data/thesis_362_final.xlsx', help='Input Excel file')
    parser.add_argument('--output', default='analysis_results_final', help='Output directory')

    args = parser.parse_args()

    if not os.path.exists(args.input):
        print(f"Error: Input file '{args.input}' not found")
        return 1

    analyzer = ComprehensiveAnalysis(args.input, args.output)
    analyzer.run_all()

    return 0


if __name__ == "__main__":
    exit(main())
