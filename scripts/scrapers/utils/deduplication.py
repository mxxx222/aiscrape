"""
Deduplication utilities for scraped data
"""
import hashlib
import json
from typing import Dict, Any, Optional
from datetime import datetime, timedelta

try:
    from .caching import Cache
except ImportError:
    # Handle case when imported from examples directory
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))
    from caching import Cache


class Deduplicator:
    """Prevent duplicate scraping and storage"""

    def __init__(self, cache_backend: str = "file", ttl_hours: int = 24):
        """
        Initialize deduplicator

        Args:
            cache_backend: Cache backend ("file", "redis", etc.)
            ttl_hours: Time-to-live for deduplication records in hours
        """
        self.cache = Cache(backend=cache_backend)
        self.ttl_seconds = ttl_hours * 3600

    def content_hash(self, data: Dict[str, Any]) -> str:
        """
        Generate stable hash for deduplication

        Uses stable fields only (excludes timestamps and metadata)
        """
        # Exclude volatile fields that change between scrapes
        stable_fields = [
            'advisory_id', 'cve_id', 'title', 'description', 'severity',
            'affected_products', 'references', 'mitigation', 'ioc_type',
            'ioc_value', 'threat_type', 'tags', 'exploit_id', 'platform',
            'exploit_type', 'source_url', 'name', 'vendor', 'version',
            'category', 'player1', 'player2', 'score', 'tournament',
            'surface', 'summary', 'author', 'source'
        ]

        # Extract stable data
        stable_data = {}
        for field in stable_fields:
            if field in data:
                stable_data[field] = data[field]

        # Sort keys for consistent hashing
        json_str = json.dumps(stable_data, sort_keys=True, default=str)
        return hashlib.sha256(json_str.encode()).hexdigest()

    def is_duplicate(self, data: Dict[str, Any], custom_ttl: Optional[int] = None) -> bool:
        """
        Check if content has been scraped recently

        Args:
            data: Scraped data dictionary
            custom_ttl: Custom TTL in seconds (overrides default)

        Returns:
            True if duplicate, False if new content
        """
        hash_key = self.content_hash(data)
        ttl = custom_ttl or self.ttl_seconds
        return self.cache.get(hash_key) is not None

    def mark_scraped(self, data: Dict[str, Any], custom_ttl: Optional[int] = None):
        """
        Mark content as scraped

        Args:
            data: Scraped data dictionary
            custom_ttl: Custom TTL in seconds (overrides default)
        """
        hash_key = self.content_hash(data)
        ttl = custom_ttl or self.ttl_seconds

        # Store timestamp of when we first saw this content
        metadata = {
            "first_seen": datetime.now().isoformat(),
            "ttl": ttl
        }

        self.cache.set(hash_key, metadata, ttl)

    def get_duplicate_info(self, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Get information about when duplicate was first seen

        Args:
            data: Scraped data dictionary

        Returns:
            Dict with first_seen timestamp and TTL, or None if not duplicate
        """
        hash_key = self.content_hash(data)
        return self.cache.get(hash_key)

    def cleanup_expired(self):
        """Clean up expired deduplication records"""
        # Cache backend handles TTL automatically, but this method
        # can be used for manual cleanup if needed
        pass

    def get_stats(self) -> Dict[str, Any]:
        """Get deduplication statistics"""
        # This would require cache backend to expose stats
        # For now, return basic info
        return {
            "backend": self.cache.backend_type if hasattr(self.cache, 'backend_type') else "unknown",
            "ttl_hours": self.ttl_seconds // 3600
        }


class ContentFingerprint:
    """Advanced content fingerprinting for near-duplicate detection"""

    @staticmethod
    def normalize_text(text: str) -> str:
        """Normalize text for comparison"""
        import re

        # Convert to lowercase
        text = text.lower()

        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text.strip())

        # Remove punctuation (keep some for context)
        text = re.sub(r'[^\w\s\-_]', '', text)

        return text

    @staticmethod
    def similarity_hash(text: str, hash_size: int = 64) -> str:
        """
        Generate similarity-preserving hash (simhash-like)

        This creates a hash where similar content produces similar hashes
        """
        import binascii

        # Simple implementation - in production you'd use a proper simhash library
        normalized = ContentFingerprint.normalize_text(text)

        # Create hash from normalized text
        hash_obj = hashlib.md5(normalized.encode())
        return hash_obj.hexdigest()

    @staticmethod
    def is_near_duplicate(text1: str, text2: str, threshold: float = 0.8) -> bool:
        """
        Check if two texts are near-duplicates

        Args:
            text1: First text
            text2: Second text
            threshold: Similarity threshold (0.0-1.0)

        Returns:
            True if texts are similar enough to be considered duplicates
        """
        # Simple Jaccard similarity for demonstration
        # In production, use proper text similarity algorithms
        words1 = set(ContentFingerprint.normalize_text(text1).split())
        words2 = set(ContentFingerprint.normalize_text(text2).split())

        if not words1 or not words2:
            return False

        intersection = len(words1 & words2)
        union = len(words1 | words2)

        similarity = intersection / union if union > 0 else 0.0

        return similarity >= threshold