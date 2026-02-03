"""
CivicLens Priority Override Service

Dynamic priority adjustment based on sensitive locations.
Implements context-aware priority boosting for critical areas.
"""

from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import math


class SensitiveLocationType(str, Enum):
    """Types of sensitive locations that trigger priority boost."""
    HOSPITAL = "hospital"
    SCHOOL = "school"
    TEMPLE = "temple"
    CHURCH = "church"
    MOSQUE = "mosque"
    POLICE_STATION = "police_station"
    FIRE_STATION = "fire_station"
    BUS_STAND = "bus_stand"
    RAILWAY_STATION = "railway_station"
    METRO_STATION = "metro_station"
    GOVERNMENT_OFFICE = "government_office"
    MARKET = "market"
    PLAYGROUND = "playground"
    SENIOR_CENTER = "senior_center"
    DISABILITY_CENTER = "disability_center"


@dataclass
class SensitiveLocation:
    """Represents a sensitive location with priority boost info."""
    name: str
    type: SensitiveLocationType
    latitude: float
    longitude: float
    radius_meters: float  # Effective radius
    priority_boost: int   # Points to add to priority
    reasoning: str        # Explanation for the boost


# Priority boost values by location type
PRIORITY_BOOSTS = {
    SensitiveLocationType.HOSPITAL: {
        "boost": 3,
        "radius": 200,
        "reasoning": "Ambulance access route requires immediate attention"
    },
    SensitiveLocationType.SCHOOL: {
        "boost": 3,
        "radius": 150,
        "reasoning": "Child safety zone - high pedestrian vulnerability"
    },
    SensitiveLocationType.POLICE_STATION: {
        "boost": 2,
        "radius": 100,
        "reasoning": "Emergency response route must remain accessible"
    },
    SensitiveLocationType.FIRE_STATION: {
        "boost": 3,
        "radius": 150,
        "reasoning": "Fire engine access critical for emergency response"
    },
    SensitiveLocationType.BUS_STAND: {
        "boost": 2,
        "radius": 100,
        "reasoning": "High pedestrian traffic area with public transport access"
    },
    SensitiveLocationType.RAILWAY_STATION: {
        "boost": 2,
        "radius": 150,
        "reasoning": "Major transit hub with high foot traffic"
    },
    SensitiveLocationType.METRO_STATION: {
        "boost": 2,
        "radius": 100,
        "reasoning": "Urban transit hub requiring clear access"
    },
    SensitiveLocationType.MARKET: {
        "boost": 1,
        "radius": 100,
        "reasoning": "Commercial area with high pedestrian density"
    },
    SensitiveLocationType.PLAYGROUND: {
        "boost": 2,
        "radius": 100,
        "reasoning": "Children's recreation area - safety critical"
    },
    SensitiveLocationType.SENIOR_CENTER: {
        "boost": 2,
        "radius": 100,
        "reasoning": "Elderly pedestrians with mobility challenges"
    },
    SensitiveLocationType.DISABILITY_CENTER: {
        "boost": 3,
        "radius": 100,
        "reasoning": "Accessibility critical for persons with disabilities"
    },
    SensitiveLocationType.TEMPLE: {
        "boost": 1,
        "radius": 75,
        "reasoning": "Religious gathering area with regular foot traffic"
    },
    SensitiveLocationType.CHURCH: {
        "boost": 1,
        "radius": 75,
        "reasoning": "Religious gathering area with regular foot traffic"
    },
    SensitiveLocationType.MOSQUE: {
        "boost": 1,
        "radius": 75,
        "reasoning": "Religious gathering area with regular foot traffic"
    },
    SensitiveLocationType.GOVERNMENT_OFFICE: {
        "boost": 1,
        "radius": 100,
        "reasoning": "Public service access point"
    }
}


# Sample sensitive locations for Mumbai (In production, load from database/API)
MUMBAI_SENSITIVE_LOCATIONS = [
    # Hospitals
    SensitiveLocation("KEM Hospital", SensitiveLocationType.HOSPITAL, 19.0003, 72.8417, 200, 3, "Major public hospital - ambulance access critical"),
    SensitiveLocation("Lilavati Hospital", SensitiveLocationType.HOSPITAL, 19.0509, 72.8296, 200, 3, "Multi-specialty hospital zone"),
    SensitiveLocation("Hinduja Hospital", SensitiveLocationType.HOSPITAL, 19.0384, 72.8403, 200, 3, "Major hospital - emergency access route"),
    SensitiveLocation("Sion Hospital", SensitiveLocationType.HOSPITAL, 19.0401, 72.8630, 200, 3, "Public hospital serving large population"),
    SensitiveLocation("Nair Hospital", SensitiveLocationType.HOSPITAL, 18.9856, 72.8325, 200, 3, "Major municipal hospital"),
    
    # Schools
    SensitiveLocation("Don Bosco High School", SensitiveLocationType.SCHOOL, 19.0448, 72.8199, 150, 3, "School zone - child safety priority"),
    SensitiveLocation("Cathedral School", SensitiveLocationType.SCHOOL, 18.9280, 72.8316, 150, 3, "School zone - high pedestrian activity"),
    SensitiveLocation("St. Xavier's High School", SensitiveLocationType.SCHOOL, 18.9437, 72.8304, 150, 3, "School zone - children's safety critical"),
    
    # Railway Stations
    SensitiveLocation("CST Station", SensitiveLocationType.RAILWAY_STATION, 18.9398, 72.8354, 200, 2, "Major railway terminal - high foot traffic"),
    SensitiveLocation("Dadar Station", SensitiveLocationType.RAILWAY_STATION, 19.0183, 72.8428, 200, 2, "Central railway junction"),
    SensitiveLocation("Bandra Station", SensitiveLocationType.RAILWAY_STATION, 19.0544, 72.8403, 150, 2, "Suburban railway hub"),
    SensitiveLocation("Andheri Station", SensitiveLocationType.RAILWAY_STATION, 19.1197, 72.8468, 200, 2, "Major suburban interchange"),
    
    # Bus Stands
    SensitiveLocation("Kurla Bus Depot", SensitiveLocationType.BUS_STAND, 19.0728, 72.8826, 150, 2, "Major BEST bus depot"),
    SensitiveLocation("Borivali Bus Stand", SensitiveLocationType.BUS_STAND, 19.2307, 72.8567, 150, 2, "Northern suburb bus terminal"),
    
    # Fire Stations
    SensitiveLocation("Byculla Fire Station", SensitiveLocationType.FIRE_STATION, 18.9789, 72.8333, 150, 3, "Fire emergency response zone"),
    SensitiveLocation("Andheri Fire Station", SensitiveLocationType.FIRE_STATION, 19.1136, 72.8697, 150, 3, "Western suburbs fire response"),
    
    # Markets
    SensitiveLocation("Crawford Market", SensitiveLocationType.MARKET, 18.9476, 72.8346, 100, 1, "Historic market - high pedestrian density"),
    SensitiveLocation("Linking Road Market", SensitiveLocationType.MARKET, 19.0637, 72.8325, 100, 1, "Popular shopping area"),
]


class PriorityOverrideService:
    """
    Service for dynamic priority adjustment based on sensitive locations.
    """
    
    def __init__(self):
        self.sensitive_locations: List[SensitiveLocation] = MUMBAI_SENSITIVE_LOCATIONS
    
    def _calculate_distance(self, loc1: Tuple[float, float], loc2: Tuple[float, float]) -> float:
        """Calculate distance between two points in meters using Haversine formula."""
        R = 6371000  # Earth's radius in meters
        lat1, lng1 = math.radians(loc1[0]), math.radians(loc1[1])
        lat2, lng2 = math.radians(loc2[0]), math.radians(loc2[1])
        
        dlat = lat2 - lat1
        dlng = lng2 - lng1
        
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlng/2)**2
        c = 2 * math.asin(math.sqrt(a))
        
        return R * c
    
    def find_nearby_sensitive_locations(
        self,
        latitude: float,
        longitude: float,
        max_distance: float = 300  # meters
    ) -> List[Dict]:
        """
        Find all sensitive locations near the given coordinates.
        
        Returns list of nearby locations with distance and boost info.
        """
        nearby = []
        
        for location in self.sensitive_locations:
            distance = self._calculate_distance(
                (latitude, longitude),
                (location.latitude, location.longitude)
            )
            
            if distance <= max_distance:
                nearby.append({
                    "name": location.name,
                    "type": location.type.value,
                    "distance_meters": round(distance, 1),
                    "priority_boost": location.priority_boost,
                    "reasoning": location.reasoning,
                    "within_radius": distance <= location.radius_meters
                })
        
        # Sort by distance
        nearby.sort(key=lambda x: x["distance_meters"])
        return nearby
    
    def calculate_priority_override(
        self,
        base_priority: int,
        issue_type: str,
        latitude: float,
        longitude: float
    ) -> Dict:
        """
        Calculate priority override based on location context.
        
        Args:
            base_priority: Original priority score (1-10 scale)
            issue_type: Type of issue (pothole, open_manhole, etc.)
            latitude: Issue latitude
            longitude: Issue longitude
            
        Returns:
            Dictionary with override details:
            - original_priority: int
            - final_priority: int
            - boost_applied: int
            - boost_reasons: List[str]
            - nearby_locations: List[Dict]
            - override_reasoning: str
        """
        nearby_locations = self.find_nearby_sensitive_locations(latitude, longitude)
        
        # Calculate total boost
        total_boost = 0
        boost_reasons = []
        
        for loc in nearby_locations:
            if loc["within_radius"]:
                # Apply boost for locations within their effective radius
                total_boost = max(total_boost, loc["priority_boost"])
                boost_reasons.append(f"{loc['name']} ({loc['type']}): +{loc['priority_boost']} - {loc['reasoning']}")
        
        # Calculate final priority (cap at 10)
        final_priority = min(10, base_priority + total_boost)
        
        # Determine priority level name
        priority_levels = {
            (1, 3): "Low",
            (4, 5): "Medium",
            (6, 7): "High",
            (8, 9): "Critical",
            (10, 10): "Emergency"
        }
        
        def get_level(p):
            for (low, high), name in priority_levels.items():
                if low <= p <= high:
                    return name
            return "Unknown"
        
        original_level = get_level(base_priority)
        final_level = get_level(final_priority)
        
        # Generate override reasoning
        if total_boost > 0:
            override_reasoning = f"Priority elevated from {original_level} ({base_priority}) to {final_level} ({final_priority}). "
            if len(boost_reasons) == 1:
                override_reasoning += boost_reasons[0].split(": +")[1].split(" - ")[1]
            else:
                override_reasoning += f"Multiple sensitive locations nearby requiring elevated response."
        else:
            override_reasoning = f"Standard priority: {final_level} ({final_priority}). No sensitive locations detected nearby."
        
        return {
            "original_priority": base_priority,
            "final_priority": final_priority,
            "original_level": original_level,
            "final_level": final_level,
            "boost_applied": total_boost,
            "boost_reasons": boost_reasons,
            "nearby_locations": nearby_locations,
            "override_reasoning": override_reasoning,
            "is_overridden": total_boost > 0
        }
    
    def add_sensitive_location(
        self,
        name: str,
        location_type: SensitiveLocationType,
        latitude: float,
        longitude: float,
        custom_boost: Optional[int] = None,
        custom_radius: Optional[float] = None,
        custom_reasoning: Optional[str] = None
    ):
        """Add a new sensitive location to the service."""
        defaults = PRIORITY_BOOSTS.get(location_type, {"boost": 1, "radius": 100, "reasoning": "Sensitive area"})
        
        location = SensitiveLocation(
            name=name,
            type=location_type,
            latitude=latitude,
            longitude=longitude,
            radius_meters=custom_radius or defaults["radius"],
            priority_boost=custom_boost or defaults["boost"],
            reasoning=custom_reasoning or defaults["reasoning"]
        )
        
        self.sensitive_locations.append(location)
        return location
    
    def get_all_locations(self) -> List[Dict]:
        """Get all registered sensitive locations."""
        return [
            {
                "name": loc.name,
                "type": loc.type.value,
                "latitude": loc.latitude,
                "longitude": loc.longitude,
                "radius_meters": loc.radius_meters,
                "priority_boost": loc.priority_boost,
                "reasoning": loc.reasoning
            }
            for loc in self.sensitive_locations
        ]


# Global instance
priority_override_service = PriorityOverrideService()
