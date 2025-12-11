#!/usr/bin/env python3
"""
update_citations_enhanced.py
Enhanced version with multiple data sources:
- OpenAlex, Semantic Scholar, Crossref
- IEEE Xplore API
- ACM Digital Library search
- arXiv API
- DBLP database
- Google Scholar (as last resort using scholarly library)

Usage:
  python update_citations_enhanced.py --excel thesis_362.xlsx --start 1 --end 360
  python update_citations_enhanced.py --excel thesis_362.xlsx --only-failed  # Only retry failed papers
"""

import argparse
import os
import re
import sys
import time
import logging
import urllib.parse
from pathlib import Path
from typing import Optional, Tuple, Dict
from dotenv import load_dotenv

try:
    import requests
    import pandas as pd
    from tqdm import tqdm
    import openpyxl
    from bs4 import BeautifulSoup
except ImportError:
    print("Please install required packages:")
    print("  pip install requests pandas tqdm openpyxl beautifulsoup4 lxml")
    sys.exit(1)

# Try to import scholarly for Google Scholar (optional)
try:
    from scholarly import scholarly, ProxyGenerator
    SCHOLARLY_AVAILABLE = True
except ImportError:
    SCHOLARLY_AVAILABLE = False
    logging.info("scholarly not available. Install with: pip install scholarly")

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

DOI_REGEX = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Z0-9]+\b", flags=re.IGNORECASE)
ARXIV_REGEX = re.compile(r"arxiv[:\s/]+(\d{4}\.\d{4,5})", flags=re.IGNORECASE)

HEADERS_DEFAULT = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
}


def normalize_title(t: str) -> str:
    """Normalize title for matching"""
    if not t:
        return ""
    t = t.lower()
    t = re.sub(r"\s+", " ", t)
    t = re.sub(r"[^a-z0-9\s]", "", t)
    return t.strip()


def extract_doi_from_text(text: str) -> Optional[str]:
    """Extract DOI from URL or text"""
    if not text or pd.isna(text):
        return None
    m = DOI_REGEX.search(str(text))
    if m:
        doi = m.group(0).strip()
        # Clean up common issues
        doi = doi.replace("https://doi.org/", "")
        return doi
    return None


def extract_arxiv_id(text: str) -> Optional[str]:
    """Extract arXiv ID from text"""
    if not text or pd.isna(text):
        return None
    m = ARXIV_REGEX.search(str(text))
    if m:
        return m.group(1)
    return None


def get_json(url: str, params: dict = None, headers: dict = None, max_retries: int = 3, sleep_base: float = 1.0):
    """Make HTTP GET request with retries"""
    headers = {**HEADERS_DEFAULT, **(headers or {})}
    for attempt in range(max_retries):
        try:
            resp = requests.get(url, params=params, headers=headers, timeout=30)
            if resp.status_code == 200:
                return resp.json()
            if resp.status_code in (429, 500, 502, 503, 504):
                delay = sleep_base * (2 ** attempt)
                logging.warning(f"Rate limited or server error, retrying in {delay}s...")
                time.sleep(delay)
                continue
            if resp.status_code == 404:
                return None
            logging.warning("GET %s -> %s", resp.url, resp.status_code)
            break
        except requests.exceptions.Timeout:
            logging.warning(f"Timeout on attempt {attempt+1}")
            time.sleep(sleep_base)
            continue
        except Exception as e:
            logging.warning(f"Request failed: {e}")
            if attempt < max_retries - 1:
                time.sleep(sleep_base)
            continue
    return None


# ==================== OpenAlex ====================

def openalex_by_doi(doi: str) -> Tuple[Optional[str], Optional[int]]:
    """Query OpenAlex by DOI"""
    url = f"https://api.openalex.org/works/doi:{doi}"
    data = get_json(url)
    if data and isinstance(data, dict) and data.get("id"):
        openalex_id = data.get("id")
        cited = data.get("cited_by_count")
        return openalex_id, cited if isinstance(cited, int) else None
    return None, None


def openalex_search_title(title: str, year: Optional[int] = None) -> Tuple[Optional[str], Optional[int], Optional[str]]:
    """Search OpenAlex by title with optional year filter"""
    url = "https://api.openalex.org/works"
    params = {"search": title, "per-page": 10}

    if year:
        params["filter"] = f"publication_year:{year}"

    data = get_json(url, params=params)
    if not data or "results" not in data:
        return None, None, None

    best = None
    norm_q = normalize_title(title)

    # Look for exact match
    for r in data["results"]:
        t = r.get("title") or ""
        if normalize_title(t) == norm_q:
            best = r
            break

    # Fallback to first result
    if not best and data["results"]:
        best = data["results"][0]

    if best:
        return best.get("id"), best.get("cited_by_count"), best.get("doi")
    return None, None, None


# ==================== Semantic Scholar ====================

def semanticscholar_by_doi(doi: str) -> Optional[int]:
    """Query Semantic Scholar by DOI"""
    url = f"https://api.semanticscholar.org/graph/v1/paper/DOI:{doi}"
    params = {"fields": "citationCount,title,year,externalIds"}
    data = get_json(url, params=params)
    if data and isinstance(data, dict):
        cc = data.get("citationCount")
        return int(cc) if isinstance(cc, int) else None
    return None


def semanticscholar_by_arxiv(arxiv_id: str) -> Optional[int]:
    """Query Semantic Scholar by arXiv ID"""
    url = f"https://api.semanticscholar.org/graph/v1/paper/ARXIV:{arxiv_id}"
    params = {"fields": "citationCount,title,year,externalIds"}
    data = get_json(url, params=params)
    if data and isinstance(data, dict):
        cc = data.get("citationCount")
        return int(cc) if isinstance(cc, int) else None
    return None


def semanticscholar_search_title(title: str, year: Optional[int] = None) -> Tuple[Optional[str], Optional[int]]:
    """Search Semantic Scholar by title"""
    url = "https://api.semanticscholar.org/graph/v1/paper/search"
    params = {"query": title, "limit": 10, "fields": "title,citationCount,externalIds,year"}

    if year:
        params["year"] = str(year)

    data = get_json(url, params=params)
    if not data or "data" not in data:
        return None, None

    norm_q = normalize_title(title)
    best = None

    # Look for exact match
    for item in data["data"]:
        it_title = item.get("title", "")
        if normalize_title(it_title) == norm_q:
            best = item
            break

    # Fallback to first result
    if not best and data["data"]:
        best = data["data"][0]

    if best:
        paper_id = best.get("paperId")
        cc = best.get("citationCount")
        return paper_id, int(cc) if isinstance(cc, int) else None
    return None, None


# ==================== Crossref ====================

def crossref_by_doi(doi: str) -> Optional[int]:
    """Query Crossref by DOI"""
    url = f"https://api.crossref.org/works/{doi}"
    data = get_json(url)
    try:
        return int(data["message"].get("is-referenced-by-count", 0))
    except Exception:
        return None


def crossref_search_title(title: str, year: Optional[int] = None) -> Tuple[Optional[str], Optional[int]]:
    """Search Crossref by title"""
    url = "https://api.crossref.org/works"
    params = {"query.bibliographic": title, "rows": 10}

    if year:
        params["filter"] = f"from-pub-date:{year},until-pub-date:{year}"

    data = get_json(url, params=params)
    if not data or "message" not in data or "items" not in data["message"]:
        return None, None

    norm_q = normalize_title(title)
    items = data["message"]["items"]
    best = None

    # Look for exact match
    for it in items:
        it_title = " ".join(it.get("title", [])).strip()
        if normalize_title(it_title) == norm_q:
            best = it
            break

    # Fallback to first result
    if not best and items:
        best = items[0]

    if best:
        doi = best.get("DOI")
        cnt = best.get("is-referenced-by-count")
        return doi, int(cnt) if isinstance(cnt, int) else None
    return None, None


# ==================== arXiv API ====================

def arxiv_search(title: str, year: Optional[int] = None) -> Tuple[Optional[str], Optional[str]]:
    """Search arXiv for paper (returns arXiv ID and DOI if available)"""
    url = "http://export.arxiv.org/api/query"
    query = f'ti:"{title}"'

    params = {
        "search_query": query,
        "start": 0,
        "max_results": 5
    }

    try:
        resp = requests.get(url, params=params, timeout=20)
        if resp.status_code != 200:
            return None, None

        # Parse XML response
        from xml.etree import ElementTree as ET
        root = ET.fromstring(resp.content)

        # Namespace
        ns = {'atom': 'http://www.w3.org/2005/Atom'}

        entries = root.findall('atom:entry', ns)
        if not entries:
            return None, None

        norm_q = normalize_title(title)
        best_entry = None

        # Look for exact match
        for entry in entries:
            entry_title = entry.find('atom:title', ns)
            if entry_title is not None and normalize_title(entry_title.text) == norm_q:
                best_entry = entry
                break

        if not best_entry:
            best_entry = entries[0]

        # Extract arXiv ID
        arxiv_id = None
        id_elem = best_entry.find('atom:id', ns)
        if id_elem is not None:
            # ID format: http://arxiv.org/abs/1234.5678v1
            arxiv_match = re.search(r'(\d{4}\.\d{4,5})', id_elem.text)
            if arxiv_match:
                arxiv_id = arxiv_match.group(1)

        # Extract DOI if available
        doi = None
        doi_elem = best_entry.find('atom:doi', ns)
        if doi_elem is not None:
            doi = doi_elem.text

        return arxiv_id, doi

    except Exception as e:
        logging.warning(f"arXiv search failed: {e}")
        return None, None


# ==================== IEEE Xplore ====================

def ieee_search(title: str, year: Optional[int] = None) -> Optional[int]:
    """Search IEEE Xplore by title and extract citation count from page"""
    try:
        # Use IEEE Xplore search
        search_url = "https://ieeexplore.ieee.org/search/searchresult.jsp"
        params = {
            "queryText": title,
            "highlight": "true",
            "returnType": "SEARCH",
            "matchBoolean": "true"
        }

        resp = requests.get(search_url, params=params, headers=HEADERS_DEFAULT, timeout=20)
        if resp.status_code != 200:
            return None

        soup = BeautifulSoup(resp.content, 'html.parser')

        # Look for first search result
        # IEEE structure may change, try multiple selectors
        result_items = soup.find_all('div', class_='List-results-items')
        if not result_items:
            result_items = soup.find_all('xpl-results-item')

        if result_items:
            first_result = result_items[0]

            # Try to find citation count
            # Look for text like "Cited by: 123" or similar
            citation_text = first_result.find(string=re.compile(r'Cited by|Citations?:\s*\d+', re.IGNORECASE))
            if citation_text:
                match = re.search(r'(\d+)', citation_text)
                if match:
                    return int(match.group(1))

            # Alternative: look for citation metadata
            citation_elem = first_result.find('span', class_='citation')
            if citation_elem:
                match = re.search(r'(\d+)', citation_elem.text)
                if match:
                    return int(match.group(1))

        return None

    except Exception as e:
        logging.warning(f"IEEE search failed: {e}")
        return None


# ==================== ACM Digital Library ====================

def acm_search(title: str, year: Optional[int] = None) -> Optional[int]:
    """Search ACM Digital Library"""
    try:
        # ACM DL search
        search_url = "https://dl.acm.org/action/doSearch"
        params = {
            "AllField": title,
            "pageSize": 10
        }

        resp = requests.get(search_url, params=params, headers=HEADERS_DEFAULT, timeout=20)
        if resp.status_code != 200:
            return None

        soup = BeautifulSoup(resp.content, 'html.parser')

        # Look for citation count in first result
        # ACM structure: look for citation metrics
        result_items = soup.find_all('div', class_='issue-item')
        if not result_items:
            result_items = soup.find_all('li', class_='search__item')

        if result_items:
            first_result = result_items[0]

            # Look for citation count
            citation_elem = first_result.find('span', class_='citation')
            if not citation_elem:
                citation_elem = first_result.find(string=re.compile(r'Citations?:\s*\d+', re.IGNORECASE))

            if citation_elem:
                match = re.search(r'(\d+)', str(citation_elem))
                if match:
                    return int(match.group(1))

        return None

    except Exception as e:
        logging.warning(f"ACM search failed: {e}")
        return None


# ==================== DBLP ====================

def dblp_search(title: str, year: Optional[int] = None) -> Optional[str]:
    """Search DBLP for DOI (doesn't provide citations but can find DOI)"""
    try:
        url = "https://dblp.org/search/publ/api"
        params = {
            "q": title,
            "format": "json",
            "h": 10
        }

        data = get_json(url, params=params)
        if not data or "result" not in data or "hits" not in data["result"]:
            return None

        hits = data["result"]["hits"].get("hit", [])
        if not hits:
            return None

        norm_q = normalize_title(title)

        # Look for exact match
        for hit in hits:
            info = hit.get("info", {})
            hit_title = info.get("title", "")
            if normalize_title(hit_title) == norm_q:
                doi = info.get("doi")
                if doi:
                    return doi

        # Fallback to first result
        if hits:
            doi = hits[0].get("info", {}).get("doi")
            if doi:
                return doi

        return None

    except Exception as e:
        logging.warning(f"DBLP search failed: {e}")
        return None


# ==================== Google Scholar ====================

def google_scholar_search(title: str, year: Optional[int] = None) -> Optional[int]:
    """Search Google Scholar using scholarly library (if available)"""
    if not SCHOLARLY_AVAILABLE:
        return None

    try:
        # Search for publication
        search_query = scholarly.search_pubs(title)
        first_result = next(search_query, None)

        if first_result:
            # Check if title matches
            result_title = first_result.get('bib', {}).get('title', '')
            if normalize_title(result_title) == normalize_title(title):
                # Get citation count
                num_citations = first_result.get('num_citations', None)
                if num_citations is not None:
                    return int(num_citations)

        return None

    except Exception as e:
        logging.warning(f"Google Scholar search failed: {e}")
        return None


# ==================== Main Citation Retrieval ====================

def get_citation_count_comprehensive(title: str, year: Optional[int] = None, url: str = None, venue: str = None) -> Tuple[Optional[int], str, Dict]:
    """
    Comprehensive citation retrieval using all available sources.
    Returns (count, source, details_dict)
    """
    details = {
        "openalex": None,
        "semanticscholar": None,
        "crossref": None,
        "ieee": None,
        "acm": None,
        "google_scholar": None,
        "doi_found": None,
        "arxiv_id": None
    }

    # Extract identifiers
    doi = extract_doi_from_text(url) if url else None
    arxiv_id = extract_arxiv_id(str(url) + " " + str(title)) if url or title else None

    logging.info(f"  Initial DOI: {doi}, arXiv: {arxiv_id}")

    # === STAGE 1: DOI-based queries ===
    if doi:
        details["doi_found"] = doi

        # OpenAlex by DOI
        _, oa_cit = openalex_by_doi(doi)
        details["openalex"] = oa_cit
        time.sleep(0.5)

        # Semantic Scholar by DOI
        ss_cit = semanticscholar_by_doi(doi)
        details["semanticscholar"] = ss_cit
        time.sleep(0.5)

        # Crossref by DOI
        cr_cit = crossref_by_doi(doi)
        details["crossref"] = cr_cit
        time.sleep(0.5)

    # === STAGE 2: arXiv-based queries ===
    if arxiv_id:
        details["arxiv_id"] = arxiv_id

        if not details["semanticscholar"]:
            ss_cit = semanticscholar_by_arxiv(arxiv_id)
            details["semanticscholar"] = ss_cit
            time.sleep(0.5)

    # === STAGE 3: Title-based searches ===
    if not any([details["openalex"], details["semanticscholar"], details["crossref"]]):
        logging.info(f"  No results from DOI, trying title search...")

        # OpenAlex title search (may discover DOI)
        _, oa_cit, oa_doi = openalex_search_title(title, year)
        details["openalex"] = oa_cit
        if oa_doi and not doi:
            details["doi_found"] = oa_doi
            doi = oa_doi
            logging.info(f"  Discovered DOI from OpenAlex: {doi}")
        time.sleep(0.5)

        # Semantic Scholar title search
        if not details["semanticscholar"]:
            _, ss_cit = semanticscholar_search_title(title, year)
            details["semanticscholar"] = ss_cit
            time.sleep(0.5)

        # Crossref title search
        if not details["crossref"]:
            cr_doi, cr_cit = crossref_search_title(title, year)
            details["crossref"] = cr_cit
            if cr_doi and not doi:
                details["doi_found"] = cr_doi
                doi = cr_doi
                logging.info(f"  Discovered DOI from Crossref: {doi}")
            time.sleep(0.5)

        # If we discovered a DOI, retry APIs that failed
        if doi and doi != details.get("doi_found"):
            if not details["semanticscholar"]:
                ss_cit = semanticscholar_by_doi(doi)
                details["semanticscholar"] = ss_cit
                time.sleep(0.5)

    # === STAGE 4: Venue-specific searches ===
    if not any([details["openalex"], details["semanticscholar"], details["crossref"]]):
        logging.info(f"  No results yet, trying venue-specific searches...")

        # Check if it's IEEE
        if venue and ("IEEE" in venue.upper() or "ICCV" in venue.upper() or "CVPR" in venue.upper()):
            ieee_cit = ieee_search(title, year)
            details["ieee"] = ieee_cit
            time.sleep(1.0)

        # Check if it's ACM
        if venue and "ACM" in venue.upper():
            acm_cit = acm_search(title, year)
            details["acm"] = acm_cit
            time.sleep(1.0)

    # === STAGE 5: arXiv search (may discover DOI) ===
    if not arxiv_id and not any([details["openalex"], details["semanticscholar"], details["crossref"]]):
        logging.info(f"  Trying arXiv search...")
        arxiv_id, arxiv_doi = arxiv_search(title, year)
        if arxiv_id:
            details["arxiv_id"] = arxiv_id
            ss_cit = semanticscholar_by_arxiv(arxiv_id)
            details["semanticscholar"] = ss_cit
            time.sleep(0.5)

        if arxiv_doi and not doi:
            details["doi_found"] = arxiv_doi
            # Retry with discovered DOI
            _, oa_cit = openalex_by_doi(arxiv_doi)
            details["openalex"] = oa_cit
            time.sleep(0.5)

    # === STAGE 6: DBLP (for DOI discovery) ===
    if not doi:
        logging.info(f"  Trying DBLP for DOI...")
        dblp_doi = dblp_search(title, year)
        if dblp_doi:
            details["doi_found"] = dblp_doi
            # Retry with discovered DOI
            if not details["semanticscholar"]:
                ss_cit = semanticscholar_by_doi(dblp_doi)
                details["semanticscholar"] = ss_cit
                time.sleep(0.5)
            if not details["openalex"]:
                _, oa_cit = openalex_by_doi(dblp_doi)
                details["openalex"] = oa_cit
                time.sleep(0.5)

    # === STAGE 7: Google Scholar (last resort) ===
    if not any([details["openalex"], details["semanticscholar"], details["crossref"], details["ieee"], details["acm"]]):
        logging.info(f"  All else failed, trying Google Scholar...")
        gs_cit = google_scholar_search(title, year)
        details["google_scholar"] = gs_cit
        time.sleep(2.0)  # Be extra polite to Google

    # === Pick best estimate ===
    # Priority: Semantic Scholar > Google Scholar > OpenAlex > IEEE > ACM > Crossref
    if details["semanticscholar"] is not None:
        return details["semanticscholar"], "SemanticScholar", details
    elif details["google_scholar"] is not None:
        return details["google_scholar"], "GoogleScholar", details
    elif details["openalex"] is not None:
        return details["openalex"], "OpenAlex", details
    elif details["ieee"] is not None:
        return details["ieee"], "IEEE", details
    elif details["acm"] is not None:
        return details["acm"], "ACM", details
    elif details["crossref"] is not None:
        return details["crossref"], "Crossref", details
    else:
        return None, "None", details


class CitationUpdater:
    def __init__(self, excel_file: str):
        self.excel_file = excel_file
        self.df = pd.read_excel(excel_file)
        logging.info(f"Loaded Excel file with {len(self.df)} papers")

    def update_row(self, idx: int, citation_count: int, discovered_doi: Optional[str] = None):
        """Update a single row's citation count and URL (if DOI discovered) and save immediately"""
        self.df.at[idx, 'No. of Citations'] = citation_count

        # Update URL with discovered DOI if found and current URL is empty or invalid
        if discovered_doi:
            current_url = self.df.at[idx, 'URL']
            # Update if URL is NaN/empty or doesn't contain a DOI
            if pd.isna(current_url) or not extract_doi_from_text(str(current_url)):
                # Format DOI as proper URL
                if not discovered_doi.startswith('http'):
                    doi_url = f"https://doi.org/{discovered_doi}"
                else:
                    doi_url = discovered_doi
                self.df.at[idx, 'URL'] = doi_url
                logging.info(f"  ✓ Updated URL with discovered DOI: {doi_url}")
                print(f"  ✓ Added DOI to URL column: {doi_url}")

        self.df.to_excel(self.excel_file, index=False)

    def process_range(self, start_idx: int, end_idx: int, only_failed: bool = False):
        """
        Process papers from start_idx to end_idx (1-based, inclusive).
        If only_failed=True, skip papers that already have citation data.
        """
        # Convert to 0-based indices
        start = start_idx - 1
        end = end_idx - 1

        if start < 0 or end >= len(self.df):
            logging.error(f"Index range out of bounds (1 to {len(self.df)})")
            return

        print("\n" + "="*80)
        print("ENHANCED CITATION COUNT UPDATE WORKFLOW")
        print("="*80)
        if only_failed:
            print(f"Processing ONLY FAILED papers from {start_idx} to {end_idx}")
        else:
            print(f"Processing papers {start_idx} to {end_idx} ({end_idx - start_idx + 1} papers)")
        print(f"Excel file: {self.excel_file}")
        print("="*80 + "\n")

        processed = 0
        failed = 0
        skipped = 0

        for idx in range(start, end + 1):
            row = self.df.iloc[idx]
            paper_id = row['Paper ID']
            title = row['Title']
            year = row['Year']
            url = row.get('URL', None)
            venue = row.get('Venue', None)

            # Skip if only_failed and this paper already has citations
            if only_failed and pd.notna(row['No. of Citations']):
                skipped += 1
                continue

            print(f"\n{'='*80}")
            print(f"Processing {paper_id}: {title[:60]}...")
            print(f"  Year: {year}, Venue: {str(venue)[:50] if venue else 'N/A'}")

            try:
                citation_count, source, details = get_citation_count_comprehensive(
                    title=title,
                    year=int(year) if pd.notna(year) else None,
                    url=str(url) if pd.notna(url) else None,
                    venue=str(venue) if pd.notna(venue) else None
                )

                if citation_count is not None:
                    logging.info(f"  ✓ Found {citation_count} citations (source: {source})")
                    print(f"  ✓ Updated: {citation_count} citations from {source}")

                    # Show details
                    detail_str = []
                    for key, val in details.items():
                        if val is not None:
                            detail_str.append(f"{key}={val}")
                    if detail_str:
                        print(f"  Details: {', '.join(detail_str[:3])}")

                    # Extract discovered DOI for URL update
                    discovered_doi = details.get("doi_found")

                    self.update_row(idx, citation_count, discovered_doi)
                    processed += 1
                else:
                    logging.warning(f"  ✗ No citation data found from any source")
                    print(f"  ✗ No citation data found")
                    print(f"  Tried: {', '.join([k for k, v in details.items() if k not in ['doi_found', 'arxiv_id']])}")

                    # Even if no citations found, save discovered DOI if available
                    discovered_doi = details.get("doi_found")
                    if discovered_doi:
                        current_url = self.df.at[idx, 'URL']
                        if pd.isna(current_url) or not extract_doi_from_text(str(current_url)):
                            # Format DOI as proper URL
                            if not discovered_doi.startswith('http'):
                                doi_url = f"https://doi.org/{discovered_doi}"
                            else:
                                doi_url = discovered_doi
                            self.df.at[idx, 'URL'] = doi_url
                            self.df.to_excel(self.excel_file, index=False)
                            logging.info(f"  ✓ Saved discovered DOI to URL (no citations): {doi_url}")
                            print(f"  ✓ Saved DOI to URL: {doi_url}")

                    failed += 1

                # Rate limiting - be extra polite
                time.sleep(3.0)

            except Exception as e:
                logging.exception(f"Error processing {paper_id}: {e}")
                print(f"  ✗ Error: {e}")
                failed += 1

        print(f"\n{'='*80}")
        print("PROCESSING COMPLETE")
        print("="*80)
        print(f"  Successfully updated: {processed}")
        print(f"  Failed/Not found: {failed}")
        if only_failed:
            print(f"  Skipped (already have data): {skipped}")
        print(f"  Total attempted: {processed + failed}")
        print(f"  Excel file: {self.excel_file}")
        print("="*80 + "\n")


def main():
    parser = argparse.ArgumentParser(
        description='Enhanced citation count updater with multiple data sources',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Update all papers
  python update_citations_enhanced.py --excel thesis_362.xlsx --start 1 --end 360

  # Only retry failed papers (ones without citation data)
  python update_citations_enhanced.py --excel thesis_362.xlsx --start 1 --end 360 --only-failed

  # Test on specific range
  python update_citations_enhanced.py --excel thesis_362.xlsx --start 200 --end 210

Data Sources (in priority order):
  1. Semantic Scholar (via DOI or title)
  2. Google Scholar (if scholarly library installed)
  3. OpenAlex (via DOI or title)
  4. IEEE Xplore (for IEEE papers)
  5. ACM Digital Library (for ACM papers)
  6. Crossref (via DOI or title)

Additional features:
  - arXiv API for preprint discovery
  - DBLP for DOI discovery
  - Automatic DOI discovery from multiple sources
        """
    )

    parser.add_argument('--excel', type=str, default='../../data/thesis_362_final.xlsx',
                       help='Excel file to update (default: ../../data/thesis_362_final.xlsx)')
    parser.add_argument('--start', type=int, required=True,
                       help='Start index (1-based, e.g., 1 for first paper)')
    parser.add_argument('--end', type=int, required=True,
                       help='End index (1-based, inclusive)')
    parser.add_argument('--only-failed', action='store_true',
                       help='Only process papers that currently have no citation data')

    args = parser.parse_args()

    # Validate Excel file exists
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

    # Create updater and process
    updater = CitationUpdater(args.excel)
    updater.process_range(args.start, args.end, only_failed=args.only_failed)

    return 0


if __name__ == "__main__":
    exit(main())
