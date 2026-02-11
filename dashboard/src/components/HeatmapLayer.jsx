import { useEffect } from 'react';
import { useMap } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet.heat';

/**
 * HeatmapLayer component for react-leaflet
 * Renders a heat map overlay using leaflet.heat plugin
 */
function HeatmapLayer({ points, options = {} }) {
    const map = useMap();

    useEffect(() => {
        if (!points || points.length === 0) return;

        const defaultOptions = {
            radius: 25,
            blur: 15,
            maxZoom: 17,
            max: 1.0,
            minOpacity: 0.3,
            gradient: {
                0.2: '#3b82f6',
                0.4: '#06b6d4',
                0.6: '#f59e0b',
                0.8: '#f97316',
                1.0: '#ef4444'
            },
            ...options
        };

        const heatLayer = L.heatLayer(points, defaultOptions);
        heatLayer.addTo(map);

        return () => {
            map.removeLayer(heatLayer);
        };
    }, [map, points, options]);

    return null;
}

export default HeatmapLayer;
