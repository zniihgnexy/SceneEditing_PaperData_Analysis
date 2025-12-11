#!/usr/bin/env python3
# Generate final production-ready dataset and benchmark tables

import pandas as pd
import re
from pathlib import Path
from collections import defaultdict

class FinalTableGenerator:
    def __init__(self, input_dir, output_dir):
        self.input_dir = Path(input_dir)
        self.output_dir = Path(output_dir)
        self.removed_entries = []
        self.merge_log = []

        self.invalid_single_words = {
            'N', 'Abstract', 'Goal', 'comparison', 'counting',
            'garden', 'sofa', 'wolf', 'Airplane', 'Car', 'Benevolence'
        }

    def is_invalid(self, name, data_type):
        if not name or str(name).strip() == '':
            return True, "Empty entry"

        name_str = str(name).strip()

        if len(name_str) <= 1:
            return True, "Too short"

        if name_str in self.invalid_single_words:
            return True, "Invalid single word"

        if name_str.count('"') % 2 != 0:
            return True, "Mismatched quotes"

        if name_str.endswith(')') and '(' not in name_str:
            return True, "Orphaned closing paren"

        if name_str.startswith('(') and ')' not in name_str:
            return True, "Orphaned opening paren"

        generic_patterns = [
            r'^\d+-object dataset$',
            r'^\d+ sampled',
            r'train-test split\)',
            r'^\d+hz\)',
            r'^\d+ training images',
            r'^\d+ examples across',
            r'^\d+ user FAQs',
            r'^\d+ generated scene'
        ]
        for pattern in generic_patterns:
            if re.search(pattern, name_str, re.IGNORECASE):
                return True, "Generic description"

        if re.search(r'^Custom\s+', name_str, re.IGNORECASE):
            return True, "Custom/author-specific dataset"

        if name_str.startswith('"') and name_str.count('"') == 3:
            return True, "Misformatted quotes"

        return False, ""

    def get_canonical_name_dataset(self, name):
        name_str = str(name).strip()

        name_str = re.sub(r'^"+|"+$', '', name_str)

        name_lower = name_str.lower()

        if 'scannet' in name_lower:
            if '++' in name_str or 'plus' in name_lower:
                return 'ScanNet++'
            if '200' in name_str:
                return 'ScanNet200'
            if '485' in name_str:
                return 'ScanNet485'
            if '20' in name_str and '200' not in name_str:
                return 'ScanNet20'
            return 'ScanNet'

        if re.search(r'\bcoco\b', name_lower):
            if 'text' in name_lower:
                return 'COCO-Text'
            if 'panoptic' in name_lower:
                return 'COCO Panoptic'
            if 'traffic' in name_lower:
                return 'COCO-Traffic'
            return 'COCO'

        if re.search(r'\bvqa\b', name_lower):
            return 'VQA v2'

        if 'laion' in name_lower:
            if '2b' in name_lower or '2-b' in name_lower:
                return 'LAION-2B'
            if '400m' in name_lower:
                return 'LAION-400M'
            if '1024' in name_str:
                return 'LAION-1024'
            return 'LAION'

        if 'imagenet' in name_lower:
            return 'ImageNet'

        if 'visual genome' in name_lower or name_str == 'VG':
            return 'Visual Genome'

        if 'open images' in name_lower:
            return 'Open Images'

        if 'ai2' in name_lower and 'thor' in name_lower:
            return 'AI2-THOR'

        if 'matterport' in name_lower or 'hm3d' in name_lower:
            if 'hm3dsem' in name_lower or 'semantic' in name_lower:
                return 'HM3D Semantics'
            if 'hm3d' in name_lower or 'habitat-matterport' in name_lower:
                return 'Matterport3D (HM3D)'
            return 'Matterport3D'

        if 'cityscapes' in name_lower:
            return 'Cityscapes'

        if 'ade20k' in name_lower:
            return 'ADE20K'

        if 'activitynet' in name_lower:
            return 'ActivityNet'

        if 'nyu depth' in name_lower or 'nyudepth' in name_lower:
            return 'NYU Depth V2'

        if 'text2shape' in name_lower:
            return 'Text2Shape'

        if 'chartqa' in name_lower and ')' not in name_str:
            return 'ChartQA'

        if 'shapenet' in name_lower and 'part' not in name_lower:
            return 'ShapeNet'

        if 'modelnet' in name_lower:
            if '10' in name_str:
                return 'ModelNet10'
            if '40' in name_str:
                return 'ModelNet40'
            return 'ModelNet'

        core = re.sub(r'\s*\([^)]*\)\s*', '', name_str).strip()
        return core if core else name_str

    def get_canonical_name_benchmark(self, name):
        name_str = str(name).strip()

        name_str = re.sub(r'^"+|"+$', '', name_str)

        name_lower = name_str.lower()

        if re.search(r'\bbleu\b', name_lower):
            if '1' in name_str:
                return 'BLEU-1'
            if '2' in name_str:
                return 'BLEU-2'
            if '3' in name_str:
                return 'BLEU-3'
            return 'BLEU-4'

        if 'cider' in name_lower:
            return 'CIDEr'

        if 'meteor' in name_lower:
            return 'METEOR'

        if 'rouge' in name_lower:
            if 'l' in name_lower:
                return 'ROUGE-L'
            return 'ROUGE'

        if 'spice' in name_lower:
            return 'SPICE'

        if re.search(r'^accuracy', name_lower):
            if '@' in name_str or 'iou' in name_lower:
                return name_str
            if 'acc' in name_lower and len(name_str) < 15:
                return 'Accuracy'
            return 'Accuracy'

        if 'mean average precision' in name_lower or name_lower == 'map':
            if '@' in name_str:
                return name_str
            return 'mAP'

        if re.search(r'\bf[-_]?1\b', name_lower):
            return 'F1'

        if name_lower == 'precision':
            return 'Precision'

        if name_lower == 'recall':
            return 'Recall'

        if 'ssim' in name_lower:
            return 'SSIM'

        if 'lpips' in name_lower:
            return 'LPIPS'

        if 'psnr' in name_lower:
            return 'PSNR'

        if 'success rate' in name_lower and 'spl' not in name_lower:
            return 'Success Rate (SR)'

        if 'spl' in name_lower or 'success weighted by path length' in name_lower:
            return 'SPL'

        core = re.sub(r'\s*\([^)]*\)\s*', '', name_str).strip()
        return core if core else name_str

    def clean_and_merge(self, input_file, data_type):
        print(f"\nProcessing {data_type}...")
        df = pd.read_csv(self.input_dir / input_file)

        name_col = 'Dataset' if data_type == 'datasets' else 'Benchmark'
        original_count = len(df)
        print(f"  Original entries: {original_count}")

        valid_entries = []
        for idx, row in df.iterrows():
            name = row[name_col]
            count = row['Count']

            is_invalid, reason = self.is_invalid(name, data_type)

            if is_invalid:
                self.removed_entries.append({
                    'Original_Name': name,
                    'Count': count,
                    'Type': data_type,
                    'Reason': reason
                })
            else:
                if data_type == 'datasets':
                    canonical = self.get_canonical_name_dataset(name)
                else:
                    canonical = self.get_canonical_name_benchmark(name)

                valid_entries.append({
                    'original': name,
                    'canonical': canonical,
                    'count': count
                })

        valid_df = pd.DataFrame(valid_entries)

        merged_results = []
        for canonical, group in valid_df.groupby('canonical'):
            total_count = group['count'].sum()
            originals = sorted(group['original'].unique())

            if len(originals) > 1:
                self.merge_log.append({
                    'canonical': canonical,
                    'merged_from': originals,
                    'total_count': int(total_count),
                    'type': data_type
                })
                notes = f"Merged from: {'; '.join(originals[:5])}"
                if len(originals) > 5:
                    notes += f" and {len(originals)-5} more"
            else:
                notes = ""

            merged_results.append({
                name_col: canonical,
                'Count': int(total_count),
                'Notes': notes
            })

        result_df = pd.DataFrame(merged_results)
        result_df = result_df.sort_values(by=name_col, key=lambda x: x.str.lower())

        print(f"  Valid entries after merge: {len(result_df)}")
        print(f"  Invalid entries removed: {len(self.removed_entries) - len([e for e in self.removed_entries if e['Type'] != data_type])}")
        print(f"  Merges performed: {len([m for m in self.merge_log if m['type'] == data_type])}")

        return result_df

    def generate_outputs(self):
        print("="*60)
        print("Final Dataset & Benchmark Table Generation")
        print("="*60)

        datasets_df = self.clean_and_merge('recent_datasets_count.csv', 'datasets')
        benchmarks_df = self.clean_and_merge('recent_benchmarks_count.csv', 'benchmarks')

        datasets_df.to_csv(self.output_dir / 'final_datasets_2023_2025.csv', index=False)
        benchmarks_df.to_csv(self.output_dir / 'final_benchmarks_2023_2025.csv', index=False)

        if self.removed_entries:
            removed_df = pd.DataFrame(self.removed_entries)
            removed_df = removed_df.sort_values(by=['Type', 'Count'], ascending=[True, False])
            removed_df.to_csv(self.output_dir / 'removed_entries.csv', index=False)

        self.generate_summary_report(datasets_df, benchmarks_df)

        print("\n" + "="*60)
        print("Generation Complete!")
        print("="*60)
        print("\nGenerated files:")
        print("  - final_datasets_2023_2025.csv")
        print("  - final_benchmarks_2023_2025.csv")
        print("  - removed_entries.csv")
        print("  - cleaning_summary.md")

    def generate_summary_report(self, datasets_df, benchmarks_df):
        print("\nGenerating summary report...")

        report = f"""# Dataset & Benchmark Cleaning Summary

## Overview

Generated final production-ready tables for datasets and benchmarks from papers published 2023-2025.

## Statistics

### Datasets
- **Original entries**: 653
- **Final valid entries**: {len(datasets_df)}
- **Invalid entries removed**: {len([e for e in self.removed_entries if e['Type'] == 'datasets'])}
- **Merges performed**: {len([m for m in self.merge_log if m['type'] == 'datasets'])}

### Benchmarks
- **Original entries**: 1,323
- **Final valid entries**: {len(benchmarks_df)}
- **Invalid entries removed**: {len([e for e in self.removed_entries if e['Type'] == 'benchmarks'])}
- **Merges performed**: {len([m for m in self.merge_log if m['type'] == 'benchmarks'])}

---

## Top 20 Datasets by Count

"""
        top_datasets = datasets_df.nlargest(20, 'Count')
        for idx, row in top_datasets.iterrows():
            notes = f" ({row['Notes']})" if row['Notes'] else ""
            report += f"{idx+1}. **{row['Dataset']}** - {row['Count']} occurrences{notes}\n"

        report += "\n---\n\n## Top 20 Benchmarks by Count\n\n"

        top_benchmarks = benchmarks_df.nlargest(20, 'Count')
        for idx, row in top_benchmarks.iterrows():
            notes = f" ({row['Notes']})" if row['Notes'] else ""
            report += f"{idx+1}. **{row['Benchmark']}** - {row['Count']} occurrences{notes}\n"

        report += "\n---\n\n## Major Merges Performed\n\n"

        dataset_merges = [m for m in self.merge_log if m['type'] == 'datasets']
        dataset_merges_sorted = sorted(dataset_merges, key=lambda x: x['total_count'], reverse=True)

        if dataset_merges_sorted:
            report += "### Datasets\n\n"
            for merge in dataset_merges_sorted[:15]:
                report += f"**{merge['canonical']}** (total: {merge['total_count']})\n"
                report += f"  - Merged from: {', '.join(merge['merged_from'][:5])}"
                if len(merge['merged_from']) > 5:
                    report += f" and {len(merge['merged_from'])-5} more"
                report += "\n\n"

        benchmark_merges = [m for m in self.merge_log if m['type'] == 'benchmarks']
        benchmark_merges_sorted = sorted(benchmark_merges, key=lambda x: x['total_count'], reverse=True)

        if benchmark_merges_sorted:
            report += "### Benchmarks\n\n"
            for merge in benchmark_merges_sorted[:15]:
                report += f"**{merge['canonical']}** (total: {merge['total_count']})\n"
                report += f"  - Merged from: {', '.join(merge['merged_from'][:5])}"
                if len(merge['merged_from']) > 5:
                    report += f" and {len(merge['merged_from'])-5} more"
                report += "\n\n"

        report += "---\n\n## Removed Invalid Entries\n\n"

        removed_datasets = [e for e in self.removed_entries if e['Type'] == 'datasets']
        if removed_datasets:
            report += f"### Datasets ({len(removed_datasets)} removed)\n\n"
            for entry in sorted(removed_datasets, key=lambda x: x['Count'], reverse=True)[:20]:
                report += f"- `{entry['Original_Name']}` (count: {entry['Count']}) - {entry['Reason']}\n"
            if len(removed_datasets) > 20:
                report += f"\n*...and {len(removed_datasets)-20} more*\n"
            report += "\n"

        removed_benchmarks = [e for e in self.removed_entries if e['Type'] == 'benchmarks']
        if removed_benchmarks:
            report += f"### Benchmarks ({len(removed_benchmarks)} removed)\n\n"
            for entry in sorted(removed_benchmarks, key=lambda x: x['Count'], reverse=True)[:20]:
                report += f"- `{entry['Original_Name']}` (count: {entry['Count']}) - {entry['Reason']}\n"
            if len(removed_benchmarks) > 20:
                report += f"\n*...and {len(removed_benchmarks)-20} more*\n"

        with open(self.output_dir / 'cleaning_summary.md', 'w') as f:
            f.write(report)

if __name__ == '__main__':
    input_dir = Path('../8_advanced_categorical')
    output_dir = Path('.')

    generator = FinalTableGenerator(input_dir, output_dir)
    generator.generate_outputs()
