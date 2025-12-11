#!/usr/bin/env python3
# Extract datasets/benchmarks from PDFs using GPT-4o

import argparse
import os
import re
import sys
import time
import json
import logging
from pathlib import Path
from typing import Optional, Tuple, Dict
from dotenv import load_dotenv

try:
    import fitz  # PyMuPDF
    from openai import OpenAI
    import pandas as pd
    from tqdm import tqdm
    import openpyxl
except ImportError:
    print("Please install required packages:")
    print("  pip install PyMuPDF openai pandas tqdm openpyxl python-dotenv")
    sys.exit(1)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")


class DatasetBenchmarkExtractor:
    def __init__(self, api_key: str, thesis_folder: str, excel_file: str):
        self.client = OpenAI(api_key=api_key)
        self.thesis_folder = Path(thesis_folder)
        self.excel_file = excel_file
        self.df = pd.read_excel(excel_file)

        # Add Dataset and Benchmark columns if they don't exist
        if 'Dataset' not in self.df.columns:
            self.df['Dataset'] = None
            logging.info("Added 'Dataset' column to Excel file")

        if 'Benchmark' not in self.df.columns:
            self.df['Benchmark'] = None
            logging.info("Added 'Benchmark' column to Excel file")

        logging.info(f"Loaded Excel file with {len(self.df)} papers")

    def extract_text_from_pdf(self, pdf_path: Path, max_pages: int = 30) -> Tuple[str, str]:
        """
        Extract text from PDF with focus on experiment/evaluation sections.
        Returns (full_text, experiment_text)
        """
        try:
            doc = fitz.open(pdf_path)
            full_text = ""
            experiment_text = ""

            # Keywords for experiment sections
            exp_keywords = [
                'experiment', 'evaluation', 'results', 'dataset', 'benchmark',
                'implementation', 'performance', 'comparison', 'setup',
                'experimental setup', 'experimental results', 'evaluation results'
            ]

            max_pages = min(max_pages, len(doc))

            for page_num in range(max_pages):
                page = doc[page_num]
                page_text = page.get_text()
                full_text += page_text + "\n"

                # Check if this page contains experiment-related content
                page_text_lower = page_text.lower()
                if any(keyword in page_text_lower for keyword in exp_keywords):
                    experiment_text += f"\n--- Page {page_num + 1} ---\n{page_text}\n"

            doc.close()

            # If experiment text is too short, use more of the full text
            if len(experiment_text) < 1000:
                experiment_text = full_text

            return full_text[:40000], experiment_text[:40000]  # Limit size

        except Exception as e:
            logging.error(f"Error reading PDF {pdf_path}: {e}")
            return "", ""

    def find_pdf_by_title(self, title: str, year: int) -> Tuple[Optional[Path], float]:
        """Find PDF file matching the title and year"""
        pdf_files = list(self.thesis_folder.glob("*.pdf"))

        # Clean title for matching
        title_clean = title.lower().strip()
        title_words = set(re.findall(r'\w+', title_clean))

        best_match = None
        best_score = 0.0

        for pdf_file in pdf_files:
            pdf_name = pdf_file.stem.lower()

            # Check if year is in filename
            if str(year) not in pdf_name:
                continue

            # Calculate word overlap
            pdf_words = set(re.findall(r'\w+', pdf_name))
            overlap = len(title_words & pdf_words)

            if len(title_words) > 0:
                score = overlap / len(title_words)
                if score > best_score:
                    best_score = score
                    best_match = pdf_file

        # Require at least 40% word overlap
        if best_score >= 0.4:
            return best_match, best_score

        return None, 0.0

    def extract_with_gpt(self, paper_id: str, title: str, year: int,
                         full_text: str, experiment_text: str) -> Dict[str, str]:
        """
        Use GPT-4o (full model) to extract dataset and benchmark information from paper.
        Returns dict with 'datasets' and 'benchmarks' keys.
        """

        system_prompt = """You are an expert research paper analyst specializing in identifying datasets and benchmarks used in academic papers, particularly in computer vision, AI, robotics, and related fields.

Your task is to carefully read research papers and extract:
1. **Datasets**: The specific datasets used for training, testing, or evaluation
2. **Benchmarks**: The benchmark tasks, metrics, or evaluation protocols used

Focus primarily on the Experiments, Evaluation, Results, and Methods sections.

Important guidelines:
- List only datasets/benchmarks that are CLEARLY MENTIONED and USED in the paper
- Use standard/official names (e.g., "ImageNet", "COCO", "ScanNet")
- If multiple datasets are used, list them separated by semicolons
- If a paper only mentions datasets in passing but doesn't use them, DO NOT include them
- For benchmarks, include evaluation protocols, challenge tasks, or standard metrics
- If no datasets or benchmarks are clearly identified, return empty strings
- Be concise - avoid long descriptions, just list names"""

        user_prompt = f"""Analyze this research paper and extract the datasets and benchmarks used.

**Paper Information:**
- Paper ID: {paper_id}
- Title: {title}
- Year: {year}

**Paper Content (with focus on experimental sections):**

{experiment_text[:25000]}

**Additional Context from Full Paper:**
{full_text[:15000]}

---

**Instructions:**
1. Read the paper carefully, especially the Experiments/Evaluation/Results sections
2. Identify all datasets that were ACTUALLY USED (not just mentioned)
3. Identify all benchmarks, evaluation protocols, or challenge tasks used
4. Return results in JSON format

**Output Format:**
{{
  "datasets": "Dataset1; Dataset2; Dataset3",
  "benchmarks": "Benchmark1; Benchmark2",
  "confidence": "high/medium/low",
  "notes": "Brief note if needed (optional)"
}}

**Examples:**
- If paper uses COCO dataset for object detection: {{"datasets": "COCO", "benchmarks": "Object Detection", "confidence": "high"}}
- If paper uses multiple datasets: {{"datasets": "ImageNet; CIFAR-10; MNIST", "benchmarks": "Image Classification", "confidence": "high"}}
- If paper uses ScanNet with 3D reconstruction benchmark: {{"datasets": "ScanNet", "benchmarks": "3D Scene Reconstruction", "confidence": "high"}}
- If nothing clear: {{"datasets": "", "benchmarks": "", "confidence": "low", "notes": "No clear datasets mentioned"}}

**Important:**
- Only include datasets/benchmarks that are USED in experiments
- Use official names when possible
- Keep it concise
- If unsure, mark confidence as "low" or "medium"

Provide your analysis now in valid JSON format:"""

        try:
            response = self.client.chat.completions.create(
                model="gpt-5-mini",  # Using GPT-4o full model for higher accuracy
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                response_format={"type": "json_object"},
                # temperature=0.0,  # Zero temperature for maximum accuracy and consistency
                # max_tokens=2000  # Increased for more detailed responses
            )

            result_text = response.choices[0].message.content.strip()
            result_json = json.loads(result_text)

            return result_json

        except Exception as e:
            logging.error(f"Error calling OpenAI API: {e}")
            return {"datasets": "", "benchmarks": "", "confidence": "error", "notes": str(e)}

    def update_row(self, idx: int, datasets: str, benchmarks: str):
        """Update a single row's dataset and benchmark columns and save immediately"""
        self.df.at[idx, 'Dataset'] = datasets if datasets else None
        self.df.at[idx, 'Benchmark'] = benchmarks if benchmarks else None
        self.df.to_excel(self.excel_file, index=False)

    def process_single_paper(self, paper_index: int) -> bool:
        """Process a single paper by index (0-based DataFrame index)"""

        if paper_index >= len(self.df):
            logging.error(f"Index {paper_index} out of range (max: {len(self.df)-1})")
            return False

        row = self.df.iloc[paper_index]
        paper_id = row['Paper ID']
        title = row['Title']
        year = row['Year']

        print(f"\n{'='*80}")
        print(f"Processing {paper_id}: {title[:60]}...")
        print(f"Year: {year}")

        # Find matching PDF
        pdf_file, match_score = self.find_pdf_by_title(title, year)

        if not pdf_file:
            logging.warning(f"No matching PDF found for {paper_id}")
            print(f"  ✗ No matching PDF found")
            return False

        logging.info(f"Found PDF: {pdf_file.name} (match score: {match_score:.2f})")
        print(f"  ✓ Found PDF: {pdf_file.name[:50]}... (score: {match_score:.2f})")

        # Extract text from PDF
        print(f"  Extracting text from PDF...")
        full_text, experiment_text = self.extract_text_from_pdf(pdf_file)

        if not full_text.strip():
            logging.warning(f"No text extracted from PDF for {paper_id}")
            print(f"  ✗ No text extracted from PDF")
            return False

        logging.info(f"Extracted {len(full_text)} chars (full), {len(experiment_text)} chars (experiments)")
        print(f"  ✓ Extracted text: {len(full_text)} chars total, {len(experiment_text)} chars from experiments")

        # Extract datasets and benchmarks using GPT
        print(f"  Analyzing with GPT-4o (full model)...")
        result = self.extract_with_gpt(paper_id, title, year, full_text, experiment_text)

        datasets = result.get("datasets", "").strip()
        benchmarks = result.get("benchmarks", "").strip()
        confidence = result.get("confidence", "unknown")
        notes = result.get("notes", "")

        if datasets or benchmarks:
            print(f"  ✓ Extraction successful (confidence: {confidence})")
            if datasets:
                print(f"    Datasets: {datasets}")
            if benchmarks:
                print(f"    Benchmarks: {benchmarks}")
            if notes:
                print(f"    Notes: {notes}")

            self.update_row(paper_index, datasets, benchmarks)
            print(f"  ✓ Updated Excel file")

            # Rate limiting
            time.sleep(2)
            return True
        else:
            print(f"  ⚠ No datasets or benchmarks found (confidence: {confidence})")
            if notes:
                print(f"    Notes: {notes}")

            # Still save empty results to mark as processed
            self.update_row(paper_index, "", "")
            print(f"  ✓ Marked as processed (no data found)")

            # Rate limiting
            time.sleep(2)
            return True

    def process_range(self, start_idx: int, end_idx: int, only_empty: bool = False):
        """
        Process papers from start_idx to end_idx (1-based, inclusive).
        If only_empty=True, skip papers that already have dataset/benchmark data.
        """
        # Convert to 0-based indices
        start = start_idx - 1
        end = end_idx - 1

        if start < 0 or end >= len(self.df):
            logging.error(f"Index range out of bounds (1 to {len(self.df)})")
            return

        print("\n" + "="*80)
        print("DATASET & BENCHMARK EXTRACTION WORKFLOW")
        print("="*80)
        if only_empty:
            print(f"Processing ONLY EMPTY papers from {start_idx} to {end_idx}")
        else:
            print(f"Processing papers {start_idx} to {end_idx} ({end_idx - start_idx + 1} papers)")
        print(f"Excel file: {self.excel_file}")
        print(f"Thesis folder: {self.thesis_folder}")
        print(f"Model: GPT-4o (full model for maximum accuracy)")
        print("="*80 + "\n")

        processed = 0
        failed = 0
        skipped = 0

        for idx in range(start, end + 1):
            row = self.df.iloc[idx]

            # Skip if only_empty and this paper already has data
            if only_empty:
                has_dataset = pd.notna(row.get('Dataset')) and row.get('Dataset') != ""
                has_benchmark = pd.notna(row.get('Benchmark')) and row.get('Benchmark') != ""
                if has_dataset or has_benchmark:
                    skipped += 1
                    continue

            try:
                if self.process_single_paper(idx):
                    processed += 1
                else:
                    failed += 1
            except Exception as e:
                paper_id = row['Paper ID']
                logging.exception(f"Error processing {paper_id}: {e}")
                print(f"  ✗ Error: {e}")
                failed += 1

        print(f"\n{'='*80}")
        print("PROCESSING COMPLETE")
        print("="*80)
        print(f"  Successfully processed: {processed}")
        print(f"  Failed: {failed}")
        if only_empty:
            print(f"  Skipped (already have data): {skipped}")
        print(f"  Total attempted: {processed + failed}")
        print(f"  Excel file: {self.excel_file}")
        print("="*80 + "\n")


def main():
    parser = argparse.ArgumentParser(
        description='Extract dataset and benchmark information from papers using GPT-4o (full model)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process all papers
  python extract_datasets_benchmarks.py --excel thesis_362.xlsx --start 1 --end 360

  # Only process papers without dataset/benchmark data
  python extract_datasets_benchmarks.py --excel thesis_362.xlsx --start 1 --end 360 --only-empty

  # Test on first 10 papers
  python extract_datasets_benchmarks.py --excel thesis_362.xlsx --start 1 --end 10

  # Run with nohup
  nohup python extract_datasets_benchmarks.py --excel thesis_362.xlsx --start 1 --end 360 --only-empty > dataset_extraction.log 2>&1 &

Note:
  - Uses GPT-4o (full model) for analysis (requires OpenAI API key in .env file)
  - Higher accuracy than mini version, but slower and more expensive
  - Focuses on experiment/evaluation sections of papers
  - Creates 'Dataset' and 'Benchmark' columns if they don't exist
  - Only updates these two columns, preserves all other data
  - Saves after each paper
        """
    )

    parser.add_argument('--excel', type=str, default='../../data/thesis_362_final.xlsx',
                       help='Excel file to update (default: ../../data/thesis_362_final.xlsx)')
    parser.add_argument('--start', type=int, required=True,
                       help='Start index (1-based, e.g., 1 for first paper)')
    parser.add_argument('--end', type=int, required=True,
                       help='End index (1-based, inclusive)')
    parser.add_argument('--thesis-folder', type=str, default='../../data/pdfs',
                       help='Folder with thesis PDFs (default: ../../data/pdfs)')
    parser.add_argument('--only-empty', action='store_true',
                       help='Only process papers that have no dataset/benchmark data')
    parser.add_argument('--api-key', type=str,
                       help='OpenAI API key (or set OPENAI_API_KEY in .env)')

    args = parser.parse_args()

    # Load API key
    load_dotenv()
    api_key = args.api_key or os.getenv('OPENAI_API_KEY')

    if not api_key:
        logging.error("OpenAI API key required. Set OPENAI_API_KEY in .env or use --api-key")
        return 1

    # Validate paths
    if not os.path.exists(args.thesis_folder):
        logging.error(f"Thesis folder '{args.thesis_folder}' does not exist")
        return 1

    if not os.path.exists(args.excel):
        logging.error(f"Excel file '{args.excel}' does not exist")
        return 1

    # Validate index range
    if args.start < 1:
        logging.error("Start index must be >= 1")
        return 1

    if args.end < args.start:
        logging.error("End index must be >= start index")
        return 1

    # Create extractor and process
    extractor = DatasetBenchmarkExtractor(
        api_key=api_key,
        thesis_folder=args.thesis_folder,
        excel_file=args.excel
    )

    extractor.process_range(args.start, args.end, only_empty=args.only_empty)

    return 0


if __name__ == "__main__":
    exit(main())
