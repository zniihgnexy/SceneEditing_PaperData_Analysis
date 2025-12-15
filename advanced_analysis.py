#!/usr/bin/env python3
# Generates analysis_results_final folder 8_advanced_categorical from thesis_362_final.xlsx

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from scipy.stats import chi2_contingency
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
import statsmodels.api as sm
from statsmodels.discrete.discrete_model import Logit
import json
import warnings
warnings.filterwarnings('ignore')

class AdvancedAnalysis:
    def __init__(self, excel_file, output_dir):
        self.excel_file = excel_file
        self.output_dir = Path(output_dir)
        self.base_output = self.output_dir / '8_advanced_categorical'
        self.base_output.mkdir(parents=True, exist_ok=True)

        self.df = None
        self.sr_cols = [f'SR-{i}' for i in range(1, 7)]
        self.ti_cols = [f'TI-{i}' for i in range(1, 4)]
        self.ad_cols = [f'AD-{i}' for i in range(1, 10)]
        self.se_cols = [f'SE-{i}' for i in range(1, 8)]
        self.all_cat_cols = self.sr_cols + self.ti_cols + self.ad_cols + self.se_cols

        self.key_facts = {}

    def load_and_clean_data(self):
        print("Loading and cleaning data...")
        self.df = pd.read_excel(self.excel_file)
        self.df = self.df[self.df['Year'].isin([2023, 2024, 2025])]

        col_mapping = {}
        for col in self.df.columns:
            for code in self.all_cat_cols:
                if col.startswith(code):
                    col_mapping[col] = code
                    break

        self.df.rename(columns=col_mapping, inplace=True)

        for col in self.all_cat_cols:
            if col in self.df.columns:
                self.df[col] = (self.df[col] == 'Y').astype(int)

        if 'Year' in self.df.columns:
            self.df['Year'] = pd.to_numeric(self.df['Year'], errors='coerce')

        if 'No. of Citations' in self.df.columns:
            self.df['citations'] = pd.to_numeric(self.df['No. of Citations'], errors='coerce').fillna(0)

        print(f"  Loaded {len(self.df)} papers")
        print(f"  Year range: {self.df['Year'].min():.0f} - {self.df['Year'].max():.0f}")

    def create_categorical_factors(self):
        print("2. Constructing categorical factors...")
        outdir = self.base_output

        self.df['is_perception'] = self.df['SE-6']
        edit_cols = ['SE-1', 'SE-2', 'SE-3', 'SE-4', 'SE-5', 'SE-7']
        self.df['has_any_edit'] = self.df[edit_cols].max(axis=1)

        def assign_pe_cat(row):
            if row['is_perception'] == 1 and row['has_any_edit'] == 0:
                return 'perception_only'
            elif row['is_perception'] == 0 and row['has_any_edit'] == 1:
                return 'editing_only'
            elif row['is_perception'] == 1 and row['has_any_edit'] == 1:
                return 'both'
            else:
                return 'neither'

        self.df['PE_cat'] = self.df.apply(assign_pe_cat, axis=1)

        def get_dominant_category(row, cols):
            freqs = self.df[cols].sum().sort_values(ascending=False)
            for col in freqs.index:
                if row[col] == 1:
                    return col
            return 'None'

        self.df['SR_dom'] = self.df.apply(lambda row: get_dominant_category(row, self.sr_cols), axis=1)
        self.df['TI_dom'] = self.df.apply(lambda row: get_dominant_category(row, self.ti_cols), axis=1)
        self.df['AD_dom'] = self.df.apply(lambda row: get_dominant_category(row, self.ad_cols), axis=1)

        def count_items(val):
            if pd.isna(val) or str(val).strip() == '':
                return 0
            return len([x for x in str(val).split(';') if x.strip()])

        self.df['has_dataset'] = self.df['Dataset'].apply(lambda x: 1 if pd.notna(x) and str(x).strip() else 0)
        self.df['has_benchmark'] = self.df['Benchmark'].apply(lambda x: 1 if pd.notna(x) and str(x).strip() else 0)
        self.df['has_both'] = ((self.df['has_dataset'] == 1) & (self.df['has_benchmark'] == 1)).astype(int)
        self.df['num_datasets'] = self.df['Dataset'].apply(count_items)
        self.df['num_benchmarks'] = self.df['Benchmark'].apply(count_items)

        summary = {
            'SR_dom': self.df['SR_dom'].value_counts().to_dict(),
            'TI_dom': self.df['TI_dom'].value_counts().to_dict(),
            'AD_dom': self.df['AD_dom'].value_counts().to_dict(),
            'PE_cat': self.df['PE_cat'].value_counts().to_dict()
        }

        summary_df = pd.DataFrame([
            {'Factor': 'SR_dom', 'Category': k, 'Count': v, 'Percentage': v/len(self.df)*100}
            for k, v in summary['SR_dom'].items()
        ] + [
            {'Factor': 'TI_dom', 'Category': k, 'Count': v, 'Percentage': v/len(self.df)*100}
            for k, v in summary['TI_dom'].items()
        ] + [
            {'Factor': 'AD_dom', 'Category': k, 'Count': v, 'Percentage': v/len(self.df)*100}
            for k, v in summary['AD_dom'].items()
        ] + [
            {'Factor': 'PE_cat', 'Category': k, 'Count': v, 'Percentage': v/len(self.df)*100}
            for k, v in summary['PE_cat'].items()
        ])

        summary_df.to_csv(outdir / 'categorical_factors_distribution.csv', index=False)

        fig, ax = plt.subplots(figsize=(10, 6))
        pe_counts = self.df['PE_cat'].value_counts()
        pe_counts.plot(kind='bar', ax=ax, color='steelblue')
        ax.set_xlabel('Perception-Editing Category')
        ax.set_ylabel('Count')
        ax.set_title('Distribution of Perception-Editing Categories')
        plt.xticks(rotation=45, ha='right')
        plt.tight_layout()
        plt.savefig(outdir / 'pe_category_distribution.png', dpi=300, bbox_inches='tight')
        plt.close()

        print(f"  Created {len(self.df)} categorical assignments")

    def pe_gap_analysis(self):
        print("3. Perception-Editing Gap Analysis...")
        outdir = self.base_output

        for factor, factor_name in [('SR_dom', 'SR'), ('TI_dom', 'TI'), ('AD_dom', 'AD')]:
            ct = pd.crosstab(self.df[factor], self.df['PE_cat'])
            ct_pct = ct.div(ct.sum(axis=1), axis=0) * 100
            combined = ct.copy()
            for col in ct.columns:
                combined[f'{col}_pct'] = ct_pct[col]
            combined.to_csv(outdir / f'pe_gap_by_{factor.lower()}.csv')

        ct_year = pd.crosstab(self.df['Year'], self.df['PE_cat'])
        ct_year_pct = ct_year.div(ct_year.sum(axis=1), axis=0) * 100
        combined_year = ct_year.copy()
        for col in ct_year.columns:
            combined_year[f'{col}_pct'] = ct_year_pct[col]
        combined_year.to_csv(outdir / 'pe_gap_by_year.csv')

        yearly_props = self.df.groupby('Year').agg({
            'PE_cat': lambda x: (x == 'perception_only').mean()
        }).rename(columns={'PE_cat': 'prop_perception_only'})

        yearly_props['prop_any_edit'] = self.df.groupby('Year')['PE_cat'].apply(
            lambda x: ((x == 'editing_only') | (x == 'both')).mean()
        )

        fig, ax = plt.subplots(figsize=(12, 6))
        ax.plot(yearly_props.index, yearly_props['prop_perception_only'],
                marker='o', label='Perception Only', linewidth=2)
        ax.plot(yearly_props.index, yearly_props['prop_any_edit'],
                marker='s', label='Any Editing', linewidth=2)
        ax.set_xlabel('Year')
        ax.set_ylabel('Proportion')
        ax.set_title('Temporal Evolution: Perception vs Editing')
        ax.legend()
        ax.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.savefig(outdir / 'pe_gap_temporal_evolution.png', dpi=300, bbox_inches='tight')
        plt.close()

        df_model = self.df.dropna(subset=['SR_dom', 'TI_dom', 'AD_dom', 'Year']).copy()
        df_model = df_model[df_model['SR_dom'] != 'None']
        df_model = df_model[df_model['TI_dom'] != 'None']
        df_model = df_model[df_model['AD_dom'] != 'None']

        df_model['year_std'] = (df_model['Year'] - df_model['Year'].mean()) / df_model['Year'].std()

        X = pd.get_dummies(df_model[['SR_dom', 'TI_dom', 'AD_dom']], drop_first=True, dtype=float)
        X['year_std'] = df_model['year_std'].values
        X = sm.add_constant(X, has_constant='add')
        y = df_model['has_any_edit'].values

        try:
            model = Logit(y, X.astype(float)).fit(disp=0)

            with open(outdir / 'logistic_regression_editing.txt', 'w') as f:
                f.write(str(model.summary()))

            odds_ratios = np.exp(model.params)
            conf_int = np.exp(model.conf_int())
            odds_df = pd.DataFrame({
                'Variable': model.params.index,
                'Odds_Ratio': odds_ratios.values,
                'CI_Lower': conf_int[0].values,
                'CI_Upper': conf_int[1].values,
                'P_Value': model.pvalues.values
            })
            odds_df.to_csv(outdir / 'logistic_regression_odds_ratios.csv', index=False)

            print(f"  Logistic regression completed (n={len(df_model)})")
        except Exception as e:
            print(f"  Warning: Logistic regression failed: {e}")

    def archetypal_coupling(self):
        print("4. Archetypal Coupling Analysis...")
        outdir = self.base_output

        triples = self.df.groupby(['SR_dom', 'TI_dom', 'AD_dom']).size().reset_index(name='count')
        triples = triples[triples['count'] >= 5].sort_values('count', ascending=False)
        triples.to_csv(outdir / 'archetypal_triples.csv', index=False)

        self.key_facts['top_triples'] = triples.head(3).to_dict('records')

        def cramers_v(x, y):
            ct = pd.crosstab(x, y)
            chi2, _, _, _ = chi2_contingency(ct)
            n = ct.sum().sum()
            min_dim = min(ct.shape[0] - 1, ct.shape[1] - 1)
            if min_dim == 0:
                return 0
            return np.sqrt(chi2 / (n * min_dim))

        pairs = [
            ('SR_dom', 'TI_dom'),
            ('SR_dom', 'AD_dom'),
            ('TI_dom', 'AD_dom')
        ]

        cramers_results = []
        for pair in pairs:
            df_clean = self.df[(self.df[pair[0]] != 'None') & (self.df[pair[1]] != 'None')]
            v = cramers_v(df_clean[pair[0]], df_clean[pair[1]])
            cramers_results.append({
                'Pair': f'{pair[0]} × {pair[1]}',
                'Cramers_V': v
            })

        cramers_df = pd.DataFrame(cramers_results).sort_values('Cramers_V', ascending=False)
        cramers_df.to_csv(outdir / 'cramers_v_associations.csv', index=False)

        self.key_facts['cramers_v'] = cramers_df.to_dict('records')

        strongest = cramers_df.iloc[0]
        pair_name = strongest['Pair']
        var1, var2 = [x.strip() for x in pair_name.split('×')]

        df_clean = self.df[(self.df[var1] != 'None') & (self.df[var2] != 'None')]
        ct = pd.crosstab(df_clean[var1], df_clean[var2])
        ct.to_csv(outdir / 'strongest_association_contingency.csv')

        fig, ax = plt.subplots(figsize=(12, 8))
        sns.heatmap(ct, annot=True, fmt='d', cmap='YlOrRd', ax=ax)
        ax.set_title(f'Strongest Association: {pair_name} (Cramér\'s V = {strongest["Cramers_V"]:.3f})')
        plt.tight_layout()
        plt.savefig(outdir / 'strongest_association_heatmap.png', dpi=300, bbox_inches='tight')
        plt.close()

        print(f"  Found {len(triples)} archetypal triples (≥5 papers)")
        print(f"  Strongest association: {pair_name} (V={strongest['Cramers_V']:.3f})")

    def advanced_clustering(self):
        print("5. Advanced Clustering Analysis...")
        outdir = self.base_output

        feature_cols = self.all_cat_cols + ['has_dataset', 'has_benchmark']
        X = self.df[feature_cols].fillna(0).values

        pca = PCA(n_components=2, random_state=42)
        X_pca = pca.fit_transform(X)

        emb_df = pd.DataFrame({
            'PC1': X_pca[:, 0],
            'PC2': X_pca[:, 1],
            'Year': self.df['Year'].values
        })
        emb_df.to_csv(outdir / 'clustering_feature_matrix.csv', index=False)

        fig, ax = plt.subplots(figsize=(10, 8))
        scatter = ax.scatter(X_pca[:, 0], X_pca[:, 1], c=self.df['Year'],
                            cmap='viridis', alpha=0.6, s=50)
        plt.colorbar(scatter, ax=ax, label='Year')
        ax.set_xlabel(f'PC1 ({pca.explained_variance_ratio_[0]*100:.1f}%)')
        ax.set_ylabel(f'PC2 ({pca.explained_variance_ratio_[1]*100:.1f}%)')
        ax.set_title('2D PCA Projection Colored by Year')
        plt.tight_layout()
        plt.savefig(outdir / 'clustering_2d_scatter_by_year.png', dpi=300, bbox_inches='tight')
        plt.close()

        k_values = [5, 6, 7]
        silhouette_scores = []

        for k in k_values:
            kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
            labels = kmeans.fit_predict(X)
            score = silhouette_score(X, labels)
            silhouette_scores.append({'k': k, 'silhouette_score': score})

            self.df[f'cluster_k{k}'] = labels

            labels_df = pd.DataFrame({
                'Paper_ID': self.df.get('Paper ID', range(len(self.df))),
                'Cluster': labels
            })
            labels_df.to_csv(outdir / f'clustering_k{k}_labels.csv', index=False)

            self.df['cit_per_year'] = self.df['citations'] / (2025 - self.df['Year'] + 1)

            summaries = []
            for cluster_id in range(k):
                cluster_df = self.df[self.df[f'cluster_k{k}'] == cluster_id]

                summary = {
                    'Cluster': cluster_id,
                    'Count': len(cluster_df),
                    'Mean_Year': cluster_df['Year'].mean(),
                    'Mean_Citations': cluster_df['citations'].mean(),
                    'Mean_Cit_Per_Year': cluster_df['cit_per_year'].mean()
                }

                for col in ['SR_dom', 'TI_dom', 'AD_dom', 'PE_cat']:
                    dist = cluster_df[col].value_counts(normalize=True)
                    top = dist.index[0] if len(dist) > 0 else 'None'
                    summary[f'Top_{col}'] = top
                    summary[f'Top_{col}_pct'] = dist.iloc[0] * 100 if len(dist) > 0 else 0

                summaries.append(summary)

            summary_df = pd.DataFrame(summaries)
            summary_df.to_csv(outdir / f'clustering_k{k}_summaries.csv', index=False)

            fig, ax = plt.subplots(figsize=(10, 8))
            for cluster_id in range(k):
                mask = labels == cluster_id
                ax.scatter(X_pca[mask, 0], X_pca[mask, 1],
                          label=f'Cluster {cluster_id}', alpha=0.6, s=50)
            ax.set_xlabel(f'PC1 ({pca.explained_variance_ratio_[0]*100:.1f}%)')
            ax.set_ylabel(f'PC2 ({pca.explained_variance_ratio_[1]*100:.1f}%)')
            ax.set_title(f'K-Means Clustering (k={k})')
            ax.legend()
            plt.tight_layout()
            plt.savefig(outdir / f'clustering_k{k}_scatter.png', dpi=300, bbox_inches='tight')
            plt.close()

            print(f"  k={k}: silhouette={score:.3f}")

        silh_df = pd.DataFrame(silhouette_scores)
        silh_df.to_csv(outdir / 'clustering_silhouette_scores.csv', index=False)

    def citation_regression(self):
        print("6. Citation Impact Regression...")
        outdir = self.base_output

        self.df['cit_per_year'] = self.df['citations'] / (2025 - self.df['Year'] + 1)
        self.df['log_citpy'] = np.log1p(self.df['cit_per_year'])

        def assign_year_group(year):
            if year <= 2022:
                return '<=2022'
            elif year == 2023:
                return '2023'
            elif year == 2024:
                return '2024'
            else:
                return '2025'

        self.df['year_group'] = self.df['Year'].apply(assign_year_group)

        self.df['num_datasets_capped'] = self.df['num_datasets'].clip(upper=6)
        self.df['num_benchmarks_capped'] = self.df['num_benchmarks'].clip(upper=6)

        df_reg = self.df.dropna(subset=['log_citpy', 'SR_dom', 'AD_dom']).copy()
        df_reg = df_reg[df_reg['SR_dom'] != 'None']
        df_reg = df_reg[df_reg['AD_dom'] != 'None']

        X_vars = ['has_dataset', 'has_benchmark', 'num_datasets_capped', 'num_benchmarks_capped']
        X = df_reg[X_vars].copy().astype(float)

        X_cat = pd.get_dummies(df_reg[['SR_dom', 'AD_dom', 'year_group']], drop_first=True, dtype=float)
        X = pd.concat([X, X_cat], axis=1)
        X = sm.add_constant(X, has_constant='add')
        y = df_reg['log_citpy'].values

        try:
            model = sm.OLS(y, X.astype(float)).fit()

            with open(outdir / 'citation_regression_full_summary.txt', 'w') as f:
                f.write(str(model.summary()))

            coef_df = pd.DataFrame({
                'Variable': model.params.index,
                'Coefficient': model.params.values,
                'Std_Error': model.bse.values,
                'P_Value': model.pvalues.values,
                'CI_Lower': model.conf_int()[0].values,
                'CI_Upper': model.conf_int()[1].values
            })
            coef_df.to_csv(outdir / 'citation_regression_coefficients.csv', index=False)

            infra_coefs = coef_df[coef_df['Variable'].isin(X_vars)]
            self.key_facts['citation_uplift'] = infra_coefs.to_dict('records')

            print(f"  Citation regression completed (n={len(df_reg)}, R²={model.rsquared:.3f})")
        except Exception as e:
            print(f"  Warning: Citation regression failed: {e}")

        adoption = self.df.groupby(['SR_dom', 'AD_dom']).agg({
            'has_dataset': ['count', 'mean'],
            'has_benchmark': 'mean',
            'has_both': 'mean'
        }).reset_index()

        adoption.columns = ['SR_dom', 'AD_dom', 'Count', 'Pct_Dataset', 'Pct_Benchmark', 'Pct_Both']
        adoption = adoption[adoption['Count'] >= 5]
        adoption['Pct_Dataset'] *= 100
        adoption['Pct_Benchmark'] *= 100
        adoption['Pct_Both'] *= 100
        adoption.to_csv(outdir / 'infrastructure_adoption_by_sr_ad.csv', index=False)

        pivot = adoption.pivot(index='SR_dom', columns='AD_dom', values='Pct_Both')

        fig, ax = plt.subplots(figsize=(12, 8))
        sns.heatmap(pivot, annot=True, fmt='.1f', cmap='YlGnBu', ax=ax, cbar_kws={'label': '% with Both'})
        ax.set_title('Infrastructure Adoption: % Papers with Both Dataset & Benchmark')
        plt.tight_layout()
        plt.savefig(outdir / 'infrastructure_adoption_heatmap.png', dpi=300, bbox_inches='tight')
        plt.close()

    def export_key_numbers(self):
        print("7. Exporting key quantitative facts...")
        outdir = self.base_output

        pe_cat_dist = self.df['PE_cat'].value_counts(normalize=True).to_dict()
        pe_cat_dist = {k: float(v) for k, v in pe_cat_dist.items()}

        yearly_pe = self.df.groupby('Year')['PE_cat'].value_counts(normalize=True).unstack(fill_value=0)
        early_years = yearly_pe.loc[yearly_pe.index <= 2022].mean()
        recent_years = yearly_pe.loc[yearly_pe.index >= 2024].mean()

        changes = {}
        for cat in ['perception_only', 'editing_only', 'both']:
            if cat in early_years.index and cat in recent_years.index:
                changes[cat] = float(recent_years[cat] - early_years[cat])

        facts = {
            'total_papers': int(len(self.df)),
            'pe_category_distribution': pe_cat_dist,
            'temporal_changes': changes,
            'top_archetypal_triples': self.key_facts.get('top_triples', []),
            'cramers_v_associations': self.key_facts.get('cramers_v', []),
            'citation_uplift_infrastructure': self.key_facts.get('citation_uplift', [])
        }

        with open(outdir / 'quantitative_facts.json', 'w') as f:
            json.dump(facts, f, indent=2)

        with open(outdir / 'quantitative_facts.md', 'w') as f:
            f.write('# Quantitative Facts Summary\n\n')
            f.write(f'**Total Papers**: {facts["total_papers"]}\n\n')

            f.write('## Perception-Editing Distribution\n')
            for cat, pct in pe_cat_dist.items():
                f.write(f'- {cat}: {pct*100:.1f}%\n')
            f.write('\n')

            f.write('## Temporal Changes (<=2022 vs >=2024)\n')
            for cat, change in changes.items():
                f.write(f'- {cat}: {change*100:+.1f} percentage points\n')
            f.write('\n')

            if 'top_triples' in self.key_facts and self.key_facts['top_triples']:
                f.write('## Top 3 Archetypal Triples\n')
                for i, triple in enumerate(self.key_facts['top_triples'][:3], 1):
                    f.write(f'{i}. {triple.get("SR_dom", "")}, {triple.get("TI_dom", "")}, '
                           f'{triple.get("AD_dom", "")} (n={triple.get("count", 0)})\n')
                f.write('\n')

            if 'cramers_v' in self.key_facts:
                f.write('## Cramér\'s V Associations\n')
                for assoc in self.key_facts['cramers_v']:
                    f.write(f'- {assoc["Pair"]}: V = {assoc["Cramers_V"]:.3f}\n')

        print(f"  Exported facts to JSON and markdown")

    def run_all(self):
        print("="*60)
        print("Advanced Categorical & Statistical Analysis")
        print("="*60)

        self.load_and_clean_data()
        self.create_categorical_factors()
        self.pe_gap_analysis()
        self.archetypal_coupling()
        self.advanced_clustering()
        self.citation_regression()
        self.export_key_numbers()

        print("\n" + "="*60)
        print(f"Analysis complete! Results in: {self.base_output}")
        print("="*60)

if __name__ == '__main__':
    analysis = AdvancedAnalysis(
        excel_file='data/thesis_362_final.xlsx',
        output_dir='analysis_results_final'
    )
    analysis.run_all()
