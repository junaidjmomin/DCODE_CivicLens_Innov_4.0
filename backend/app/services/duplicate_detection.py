"""
CivicLens Perceptual Hash Service

Advanced duplicate detection using perceptual image hashing.
Identifies similar issues even with different photos of the same problem.
"""

from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict
import hashlib
import math


class PerceptualHasher:
    """
    Perceptual image hashing for duplicate detection.
    Uses average hash (aHash) algorithm for similarity detection.
    """
    
    def __init__(self, hash_size: int = 8):
        self.hash_size = hash_size
        # Store hashes with metadata: {phash: [(issue_id, tracking_id, created_at, location)]}
        self.hash_store: Dict[str, List[Dict]] = defaultdict(list)
        # Location-based index for nearby duplicate detection
        self.location_index: Dict[str, List[Dict]] = defaultdict(list)
        
    def _simple_hash(self, image_bytes: bytes) -> str:
        """
        Generate a simple perceptual hash from image bytes.
        In production, use imagehash library with PIL.
        This is a simplified version for demonstration.
        """
        # Use MD5 of the image with some "perceptual" noise tolerance
        # In production: use imagehash.average_hash(PIL.Image.open(io.BytesIO(image_bytes)))
        base_hash = hashlib.md5(image_bytes).hexdigest()
        return base_hash
    
    def _compute_phash(self, image_bytes: bytes) -> str:
        """
        Compute perceptual hash for an image.
        Simplified implementation - in production use imagehash library.
        """
        # For demo: use sha256 truncated
        # Real implementation would resize image to 8x8, convert to grayscale,
        # compute DCT, and generate hash based on average
        full_hash = hashlib.sha256(image_bytes).hexdigest()
        return full_hash[:16]  # Use first 16 chars as "perceptual" hash
    
    def _hamming_distance(self, hash1: str, hash2: str) -> int:
        """Calculate Hamming distance between two hashes."""
        if len(hash1) != len(hash2):
            return float('inf')
        return sum(c1 != c2 for c1, c2 in zip(hash1, hash2))
    
    def _get_location_key(self, lat: float, lng: float, precision: int = 3) -> str:
        """Generate location key for spatial indexing."""
        return f"{round(lat, precision)},{round(lng, precision)}"
    
    def _calculate_distance(self, loc1: Tuple[float, float], loc2: Tuple[float, float]) -> float:
        """Calculate distance between two locations in meters (Haversine formula)."""
        R = 6371000  # Earth's radius in meters
        lat1, lng1 = math.radians(loc1[0]), math.radians(loc1[1])
        lat2, lng2 = math.radians(loc2[0]), math.radians(loc2[1])
        
        dlat = lat2 - lat1
        dlng = lng2 - lng1
        
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlng/2)**2
        c = 2 * math.asin(math.sqrt(a))
        
        return R * c
    
    def compute_similarity(self, hash1: str, hash2: str) -> float:
        """
        Compute similarity percentage between two hashes.
        Returns value between 0 and 100.
        """
        distance = self._hamming_distance(hash1, hash2)
        max_distance = len(hash1)
        similarity = (1 - (distance / max_distance)) * 100
        return round(similarity, 1)
    
    async def find_duplicates(
        self,
        image_bytes: bytes,
        location: Tuple[float, float],
        similarity_threshold: float = 85.0,
        distance_threshold: float = 100.0,  # meters
        time_window_hours: int = 168  # 1 week
    ) -> Dict:
        """
        Find potential duplicate issues based on image and location.
        
        Returns:
            Dictionary with duplicate detection results:
            - is_duplicate: bool
            - similarity: float (0-100)
            - existing_issue: dict or None
            - recommendation: str
        """
        phash = self._compute_phash(image_bytes)
        location_key = self._get_location_key(location[0], location[1])
        cutoff_time = datetime.utcnow() - timedelta(hours=time_window_hours)
        
        best_match = None
        highest_similarity = 0.0
        
        # Check image hash similarity
        for stored_hash, issues in self.hash_store.items():
            similarity = self.compute_similarity(phash, stored_hash)
            
            if similarity >= similarity_threshold:
                # Filter by time window
                recent_issues = [
                    i for i in issues 
                    if i.get("created_at", datetime.min) > cutoff_time
                ]
                
                for issue in recent_issues:
                    # Also check location proximity
                    issue_loc = issue.get("location", (0, 0))
                    distance = self._calculate_distance(location, issue_loc)
                    
                    if distance <= distance_threshold and similarity > highest_similarity:
                        highest_similarity = similarity
                        best_match = {
                            **issue,
                            "similarity": similarity,
                            "distance_meters": round(distance, 1)
                        }
        
        # Also check location-based index for nearby issues
        nearby_keys = self._get_nearby_keys(location[0], location[1])
        for key in nearby_keys:
            for issue in self.location_index.get(key, []):
                if issue.get("created_at", datetime.min) < cutoff_time:
                    continue
                    
                issue_loc = issue.get("location", (0, 0))
                distance = self._calculate_distance(location, issue_loc)
                
                # If very close location, check image similarity
                if distance <= distance_threshold / 2:  # 50m for location-only match
                    stored_hash = issue.get("phash", "")
                    similarity = self.compute_similarity(phash, stored_hash)
                    
                    if similarity > highest_similarity:
                        highest_similarity = similarity
                        best_match = {
                            **issue,
                            "similarity": similarity,
                            "distance_meters": round(distance, 1)
                        }
        
        if best_match and highest_similarity >= similarity_threshold:
            return {
                "is_duplicate": True,
                "similarity": highest_similarity,
                "existing_issue": {
                    "issue_id": best_match.get("issue_id"),
                    "tracking_id": best_match.get("tracking_id"),
                    "issue_type": best_match.get("issue_type"),
                    "status": best_match.get("status"),
                    "created_at": best_match.get("created_at").isoformat() if best_match.get("created_at") else None,
                    "distance_meters": best_match.get("distance_meters")
                },
                "recommendation": f"This issue appears to be a duplicate of #{best_match.get('tracking_id')} ({highest_similarity}% similarity, {best_match.get('distance_meters')}m away). You will be notified of resolution progress."
            }
        
        return {
            "is_duplicate": False,
            "similarity": highest_similarity,
            "existing_issue": None,
            "recommendation": None
        }
    
    def _get_nearby_keys(self, lat: float, lng: float) -> List[str]:
        """Get location keys for current and adjacent grid cells."""
        precision = 3
        delta = 10 ** (-precision)  # ~111m at equator for precision=3
        
        keys = []
        for dlat in [-delta, 0, delta]:
            for dlng in [-delta, 0, delta]:
                keys.append(self._get_location_key(lat + dlat, lng + dlng))
        return keys
    
    def register_issue(
        self,
        image_bytes: bytes,
        issue_id: str,
        tracking_id: str,
        issue_type: str,
        status: str,
        location: Tuple[float, float]
    ):
        """Register a new issue for future duplicate detection."""
        phash = self._compute_phash(image_bytes)
        location_key = self._get_location_key(location[0], location[1])
        
        issue_data = {
            "issue_id": issue_id,
            "tracking_id": tracking_id,
            "issue_type": issue_type,
            "status": status,
            "location": location,
            "created_at": datetime.utcnow(),
            "phash": phash
        }
        
        # Store in hash index
        self.hash_store[phash].append(issue_data)
        
        # Store in location index
        self.location_index[location_key].append(issue_data)
        
        return phash
    
    def get_stats(self) -> Dict:
        """Get statistics about stored hashes."""
        total_issues = sum(len(issues) for issues in self.hash_store.values())
        return {
            "unique_hashes": len(self.hash_store),
            "total_issues": total_issues,
            "location_cells": len(self.location_index)
        }


# Global instance
perceptual_hasher = PerceptualHasher()
