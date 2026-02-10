"""
CivicLens Perceptual Hash Service

Advanced duplicate detection using perceptual image hashing.
Identifies similar issues even with different photos of the same problem.
"""

from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict
import math
import io
import logging

try:
    import imagehash
    from PIL import Image
    IMAGEHASH_AVAILABLE = True
except ImportError:
    IMAGEHASH_AVAILABLE = False
    logging.warning("imagehash or PIL not installed. Duplicate detection will use fallback hash.")

logger = logging.getLogger(__name__)


class PerceptualHasher:
    """
    Perceptual image hashing for duplicate detection.
    Uses imagehash library for accurate perceptual hashing.
    Falls back to simple hashing if imagehash not available.
    """
    
    def __init__(self, hash_size: int = 8):
        self.hash_size = hash_size
        # Store hashes with metadata: {phash: [(issue_id, tracking_id, created_at, location)]}
        self.hash_store: Dict[str, List[Dict]] = defaultdict(list)
        # Location-based index for nearby duplicate detection
        self.location_index: Dict[str, List[Dict]] = defaultdict(list)
        self.available = IMAGEHASH_AVAILABLE
        
    def _compute_phash(self, image_bytes: bytes) -> str:
        """
        Compute perceptual hash for an image using imagehash library.
        Uses average_hash as the primary stored hash.
        Falls back to MD5 if imagehash not available.
        """
        if not IMAGEHASH_AVAILABLE:
            import hashlib
            return hashlib.md5(image_bytes).hexdigest()
        
        try:
            img = Image.open(io.BytesIO(image_bytes))
            phash = imagehash.average_hash(img, hash_size=self.hash_size)
            return str(phash)
        except Exception as e:
            logger.error(f"Error computing perceptual hash: {e}")
            import hashlib
            return hashlib.md5(image_bytes).hexdigest()

    def _compute_multi_hash(self, image_bytes: bytes) -> dict:
        """
        Compute multiple perceptual hashes for more robust duplicate detection.
        Uses average_hash, difference_hash, and perceptual_hash.
        Returns dict of hash_type -> hash_string.
        """
        if not IMAGEHASH_AVAILABLE:
            import hashlib
            md5 = hashlib.md5(image_bytes).hexdigest()
            return {"ahash": md5, "dhash": md5, "phash": md5}
        
        try:
            img = Image.open(io.BytesIO(image_bytes))
            return {
                "ahash": str(imagehash.average_hash(img, hash_size=self.hash_size)),
                "dhash": str(imagehash.dhash(img, hash_size=self.hash_size)),
                "phash": str(imagehash.phash(img, hash_size=self.hash_size)),
            }
        except Exception as e:
            logger.error(f"Error computing multi-hash: {e}")
            import hashlib
            md5 = hashlib.md5(image_bytes).hexdigest()
            return {"ahash": md5, "dhash": md5, "phash": md5}
    
    def _hamming_distance(self, hash1: str, hash2: str) -> int:
        """
        Calculate Hamming distance between two hashes.
        Works with both hex strings and binary hash objects.
        """
        try:
            # If imagehash objects, convert to string
            hash1_str = str(hash1)
            hash2_str = str(hash2)
            
            # Convert hex strings to binary for proper hamming distance
            if len(hash1_str) > 20 and all(c in '0123456789abcdef' for c in hash1_str):
                # This is a hex hash, convert to binary
                hash1_bin = bin(int(hash1_str, 16))[2:].zfill(len(hash1_str) * 4)
                hash2_bin = bin(int(hash2_str, 16))[2:].zfill(len(hash2_str) * 4)
                return sum(c1 != c2 for c1, c2 in zip(hash1_bin, hash2_bin))
            else:
                # Already binary or other format, compare directly
                if len(hash1_str) != len(hash2_str):
                    # Pad to same length
                    max_len = max(len(hash1_str), len(hash2_str))
                    hash1_str = hash1_str.ljust(max_len, '0')
                    hash2_str = hash2_str.ljust(max_len, '0')
                return sum(c1 != c2 for c1, c2 in zip(hash1_str, hash2_str))
        except Exception as e:
            logger.warning(f"Error computing hamming distance: {e}")
            return 999999  # Return high distance on error
    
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
        Works with both imagehash objects and hex strings.
        """
        distance = self._hamming_distance(hash1, hash2)
        max_distance = len(hash1)
        similarity = (1 - (distance / max_distance)) * 100
        return round(similarity, 1)
    
    async def find_duplicates(
        self,
        image_bytes: bytes,
        location: Tuple[float, float],
        similarity_threshold: float = 80.0,
        distance_threshold: float = 500.0,  # meters (wider net)
        time_window_hours: int = 720  # 30 days
    ) -> Dict:
        """
        Find potential duplicate issues based on image and location.
        Uses multi-hash (aHash + dHash + pHash) and takes the MAX similarity
        across hash types for more robust detection.
        
        Returns:
            Dictionary with duplicate detection results:
            - is_duplicate: bool
            - similarity: float (0-100)
            - existing_issue: dict or None
            - recommendation: str
        """
        multi_hashes = self._compute_multi_hash(image_bytes)
        phash = multi_hashes["ahash"]  # Primary hash for storage
        location_key = self._get_location_key(location[0], location[1])
        cutoff_time = datetime.utcnow() - timedelta(hours=time_window_hours)
        
        best_match = None
        highest_similarity = 0.0
        
        # Check image hash similarity against all stored hashes
        for stored_hash, issues in self.hash_store.items():
            # Multi-hash comparison: take the MAX similarity across hash types
            # This catches duplicates even when one hash type misses them
            similarities = [self.compute_similarity(multi_hashes["ahash"], stored_hash)]
            
            # Also compare dhash and phash against the stored ahash
            # (stored issues only have ahash, but comparing different hash types
            # of the SAME image against each other still helps catch more duplicates)
            for h_type in ["dhash", "phash"]:
                sim = self.compute_similarity(multi_hashes[h_type], stored_hash)
                similarities.append(sim)
            
            similarity = max(similarities)
            
            if similarity >= similarity_threshold:
                # Filter by time window
                recent_issues = [
                    i for i in issues 
                    if i.get("created_at", datetime.min) > cutoff_time
                ]
                
                for issue in recent_issues:
                    # Check location proximity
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
                
                # If nearby, check image similarity with multi-hash
                if distance <= distance_threshold / 2:
                    stored_hash = issue.get("phash", "")
                    if not stored_hash:
                        continue
                    similarities = [
                        self.compute_similarity(multi_hashes[h], stored_hash)
                        for h in ["ahash", "dhash", "phash"]
                    ]
                    similarity = max(similarities)
                    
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
        
        return phash

    async def warm_up(self, db_session_maker):
        """Warm up the cache by loading recent issues from the database."""
        try:
            from sqlalchemy import select
            from app.models.issue import Issue
            from app.models.issue import IssueStatus
            
            async with db_session_maker() as db:
                # Load issues from the last 30 days that aren't resolved
                cutoff = datetime.utcnow() - timedelta(days=30)
                result = await db.execute(
                    select(Issue).where(
                        Issue.created_at >= cutoff
                    )
                )
                issues = result.scalars().all()
                
                count = 0
                for issue in issues:
                    # We can't re-compute phash without original image bytes
                    # but we can store the one from the database if it exists
                    # or skip if we're strictly doing image comparison.
                    # For now, we register them so location-based checks work.
                    
                    # If the issue already has a phash stored in DB/AI analysis, use it
                    stored_phash = issue.ai_analysis.get("phash") if issue.ai_analysis else None
                    
                    if stored_phash:
                        self.register_with_phash(
                            phash=stored_phash,
                            issue_id=str(issue.id),
                            tracking_id=issue.tracking_id,
                            issue_type=issue.issue_type,
                            status=issue.status,
                            location=(issue.latitude, issue.longitude),
                            created_at=issue.created_at
                        )
                        count += 1
                
                logger.info(f"🔥 Duplicate detector warmed up with {count} recent issues")
                return count
        except Exception as e:
            logger.error(f"Error warming up duplicate detector: {e}")
            return 0

    def register_with_phash(
        self,
        phash: str,
        issue_id: str,
        tracking_id: str,
        issue_type: str,
        status: str,
        location: Tuple[float, float],
        created_at: Optional[datetime] = None
    ):
        """Register an issue using a pre-computed phash."""
        location_key = self._get_location_key(location[0], location[1])
        
        issue_data = {
            "issue_id": issue_id,
            "tracking_id": tracking_id,
            "issue_type": issue_type,
            "status": status,
            "location": location,
            "created_at": created_at or datetime.utcnow(),
            "phash": phash
        }
        
        self.hash_store[phash].append(issue_data)
        self.location_index[location_key].append(issue_data)
    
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
