#!/usr/bin/env python3
# Simple rule-based cleaning of dataset and benchmark tables

import pandas as pd
import re
from pathlib import Path

def is_invalid(name):
    # Check for obvious invalid entries
    if not name or str(name).strip() == '':
        return True, "Empty entry"

    name_str = str(name)

    # Single character or very short
    if len(name_str) <= 2 and not name_str.isdigit():
        return True, "Too short/single char"

    # Mismatched quotes
    if name_str.count('"') % 2 != 0 or name_str.count("'") % 2 != 0:
        return True, "Mismatched quotes"

    # Orphaned parentheses at start or end
    if name_str.strip().endswith(')') and '(' not in name_str:
        return True, "Orphaned closing paren"
    if name_str.strip().startswith('(') and ')' not in name_str:
        return True, "Orphaned opening paren"

    # Generic descriptions
    generic_patterns = [
        r'^\d+-object dataset$',
        r'^\d+ sampled',
        r'train-test split',
        r'^\d+hz\)',
        r'^\d+ training images'
    ]
    for pattern in generic_patterns:
        if re.search(pattern, name_str, re.IGNORECASE):
            return True, "Generic description"

    # Single words that are clearly not names
    single_words_invalid = ['Abstract', 'Goal', 'comparison', 'counting', 'accuracy)', 'N']
    if name_str.strip() in single_words_invalid:
        return True, "Invalid single word"

    return False, ""

def get_canonical_name(name):
    # Standardize common datasets/benchmarks
    name_str = str(name).strip()

    # Remove excessive quotes
    name_str = re.sub(r'^"+|"+$', '', name_str)

    # Common dataset families
    if re.search(r'\bCOCO\b', name_str, re.IGNORECASE):
        if 'panoptic' in name_str.lower():
            return 'COCO Panoptic'
        return 'COCO'

    if re.search(r'\bScanNet\b', name_str, re.IGNORECASE):
        if '200' in name_str:
            return 'ScanNet200'
        if '++' in name_str or 'plus' in name_str.lower():
            return 'ScanNet++'
        return 'ScanNet'

    if re.search(r'\bImageNet\b', name_str, re.IGNORECASE):
        return 'ImageNet'

    if re.search(r'\bLAION\b', name_str, re.IGNORECASE):
        if '2B' in name_str or '2-B' in name_str:
            return 'LAION-2B'
        if '400M' in name_str:
            return 'LAION-400M'
        return 'LAION'

    if re.search(r'\bBLEU\b', name_str, re.IGNORECASE):
        return 'BLEU'

    if re.search(r'\bMatterport', name_str, re.IGNORECASE):
        return 'Matterport3D'

    # Return as-is with basic cleanup
    return name_str

def clean_file(input_file, output_file, data_type):
    print(f"\nCleaning {data_type}...")
    df = pd.read_csv(input_file)

    name_col = 'Dataset' if data_type == 'datasets' else 'Benchmark'
    original_count = len(df)

    # Add canonical names and validity flags
    df['canonical'] = df[name_col].apply(get_canonical_name)
    df['invalid_check'] = df[name_col].apply(lambda x: is_invalid(x))
    df['is_invalid'] = df['invalid_check'].apply(lambda x: x[0])
    df['invalid_reason'] = df['invalid_check'].apply(lambda x: x[1])

    # Group by canonical name
    results = []
    for canonical, group in df.groupby('canonical'):
        is_invalid_group = group['is_invalid'].any()

        if is_invalid_group:
            # Keep invalid entries separate
            for _, row in group.iterrows():
                results.append({
                    name_col: row[name_col],
                    'Count': row['Count'],
                    'Invalid_Flag': 'YES',
                    'Notes': row['invalid_reason']
                })
        else:
            # Merge valid entries
            total_count = group['Count'].sum()
            merged_from = list(group[name_col].unique())

            if len(merged_from) > 1:
                notes = f"Merged from: {'; '.join(merged_from[:3])}"
                if len(merged_from) > 3:
                    notes += f" and {len(merged_from)-3} more"
            else:
                notes = ""

            results.append({
                name_col: canonical,
                'Count': int(total_count),
                'Invalid_Flag': '',
                'Notes': notes
            })

    # Create output dataframe
    output_df = pd.DataFrame(results)
    output_df = output_df.sort_values(by=name_col, key=lambda x: x.str.lower())

    output_df.to_csv(output_file, index=False)

    valid_count = len(output_df[output_df['Invalid_Flag'] == ''])
    invalid_count = len(output_df[output_df['Invalid_Flag'] == 'YES'])

    print(f"  Original: {original_count}")
    print(f"  Valid: {valid_count}")
    print(f"  Invalid: {invalid_count}")
    print(f"  Reduction: {(1 - len(output_df)/original_count)*100:.1f}%")

    return output_df

# Main
input_dir = Path('../../analysis_results_final/8_advanced_categorical')
output_dir = input_dir

print("="*60)
print("Simple Rule-Based Dataset & Benchmark Cleaning")
print("="*60)

datasets_df = clean_file(
    input_dir / 'recent_datasets_count.csv',
    output_dir / 'datasets_cleaned_simple.csv',
    'datasets'
)

benchmarks_df = clean_file(
    input_dir / 'recent_benchmarks_count.csv',
    output_dir / 'benchmarks_cleaned_simple.csv',
    'benchmarks'
)

print("\n" + "="*60)
print("Done! Files generated:")
print("  - datasets_cleaned_simple.csv")
print("  - benchmarks_cleaned_simple.csv")
print("="*60)
