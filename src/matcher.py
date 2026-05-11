"""
Match equivalent markets across Kalshi and Polymarket
Uses keyword overlap to find the same event on both platforms
"""
import re
from typing import List, Tuple, Optional
from difflib import SequenceMatcher

def normalize_title(title: str) -> str:
    """Clean up market title for comparison"""
    title = title.lower()
    # Remove common noise words
    noise = ['will', 'the', 'a', 'an', 'in', 'by', 'on', 'at', 'to', 'of', 'be', 'is', '?', ',', '.']
    words = title.split()
    words = [w for w in words if w not in noise]
    # Remove special chars
    title = ' '.join(words)
    title = re.sub(r'[^a-z0-9 ]', '', title)
    return title.strip()

def similarity_score(a: str, b: str) -> float:
    """Calculate title similarity (0-1)"""
    a_norm = normalize_title(a)
    b_norm = normalize_title(b)
    return SequenceMatcher(None, a_norm, b_norm).ratio()

def extract_keywords(title: str) -> set:
    """Extract meaningful keywords from title"""
    title = normalize_title(title)
    # Keep words > 3 chars (skip short words)
    words = {w for w in title.split() if len(w) > 3}
    return words

def find_matches(
    kalshi_markets: List[dict],
    polymarket_markets: List[dict],
    min_similarity: float = 0.55,
    min_shared_keywords: int = 2
) -> List[Tuple[dict, dict, float]]:
    """
    Find matching markets between platforms.
    Returns list of (kalshi_market, poly_market, similarity_score)
    """
    matches = []

    for k_market in kalshi_markets:
        k_title = k_market.get("title", "")
        k_keywords = extract_keywords(k_title)

        best_score = 0
        best_poly = None

        for p_market in polymarket_markets:
            p_title = p_market.get("title", "")
            p_keywords = extract_keywords(p_title)

            # Must share enough keywords
            shared = k_keywords & p_keywords
            if len(shared) < min_shared_keywords:
                continue

            score = similarity_score(k_title, p_title)
            if score > best_score:
                best_score = score
                best_poly = p_market

        if best_poly and best_score >= min_similarity:
            matches.append((k_market, best_poly, best_score))

    # Sort by similarity descending
    matches.sort(key=lambda x: x[2], reverse=True)

    # Deduplicate (each poly market matched at most once)
    seen_poly = set()
    deduped = []
    for k, p, score in matches:
        pid = p.get("id")
        if pid not in seen_poly:
            seen_poly.add(pid)
            deduped.append((k, p, score))

    return deduped
