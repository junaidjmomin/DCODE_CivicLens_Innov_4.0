import os
import xml.etree.ElementTree as ET
from typing import Optional, List, Tuple, Dict
from shapely.geometry import Point, Polygon
from shapely.ops import transform
import logging

logger = logging.getLogger(__name__)

class WardService:
    def __init__(self, kml_path: str = "app/data/mumbai_wards.kml"):
        self.kml_path = kml_path
        self.wards: Dict[str, Polygon] = {}
        self._load_wards()

    def _load_wards(self):
        """Parse KML file and load ward polygons."""
        if not os.path.exists(self.kml_path):
            logger.error(f"KML file not found at {self.kml_path}")
            return

        try:
            tree = ET.parse(self.kml_path)
            root = tree.getroot()
            
            # KML namespace handling
            ns = {'kml': 'http://www.opengis.net/kml/2.2'}
            
            for placemark in root.findall('.//kml:Placemark', ns):
                name = placemark.find('kml:name', ns)
                if name is None:
                    continue
                
                ward_name = name.text.strip()
                
                polygon_node = placemark.find('.//kml:Polygon', ns)
                if polygon_node is None:
                    continue
                
                coords_node = polygon_node.find('.//kml:coordinates', ns)
                if coords_node is None:
                    continue
                
                coordinates_text = coords_node.text.strip()
                points = []
                for coord in coordinates_text.split():
                    coord = coord.strip()
                    if not coord:
                        continue
                    
                    try:
                        parts = coord.split(',')
                        if len(parts) < 2:
                            continue
                        # Handle 2D or 3D coordinates (lon, lat, alt)
                        lon = float(parts[0])
                        lat = float(parts[1])
                        points.append((lon, lat))
                    except (ValueError, IndexError):
                        continue
                
                if len(points) >= 3:
                    self.wards[ward_name] = Polygon(points)
            
            logger.info(f"Loaded {len(self.wards)} wards from KML.")
            
        except Exception as e:
            logger.error(f"Failed to parse KML: {e}")

    def get_ward(self, lat: float, lon: float) -> Optional[str]:
        """
        Find the ward name for a given latitude and longitude.
        Returns None if the point is not inside any ward.
        """
        point = Point(lon, lat)  # Shapely uses (x, y) = (lon, lat)
        
        for ward_name, polygon in self.wards.items():
            if polygon.contains(point):
                return ward_name
                
        return None

# Global instance
ward_service = WardService()
