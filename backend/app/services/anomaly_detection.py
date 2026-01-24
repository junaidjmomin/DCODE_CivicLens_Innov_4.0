"""
CivicLens Anomaly Detection Service

Spam detection, fake issue identification, and pattern analysis.
"""

from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict
import re
import hashlib


class AnomalyDetector:
    """Detects spam, fake issues, and suspicious patterns."""
    
    def __init__(self):
        # Track submissions per user (in-memory, use Redis in production)
        self.user_submissions: Dict[str, List[datetime]] = defaultdict(list)
        # Track submissions per location (lat/lng hash)
        self.location_submissions: Dict[str, List[datetime]] = defaultdict(list)
        # Track image hashes to detect duplicate images
        self.image_hashes: Dict[str, List[str]] = defaultdict(list)  # hash -> [issue_ids]
        # Spam keywords
        self.spam_keywords = [
            "test", "asdf", "qwerty", "xxx", "spam", "fake",
            "lorem ipsum", "hello world", "testing", "aaa", "bbb"
        ]
        # Suspicious patterns in descriptions
        self.suspicious_patterns = [
            r"(.)\1{5,}",  # Repeated characters (aaaaaaa)
            r"\b(\w+)\s+\1\s+\1\b",  # Repeated words
            r"[A-Z]{10,}",  # All caps text
            r"\$\d+",  # Money mentions (potential scam)
            r"http[s]?://",  # URLs in description
            r"[\d]{10,}",  # Long number sequences
        ]
    
    def _get_location_hash(self, lat: float, lng: float, precision: int = 3) -> str:
        """Generate a hash for a location with given precision."""
        # Round to precision decimal places
        lat_rounded = round(lat, precision)
        lng_rounded = round(lng, precision)
        return f"{lat_rounded},{lng_rounded}"
    
    def _clean_old_records(self, records: List[datetime], hours: int = 24) -> List[datetime]:
        """Remove records older than specified hours."""
        cutoff = datetime.utcnow() - timedelta(hours=hours)
        return [r for r in records if r > cutoff]
    
    async def check_rate_limit(self, user_id: str, limit: int = 10, hours: int = 1) -> Tuple[bool, str]:
        """
        Check if user has exceeded submission rate limit.
        Returns (is_allowed, message)
        """
        # Clean old records
        self.user_submissions[user_id] = self._clean_old_records(
            self.user_submissions[user_id], hours
        )
        
        submission_count = len(self.user_submissions[user_id])
        
        if submission_count >= limit:
            return False, f"Rate limit exceeded. You've submitted {submission_count} issues in the last {hours} hour(s). Please wait before submitting more."
        
        return True, f"Submissions: {submission_count}/{limit}"
    
    def record_submission(self, user_id: str):
        """Record a successful submission for rate limiting."""
        self.user_submissions[user_id].append(datetime.utcnow())
    
    async def check_spam_content(self, title: str, description: Optional[str] = None) -> Tuple[float, List[str]]:
        """
        Check content for spam indicators.
        Returns (spam_score 0-1, list of reasons)
        """
        spam_score = 0.0
        reasons = []
        
        text = f"{title} {description or ''}".lower()
        
        # Check for spam keywords
        for keyword in self.spam_keywords:
            if keyword in text:
                spam_score += 0.2
                reasons.append(f"Contains spam keyword: '{keyword}'")
        
        # Check for suspicious patterns
        for pattern in self.suspicious_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                spam_score += 0.15
                reasons.append(f"Suspicious pattern detected")
        
        # Check title length
        if len(title) < 5:
            spam_score += 0.3
            reasons.append("Title too short")
        
        if len(title) > 200:
            spam_score += 0.2
            reasons.append("Title unusually long")
        
        # Check for all caps
        if title.isupper() and len(title) > 10:
            spam_score += 0.1
            reasons.append("Title is all caps")
        
        # Check for missing description on complex issues
        if not description or len(description.strip()) < 10:
            spam_score += 0.1
            reasons.append("Missing or very short description")
        
        # Cap at 1.0
        spam_score = min(spam_score, 1.0)
        
        return spam_score, reasons
    
    async def check_location_spam(self, lat: float, lng: float, hours: int = 24, limit: int = 5) -> Tuple[bool, str]:
        """
        Check if too many issues reported from same location.
        Returns (is_suspicious, message)
        """
        location_hash = self._get_location_hash(lat, lng)
        
        # Clean old records
        self.location_submissions[location_hash] = self._clean_old_records(
            self.location_submissions[location_hash], hours
        )
        
        count = len(self.location_submissions[location_hash])
        
        if count >= limit:
            return True, f"Multiple issues ({count}) reported from this location recently"
        
        return False, "Location check passed"
    
    def record_location_submission(self, lat: float, lng: float):
        """Record a submission at a location."""
        location_hash = self._get_location_hash(lat, lng)
        self.location_submissions[location_hash].append(datetime.utcnow())
    
    async def check_duplicate_image(self, image_hash: str, issue_id: str) -> Tuple[bool, List[str]]:
        """
        Check if the same image has been submitted before.
        Returns (is_duplicate, list of previous issue_ids)
        """
        previous_issues = self.image_hashes.get(image_hash, [])
        
        if previous_issues:
            return True, previous_issues
        
        return False, []
    
    def record_image_hash(self, image_hash: str, issue_id: str):
        """Record an image hash for duplicate detection."""
        self.image_hashes[image_hash].append(issue_id)
    
    def compute_image_hash(self, image_bytes: bytes) -> str:
        """Compute a hash of image bytes for duplicate detection."""
        return hashlib.md5(image_bytes).hexdigest()
    
    async def analyze_submission(
        self,
        user_id: str,
        title: str,
        description: Optional[str],
        lat: float,
        lng: float,
        image_bytes: Optional[bytes] = None
    ) -> Dict:
        """
        Comprehensive anomaly analysis of a submission.
        Returns analysis results with overall risk assessment.
        """
        results = {
            "is_allowed": True,
            "risk_level": "low",  # low, medium, high
            "spam_score": 0.0,
            "flags": [],
            "warnings": [],
            "blocks": []
        }
        
        # 1. Rate limit check
        rate_allowed, rate_msg = await self.check_rate_limit(user_id)
        if not rate_allowed:
            results["is_allowed"] = False
            results["blocks"].append(rate_msg)
            results["risk_level"] = "high"
        
        # 2. Spam content check
        spam_score, spam_reasons = await self.check_spam_content(title, description)
        results["spam_score"] = spam_score
        
        if spam_score >= 0.7:
            results["is_allowed"] = False
            results["blocks"].append("Content flagged as potential spam")
            results["risk_level"] = "high"
        elif spam_score >= 0.4:
            results["warnings"].extend(spam_reasons)
            results["risk_level"] = "medium"
        elif spam_score > 0:
            results["flags"].extend(spam_reasons)
        
        # 3. Location spam check
        location_suspicious, location_msg = await self.check_location_spam(lat, lng)
        if location_suspicious:
            results["warnings"].append(location_msg)
            if results["risk_level"] == "low":
                results["risk_level"] = "medium"
        
        # 4. Duplicate image check
        if image_bytes:
            image_hash = self.compute_image_hash(image_bytes)
            is_duplicate, prev_issues = await self.check_duplicate_image(image_hash, "")
            if is_duplicate:
                results["warnings"].append(f"Same image used in {len(prev_issues)} previous issue(s)")
                results["flags"].append("duplicate_image")
                if results["risk_level"] == "low":
                    results["risk_level"] = "medium"
        
        # 5. Coordinate validation
        if not (-90 <= lat <= 90) or not (-180 <= lng <= 180):
            results["is_allowed"] = False
            results["blocks"].append("Invalid coordinates")
            results["risk_level"] = "high"
        
        return results


# Global instance
anomaly_detector = AnomalyDetector()
