#!/usr/bin/env python3
# GPT-4o-mini paper classification by taxonomy (SR, TI, AD, SE)

import os
import json
import fitz  # PyMuPDF
from openai import OpenAI
import time
from pathlib import Path
import argparse
from dotenv import load_dotenv
import pandas as pd
from datetime import datetime
import re


class ThesisClassifier:
    def __init__(self, api_key, thesis_folder, excel_file):
        self.client = OpenAI(api_key=api_key)
        self.thesis_folder = Path(thesis_folder)
        self.excel_file = excel_file

        self.df = pd.read_excel(excel_file)
        print(f"Loaded Excel file with {len(self.df)} papers")

        self.sr_categories = ['SR-1', 'SR-2', 'SR-3', 'SR-4', 'SR-5', 'SR-6']
        self.ti_categories = ['TI-1', 'TI-2', 'TI-3']
        self.ad_categories = ['AD-1', 'AD-2', 'AD-3', 'AD-4', 'AD-5', 'AD-6', 'AD-7', 'AD-8', 'AD-9']
        self.se_categories = ['SE-1', 'SE-2', 'SE-3', 'SE-4', 'SE-5', 'SE-6', 'SE-7']

    def extract_text_from_pdf(self, pdf_path, max_pages=20):
        try:
            doc = fitz.open(pdf_path)
            text = ""
            max_pages = min(max_pages, len(doc))

            for page_num in range(max_pages):
                page = doc[page_num]
                text += page.get_text()

            doc.close()
            return text
        except Exception as e:
            print(f"  Error reading PDF {pdf_path}: {e}")
            return ""

    def find_pdf_by_title(self, title, year):
        # match PDFs by title + year
        pdf_files = list(self.thesis_folder.glob("*.pdf"))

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

    def extract_authors_from_pdf_filename(self, pdf_path):
        """Extract author name from PDF filename format: 'Author - Year - Title.pdf'"""
        stem = pdf_path.stem
        parts = stem.split(' - ')
        if len(parts) >= 3:
            author_part = parts[0].strip()
            return author_part
        return None

    def classify_with_gpt(self, paper_id, title, year, authors, text_content):
        """Send paper to GPT-4o-mini for classification"""

        system_prompt = """You are an expert research paper classifier specializing in computer graphics, AI, and human-computer interaction.

Your task is to classify research papers into a detailed taxonomy with high accuracy.
Focus on what the paper ACTUALLY DOES (methods, implementations, contributions), not just what it mentions.
Be precise and evidence-based. When uncertain, choose the most conservative classification."""

        user_prompt = f"""Analyze and classify this research paper according to the taxonomy below.

**Paper Information:**
- Paper ID: {paper_id}
- Title: {title}
- Year: {year}
- Authors: {authors}

**Paper Content (first 20 pages):**
{text_content[:25000]}

---

**CLASSIFICATION TAXONOMY:**

**1. SR - Scene Representation (select ALL that apply):**
- SR-1: Raw Sensory / 2D - Uses raw 2D images, videos, or sensor data as primary representation
- SR-2: Geometric 3D explicit - Uses explicit 3D geometry (meshes, point clouds, voxels)
- SR-3: Implicit neural - Uses neural implicit representations (NeRF, neural SDFs, implicit functions)
- SR-4: Explicit learned - Uses learned explicit representations (neural meshes, Gaussian splatting)
- SR-5: Semantic / structured - Uses semantic scene graphs, knowledge graphs, or structured representations
- SR-6: Unspecified / conceptual - Representation type not specified or purely conceptual/theoretical

**2. TI - Type of Interface (select EXACTLY ONE):**
- TI-1: 2D Interfaces - Traditional 2D screens, web interfaces, mobile apps, desktop applications
- TI-2: 3D / Immersive Interfaces - VR/AR headsets, immersive environments, 3D manipulation tools
- TI-3: Not Specified - Interface type not mentioned or not applicable to this work

**3. AD - Application Domain (select ALL that apply):**
- AD-1: Media Content - Images, videos, graphics, content creation (excluding XR applications)
- AD-2: Robotics & Embodied Intelligence - Robotic systems, embodied AI agents, robot navigation/manipulation
- AD-3: Autonomous Driving - Self-driving vehicles, vehicle navigation, driving simulation
- AD-4: Other Industrial Settings - Manufacturing, industrial automation, construction, smart cities
- AD-5: Healthcare - Medical imaging, healthcare applications, patient care, clinical tools
- AD-6: Virtual and Immersive Environments - VR/AR applications, metaverse, virtual worlds, XR experiences
- AD-7: Education & Language Learning - Educational tools, tutoring systems, language learning applications
- AD-8: Security, Ethics & Trust Systems - Security, privacy, ethical AI, deepfake detection, trust mechanisms
- AD-9: Other Software and Data Tools - General software tools, data processing, development tools, other applications

**4. SE - Scene Editing/Interaction (select ALL that apply):**
- SE-1: Geometry Edits - Modifying 3D shapes, geometry editing, mesh operations
- SE-2: Layout Edits - Rearranging objects, spatial layout modifications, scene composition
- SE-3: Appearance Edits - Material changes, lighting, textures, photometric properties, style transfer
- SE-4: Semantic Edits - Changing object labels, meanings, semantic properties, attributes
- SE-5: Behavior / Temporal Edits - Modifying animations, behaviors, temporal aspects, motion
- SE-6: Scene Perception and Analysis - Understanding/analyzing scenes WITHOUT editing (pure perception)
- SE-7: Other Interactions - Other types of interactions not covered above (haptics, accessibility, etc.)

---

**IMPORTANT CLASSIFICATION RULES:**
1. SR: A paper can have multiple SR categories if it uses multiple representation types
2. TI: Select EXACTLY ONE category - the primary interface type
3. AD: A paper can have multiple AD categories if it addresses multiple domains
4. SE: A paper can have multiple SE categories. If it's pure perception/analysis without editing, mark SE-6
5. If unclear, be conservative and mark "N" rather than guessing "Y"

---

**OUTPUT FORMAT:**
Return a JSON object with this EXACT structure:

{{
  "SR": ["SR-1", "SR-3"],
  "TI": "TI-1",
  "AD": ["AD-1", "AD-6"],
  "SE": ["SE-2", "SE-6"],
  "authors_corrected": "Last et al.",
  "reasoning": "Brief explanation: This paper uses 2D images (SR-1) and NeRF (SR-3) for scene representation. It provides a 2D web interface (TI-1) for image editing (AD-1) in VR contexts (AD-6). It enables layout edits (SE-2) and scene analysis (SE-6)."
}}

**CRITICAL**:
- SR, AD, SE are ARRAYS of strings
- TI is a SINGLE string (not an array)
- authors_corrected should be the corrected author name from the PDF content
- reasoning should explain your classification choices
- Return ONLY valid JSON, no other text

Provide your classification now:"""

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.1,
                max_tokens=1500
            )

            result_text = response.choices[0].message.content.strip()
            result_json = json.loads(result_text)

            return result_json

        except Exception as e:
            print(f"  Error calling OpenAI API: {e}")
            return None

    def validate_classification(self, classification):
        """Validate classification response"""
        if not classification:
            return False, "Empty classification"

        # Check required fields
        required_fields = ['SR', 'TI', 'AD', 'SE']
        for field in required_fields:
            if field not in classification:
                return False, f"Missing field: {field}"

        # Validate SR (should be array)
        if not isinstance(classification['SR'], list):
            return False, "SR should be an array"

        # Validate TI (should be single string)
        if not isinstance(classification['TI'], str):
            return False, "TI should be a single string"
        if classification['TI'] not in self.ti_categories:
            return False, f"Invalid TI category: {classification['TI']}"

        # Validate AD (should be array)
        if not isinstance(classification['AD'], list):
            return False, "AD should be an array"

        # Validate SE (should be array)
        if not isinstance(classification['SE'], list):
            return False, "SE should be an array"

        return True, "Valid"

    def generate_summary_string(self, classification):
        """Generate comma-separated summary string"""
        parts = []
        parts.extend(classification['SR'])
        parts.append(classification['TI'])
        parts.extend(classification['AD'])
        parts.extend(classification['SE'])
        return ', '.join(parts)

    def update_excel_row(self, row_idx, classification, authors_corrected):
        """Update a single row in the Excel file with classification results"""

        # Update authors if corrected
        if authors_corrected and authors_corrected != "":
            self.df.at[row_idx, 'Authors'] = authors_corrected

        # Generate summary string
        summary = self.generate_summary_string(classification)
        self.df.at[row_idx, 'Summary of Categorization'] = summary

        # Update SR columns
        for sr_cat in self.sr_categories:
            col_name = f"{sr_cat}: {self.get_category_description(sr_cat)}"
            value = "Y" if sr_cat in classification['SR'] else "N"
            self.df.at[row_idx, col_name] = value

        # Update TI columns
        for ti_cat in self.ti_categories:
            col_name = f"{ti_cat}: {self.get_category_description(ti_cat)}"
            value = "Y" if ti_cat == classification['TI'] else "N"
            self.df.at[row_idx, col_name] = value

        # Update AD columns
        for ad_cat in self.ad_categories:
            col_name = f"{ad_cat}: {self.get_category_description(ad_cat)}"
            value = "Y" if ad_cat in classification['AD'] else "N"
            self.df.at[row_idx, col_name] = value

        # Update SE columns
        for se_cat in self.se_categories:
            col_name = f"{se_cat}: {self.get_category_description(se_cat)}"
            value = "Y" if se_cat in classification['SE'] else "N"
            self.df.at[row_idx, col_name] = value

        # Save Excel file after each update
        self.df.to_excel(self.excel_file, index=False)
        print(f"  ✓ Updated Excel file")

    def get_category_description(self, category_code):
        """Get short description for category code"""
        descriptions = {
            'SR-1': 'Raw Sensory / 2D',
            'SR-2': 'Geometric 3D explicit',
            'SR-3': 'Implicit neural',
            'SR-4': 'Explicit learned',
            'SR-5': 'Semantic / structured',
            'SR-6': 'Unspecified / conceptual',
            'TI-1': '2D Interfaces',
            'TI-2': '3D / Immersive Interfaces',
            'TI-3': 'Not Specified',
            'AD-1': 'Media Content (Images and videos, excluding XR)',
            'AD-2': 'Robotics & Embodied Intelligence',
            'AD-3': 'Autonomous Driving',
            'AD-4': 'Other Industrial Settings',
            'AD-5': 'Healthcare',
            'AD-6': 'Virtual and Immersive Environments',
            'AD-7': 'Education & Language Learning',
            'AD-8': 'Security, Ethics & Trust Systems',
            'AD-9': 'Other Software and Data Tools',
            'SE-1': 'Geometry Edits',
            'SE-2': 'Layout Edits',
            'SE-3': 'Appearance (Photometric / Material) Edits',
            'SE-4': 'Semantic (Meaning / Label) Edits',
            'SE-5': 'Behavior / Temporal Edits',
            'SE-6': 'Scene Perception and Analysis (no editing)',
            'SE-7': 'Other Interactions'
        }
        return descriptions.get(category_code, '')

    def process_single_paper(self, paper_index):
        """Process a single paper by index (0-based DataFrame index)"""

        if paper_index >= len(self.df):
            print(f"  Error: Index {paper_index} out of range (max: {len(self.df)-1})")
            return False

        row = self.df.iloc[paper_index]
        paper_id = row['Paper ID']
        title = row['Title']
        year = row['Year']
        authors = row['Authors']

        print(f"\n{'='*80}")
        print(f"Processing {paper_id}: {title[:60]}...")
        print(f"Year: {year}, Authors: {authors}")

        # Find matching PDF
        pdf_file, match_score = self.find_pdf_by_title(title, year)

        if not pdf_file:
            print(f"  ✗ No matching PDF found")
            return False

        print(f"  ✓ Found PDF: {pdf_file.name[:60]}... (match score: {match_score:.2f})")

        # Extract authors from PDF filename
        authors_from_pdf = self.extract_authors_from_pdf_filename(pdf_file)
        if authors_from_pdf:
            print(f"  Authors from PDF: {authors_from_pdf}")

        # Extract text from PDF
        print(f"  Extracting text from PDF...")
        text_content = self.extract_text_from_pdf(pdf_file)

        if not text_content.strip():
            print(f"  ✗ No text extracted from PDF")
            return False

        print(f"  ✓ Extracted {len(text_content)} characters")

        # Classify with GPT-4o-mini
        print(f"  Analyzing with GPT-4o-mini...")
        classification = self.classify_with_gpt(paper_id, title, year, authors, text_content)

        if not classification:
            print(f"  ✗ Classification failed")
            return False

        # Validate classification
        is_valid, message = self.validate_classification(classification)
        if not is_valid:
            print(f"  ✗ Invalid classification: {message}")
            print(f"  Raw response: {json.dumps(classification, indent=2)}")
            return False

        print(f"  ✓ Classification successful")
        print(f"  SR: {classification['SR']}")
        print(f"  TI: {classification['TI']}")
        print(f"  AD: {classification['AD']}")
        print(f"  SE: {classification['SE']}")
        if 'reasoning' in classification:
            print(f"  Reasoning: {classification['reasoning'][:100]}...")

        # Update Excel file
        authors_corrected = classification.get('authors_corrected', '')
        if authors_corrected and authors_corrected != authors:
            print(f"  Correcting authors: {authors} -> {authors_corrected}")

        self.update_excel_row(paper_index, classification, authors_corrected)

        print(f"  ✓ {paper_id} completed successfully")

        # Rate limiting
        time.sleep(1)

        return True

    def process_range(self, start_index, end_index):
        """Process papers from start_index to end_index (1-based, inclusive)"""

        # Convert to 0-based indices
        start_idx = start_index - 1
        end_idx = end_index - 1

        if start_idx < 0 or end_idx >= len(self.df):
            print(f"Error: Index range out of bounds (1 to {len(self.df)})")
            return

        print(f"\n{'='*80}")
        print(f"THESIS CLASSIFICATION WORKFLOW")
        print(f"{'='*80}")
        print(f"Processing papers {start_index} to {end_index} ({end_index - start_index + 1} papers)")
        print(f"Excel file: {self.excel_file}")
        print(f"Thesis folder: {self.thesis_folder}")
        print(f"Model: GPT-4o-mini")
        print(f"{'='*80}\n")

        processed = 0
        failed = 0

        for idx in range(start_idx, end_idx + 1):
            try:
                if self.process_single_paper(idx):
                    processed += 1
                else:
                    failed += 1
            except Exception as e:
                paper_id = self.df.iloc[idx]['Paper ID']
                print(f"  ✗ Error processing {paper_id}: {e}")
                failed += 1

        print(f"\n{'='*80}")
        print(f"PROCESSING COMPLETE")
        print(f"{'='*80}")
        print(f"  Processed: {processed}")
        print(f"  Failed: {failed}")
        print(f"  Total: {end_index - start_index + 1}")
        print(f"  Excel file updated: {self.excel_file}")
        print(f"{'='*80}\n")


def main():
    parser = argparse.ArgumentParser(
        description='Process thesis PDFs and classify them using GPT-4o-mini',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process papers 5 to 8 (P005-P008)
  python process_thesis.py --start 5 --end 8

  # Process papers 1 to 10
  python process_thesis.py --start 1 --end 10

  # Process single paper (paper 5)
  python process_thesis.py --start 5 --end 5

Note: Indices are 1-based (1 = first paper, 2 = second paper, etc.)
      The script processes one paper at a time and saves after each paper.
        """
    )

    parser.add_argument('--start', type=int, required=True, help='Start index (1-based, e.g., 1 for first paper)')
    parser.add_argument('--end', type=int, required=True, help='End index (1-based, inclusive)')
    parser.add_argument('--thesis-folder', default='../../data/pdfs', help='Folder with thesis PDFs (default: ../../data/pdfs)')
    parser.add_argument('--excel', default='../../data/thesis_362_final.xlsx', help='Excel file to update (default: ../../data/thesis_362_final.xlsx)')
    parser.add_argument('--api-key', help='OpenAI API key (or set OPENAI_API_KEY env var)')

    args = parser.parse_args()

    # Load API key
    load_dotenv()
    api_key = args.api_key or os.getenv('OPENAI_API_KEY')

    if not api_key:
        print("Error: OpenAI API key required. Set OPENAI_API_KEY env var or use --api-key")
        return 1

    # Validate paths
    if not os.path.exists(args.thesis_folder):
        print(f"Error: Thesis folder '{args.thesis_folder}' does not exist")
        return 1

    if not os.path.exists(args.excel):
        print(f"Error: Excel file '{args.excel}' does not exist")
        return 1

    # Validate index range
    if args.start < 1:
        print(f"Error: Start index must be >= 1")
        return 1

    if args.end < args.start:
        print(f"Error: End index must be >= start index")
        return 1

    # Create classifier and process
    classifier = ThesisClassifier(
        api_key=api_key,
        thesis_folder=args.thesis_folder,
        excel_file=args.excel
    )

    classifier.process_range(args.start, args.end)
    return 0


if __name__ == "__main__":
    exit(main())
