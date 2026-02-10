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
        """Parse KML files and load ward polygons."""
        data_dir = os.path.dirname(self.kml_path)
        if not os.path.exists(data_dir):
            logger.error(f"Data directory not found at {data_dir}")
            return

        kml_files = [f for f in os.listdir(data_dir) if f.endswith('.kml')]
        
        for kml_file in kml_files:
            file_path = os.path.join(data_dir, kml_file)
            try:
                tree = ET.parse(file_path)
                root = tree.getroot()
                
                # KML namespace handling
                ns = {'kml': 'http://www.opengis.net/kml/2.2'}
                
                for placemark in root.findall('.//kml:Placemark', ns):
                    # Try to find name in standard location
                    name_node = placemark.find('kml:name', ns)
                    ward_name = None
                    
                    if name_node is not None and name_node.text:
                        ward_name = name_node.text.strip()
                    else:
                        # Try to find in ExtendedData/SimpleData (common in some KMLs like Navi Mumbai)
                        schema_data = placemark.find('.//kml:SchemaData', ns)
                        if schema_data is not None:
                            for simple_data in schema_data.findall('kml:SimpleData', ns):
                                # Common name fields
                                if simple_data.get('name') in ['ward_lgd_name', 'NAME', 'WARD_NAME', 'ward_name']:
                                    ward_name = simple_data.text.strip()
                                    break
                    
                    if not ward_name:
                        # Last resort: use ID or "Unnamed"
                        obj_id = None
                        schema_data = placemark.find('.//kml:SchemaData', ns)
                        if schema_data is not None:
                            for simple_data in schema_data.findall('kml:SimpleData', ns):
                                if simple_data.get('name') in ['objectid', 'OBJECTID', 'id', 'ID']:
                                    obj_id = simple_data.text.strip()
                                    break
                        ward_name = f"Ward-{obj_id}" if obj_id else "Unnamed-Ward"
                    
                    # Try MultiGeometry or Polygon
                    polygon_node = placemark.find('.//kml:Polygon', ns)
                    if polygon_node is None:
                        # Check inside MultiGeometry
                        multi_geom = placemark.find('.//kml:MultiGeometry', ns)
                        if multi_geom is not None:
                            polygon_node = multi_geom.find('.//kml:Polygon', ns)
                    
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
                        # Append city prefix if it's the Navi Mumbai file to avoid duplicates
                        if "navi_mumbai" in kml_file:
                            display_name = f"Navi Mumbai - {ward_name}"
                        else:
                            display_name = ward_name
                        self.wards[display_name] = Polygon(points)
                
                logger.info(f"Loaded wards from {kml_file}")
                
            except Exception as e:
                logger.error(f"Failed to parse KML {kml_file}: {e}")
        
        logger.info(f"Total {len(self.wards)} wards loaded from {len(kml_files)} files.")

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
