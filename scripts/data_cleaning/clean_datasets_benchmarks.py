#!/usr/bin/env python3
# Clean dataset and benchmark tables using GPT API

import pandas as pd
import openai
from dotenv import load_dotenv
import os
import json
from pathlib import Path
import time

class DataCleaner:
    def __init__(self, api_key, input_dir, output_dir):
        self.client = openai.OpenAI(api_key=api_key)
        self.input_dir = Path(input_dir)
        self.output_dir = Path(output_dir)
        self.merge_log = []
        self.invalid_entries = []
        self.total_tokens = 0

    def process_batch(self, batch, data_type):
        batch_text = "\n".join([f"- {name} (count: {count})" for name, count in batch])

        prompt = f"""You are a data cleaning expert. Analyze these {data_type} entries and provide cleaning instructions.

{data_type.upper()} CONTEXT:
- Datasets: Named collections of data (e.g., ScanNet, ImageNet, COCO)
- Benchmarks: Evaluation metrics or tasks (e.g., Accuracy, BLEU, mAP)

TASK:
1. Identify INVALID entries:
   - Formatting errors (mismatched quotes, orphaned parentheses)
   - Incomplete phrases (fragments ending mid-sentence)
   - Single words that aren't {data_type} names (e.g., "N", "Abstract", "Goal")
   - Generic descriptions (e.g., "30-object dataset", "10 sampled for user study)")
   - Orphaned parentheses without content

2. Standardize and merge SIMILAR entries (BE AGGRESSIVE):
   - Case variations: "ScanNet" + "scannet" → "ScanNet"
   - Family consolidation: "COCO", "MS-COCO", "MSCOCO", "COCO 2017" → "COCO"
   - Version variants: "ScanNet v2", "ScanNetV2", "ScanNet (ScanNet200)" → "ScanNet"
   - Metric variations: "BLEU", "BLEU-4", "BLEU (BLEU-1, BLEU-4)" → "BLEU"
   - Remove parenthetical clarifications when merging

ENTRIES TO ANALYZE:
{batch_text}

Return a JSON array where each object has:
{{
  "original": "exact original name",
  "canonical": "standardized name (or 'INVALID' if entry should be flagged)",
  "reason": "brief explanation (max 10 words)"
}}

Be aggressive in merging related entries. Use the most common/standard name as canonical."""

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                response_format={"type": "json_object"}
            )

            self.total_tokens += response.usage.total_tokens

            result = json.loads(response.choices[0].message.content)

            if 'results' in result:
                mappings = result['results']
            elif isinstance(result, list):
                mappings = result
            else:
                mappings = [result]

            return mappings

        except Exception as e:
            print(f"  Warning: Batch processing failed: {e}")
            return [{"original": name, "canonical": name, "reason": "API error"} for name, _ in batch]

    def clean_file(self, filename, data_type):
        print(f"\nCleaning {data_type}...")
        df = pd.read_csv(self.input_dir / filename)

        original_count = len(df)
        print(f"  Original entries: {original_count}")

        name_col = 'Dataset' if data_type == 'datasets' else 'Benchmark'
        entries = list(zip(df[name_col], df['Count']))

        batch_size = 25
        all_mappings = {}

        for i in range(0, len(entries), batch_size):
            batch = entries[i:i+batch_size]
            print(f"  Processing batch {i//batch_size + 1}/{(len(entries)-1)//batch_size + 1}...", end='')

            mappings = self.process_batch(batch, data_type)

            for mapping in mappings:
                original = mapping.get('original', '')
                canonical = mapping.get('canonical', original)
                reason = mapping.get('reason', '')

                all_mappings[original] = {
                    'canonical': canonical,
                    'reason': reason
                }

            print(" done")
            time.sleep(1)

        df['canonical_name'] = df[name_col].map(lambda x: all_mappings.get(x, {}).get('canonical', x))
        df['reason'] = df[name_col].map(lambda x: all_mappings.get(x, {}).get('reason', ''))

        merged_data = []
        for canonical, group in df.groupby('canonical_name'):
            is_invalid = canonical == 'INVALID'

            if is_invalid:
                for _, row in group.iterrows():
                    merged_data.append({
                        name_col: row[name_col],
                        'Count': row['Count'],
                        'Invalid_Flag': 'YES',
                        'Notes': row['reason']
                    })
                    self.invalid_entries.append({
                        'type': data_type,
                        'name': row[name_col],
                        'count': row['Count'],
                        'reason': row['reason']
                    })
            else:
                total_count = group['Count'].sum()
                merged_from = list(group[name_col].unique())

                merged_data.append({
                    name_col: canonical,
                    'Count': int(total_count),
                    'Invalid_Flag': '',
                    'Notes': ''
                })

                if len(merged_from) > 1:
                    self.merge_log.append({
                        'type': data_type,
                        'canonical': canonical,
                        'merged_from': merged_from,
                        'total_count': int(total_count),
                        'individual_counts': [int(group[group[name_col] == name]['Count'].iloc[0]) for name in merged_from]
                    })

        cleaned_df = pd.DataFrame(merged_data)
        cleaned_df = cleaned_df.sort_values(by=name_col, key=lambda x: x.str.lower())

        output_file = filename.replace('.csv', '_cleaned.csv')
        cleaned_df.to_csv(self.output_dir / output_file, index=False)

        valid_count = len(cleaned_df[cleaned_df['Invalid_Flag'] == ''])
        invalid_count = len(cleaned_df[cleaned_df['Invalid_Flag'] == 'YES'])

        print(f"  Cleaned entries: {valid_count} valid + {invalid_count} flagged")
        print(f"  Reduction: {original_count} → {len(cleaned_df)} ({(1 - len(cleaned_df)/original_count)*100:.1f}% reduction)")

        return cleaned_df, all_mappings

    def generate_report(self):
        print("\nGenerating cleaning report...")

        report_md = f"""# Dataset & Benchmark Cleaning Report

## Summary Statistics

### Datasets
- **Merges performed**: {len([m for m in self.merge_log if m['type'] == 'datasets'])}
- **Invalid entries flagged**: {len([e for e in self.invalid_entries if e['type'] == 'datasets'])}

### Benchmarks
- **Merges performed**: {len([m for m in self.merge_log if m['type'] == 'benchmarks'])}
- **Invalid entries flagged**: {len([e for e in self.invalid_entries if e['type'] == 'benchmarks'])}

### API Usage
- **Total tokens used**: {self.total_tokens:,}
- **Estimated cost**: ${self.total_tokens * 0.00015 / 1000:.4f}

---

## Merge Details

"""

        for data_type in ['datasets', 'benchmarks']:
            merges = [m for m in self.merge_log if m['type'] == data_type]
            if merges:
                report_md += f"### {data_type.capitalize()} Merged\n\n"
                for merge in sorted(merges, key=lambda x: x['total_count'], reverse=True)[:20]:
                    report_md += f"**{merge['canonical']}** (total: {merge['total_count']})\n"
                    report_md += f"  - Merged from: {', '.join(merge['merged_from'])}\n"
                    report_md += f"  - Counts: {merge['individual_counts']}\n\n"

                if len(merges) > 20:
                    report_md += f"*...and {len(merges) - 20} more merges*\n\n"

        report_md += "\n---\n\n## Invalid Entries Flagged for Manual Review\n\n"

        for data_type in ['datasets', 'benchmarks']:
            invalids = [e for e in self.invalid_entries if e['type'] == data_type]
            if invalids:
                report_md += f"### {data_type.capitalize()}\n\n"
                for entry in sorted(invalids, key=lambda x: x['count'], reverse=True):
                    report_md += f"- `{entry['name']}` (count: {entry['count']}) - {entry['reason']}\n"
                report_md += "\n"

        with open(self.output_dir / 'cleaning_report.md', 'w') as f:
            f.write(report_md)

        details = {
            'merge_log': self.merge_log,
            'invalid_entries': self.invalid_entries,
            'total_tokens': self.total_tokens,
            'estimated_cost': self.total_tokens * 0.00015 / 1000
        }

        with open(self.output_dir / 'cleaning_details.json', 'w') as f:
            json.dump(details, f, indent=2)

        print(f"  Generated cleaning_report.md")
        print(f"  Generated cleaning_details.json")

def main():
    load_dotenv()

    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        print("Error: OPENAI_API_KEY not found in .env file")
        return

    input_dir = Path('../../analysis_results_final/8_advanced_categorical')
    output_dir = input_dir

    print("="*60)
    print("Dataset & Benchmark Table Cleaning with GPT API")
    print("="*60)

    cleaner = DataCleaner(api_key, input_dir, output_dir)

    cleaner.clean_file('recent_datasets_count.csv', 'datasets')
    cleaner.clean_file('recent_benchmarks_count.csv', 'benchmarks')

    cleaner.generate_report()

    print("\n" + "="*60)
    print("Cleaning complete!")
    print(f"Total API cost: ${cleaner.total_tokens * 0.00015 / 1000:.4f}")
    print("="*60)
    print("\nGenerated files:")
    print("  - recent_datasets_cleaned.csv")
    print("  - recent_benchmarks_cleaned.csv")
    print("  - cleaning_report.md")
    print("  - cleaning_details.json")

if __name__ == '__main__':
    main()
