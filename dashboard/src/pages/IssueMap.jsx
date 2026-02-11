import { useState, useEffect, useRef, useMemo } from 'react';
import { MapContainer, TileLayer, CircleMarker, Popup, Polygon } from 'react-leaflet';
import { Filter, Layers, RefreshCw, Flame, MapPin } from 'lucide-react';
import { api } from '../services/api';
import HeatmapLayer from '../components/HeatmapLayer';

const riskColors = {
    critical: '#ef4444',
    high: '#f59e0b',
    medium: '#3b82f6',
    low: '#22c55e'
};

const typeColors = {
    pothole: '#ef4444',
    manhole: '#f59e0b',
    garbage: '#10b981',
    streetlight: '#8b5cf6',
    drainage: '#3b82f6',
    leakage: '#06b6d4',
    road_damage: '#f97316',
    infrastructure: '#ec4899',
    garbage_overflow: '#10b981'
};

const typeIcons = {
    pothole: '🕳️',
    manhole: '⚠️',
    garbage: '🗑️',
    streetlight: '💡',
    drainage: '🌊',
    leakage: '💧',
    road_damage: '🛣️',
    infrastructure: '🏗️',
    garbage_overflow: '🗑️'
};

function getRiskStatus(score) {
    if (score >= 80) return 'critical';
    if (score >= 60) return 'high';
    if (score >= 40) return 'medium';
    return 'low';
}

function IssueMap() {
    const [issues, setIssues] = useState([]);
    const [filteredIssues, setFilteredIssues] = useState([]);
    const [wardBoundaries, setWardBoundaries] = useState([]);
    const [loading, setLoading] = useState(true);
    const [selectedType, setSelectedType] = useState('all');
    const [wsConnected, setWsConnected] = useState(false);
    const [showHeatmap, setShowHeatmap] = useState(true);
    const [showMarkers, setShowMarkers] = useState(true);
    const wsRef = useRef(null);

    // Parse KML to extract ward polygons
    const parseKML = async () => {
        try {
            const apiBase = import.meta.env.VITE_API_URL || '/api/v1';
            const response = await fetch(`${apiBase}/wards/kml`);
            const text = await response.text();
            const parser = new DOMParser();
            const xmlDoc = parser.parseFromString(text, 'text/xml');

            const placemarks = xmlDoc.getElementsByTagName('Placemark');
            const boundaries = [];

            for (let i = 0; i < placemarks.length; i++) {
                const placemark = placemarks[i];
                const nameElement = placemark.getElementsByTagName('name')[0];
                const coordinatesElement = placemark.getElementsByTagName('coordinates')[0];

                if (nameElement && coordinatesElement) {
                    const wardName = nameElement.textContent.trim();
                    const coordsText = coordinatesElement.textContent.trim();

                    // Parse coordinates (KML format: lng,lat,alt)
                    const coords = coordsText
                        .split(/\s+/)
                        .map(coord => {
                            const parts = coord.trim().split(',');
                            if (parts.length >= 2) {
                                return [parseFloat(parts[1]), parseFloat(parts[0])]; // [lat, lng]
                            }
                            return null;
                        })
                        .filter(coord => coord && !isNaN(coord[0]) && !isNaN(coord[1]));

                    if (coords.length > 0) {
                        boundaries.push({
                            name: wardName,
                            coordinates: coords
                        });
                    }
                }
            }

            setWardBoundaries(boundaries);
            console.log(`✅ Loaded ${boundaries.length} ward boundaries from KML`);
        } catch (error) {
            console.error('Failed to load KML:', error);
        }
    };

    // Fetch issues from API
    const loadIssues = async () => {
        setLoading(true);
        try {
            const response = await api.getIssues({ limit: 200 });
            const data = response.items || response || [];
            const issuesWithRisk = data.map(issue => ({
                ...issue,
                status: getRiskStatus(issue.risk_score || 50)
            }));
            setIssues(issuesWithRisk);
            setFilteredIssues(issuesWithRisk);
            console.log(`✅ Loaded ${issuesWithRisk.length} issues from API`);
        } catch (error) {
            console.error('Failed to load issues:', error);
            setIssues([]);
            setFilteredIssues([]);
        } finally {
            setLoading(false);
        }
    };

    // WebSocket for real-time map updates
    useEffect(() => {
        const connectWebSocket = () => {
            try {
                const wsUrl = window.location.hostname === 'localhost'
                    ? 'ws://localhost:8000/ws/dashboard'
                    : `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/ws/dashboard`;

                wsRef.current = new WebSocket(wsUrl);

                wsRef.current.onopen = () => {
                    console.log('🔌 Map WebSocket connected');
                    setWsConnected(true);
                };

                wsRef.current.onmessage = (event) => {
                    const data = JSON.parse(event.data);

                    if (data.type === 'NEW_ISSUE') {
                        const newIssue = {
                            ...data.data,
                            status: getRiskStatus(data.data.risk_score || 50)
                        };
                        setIssues(prev => [newIssue, ...prev]);
                    } else if (data.type === 'STATUS_UPDATE') {
                        setIssues(prev => prev.map(issue =>
                            issue.tracking_id === data.data.issue.tracking_id
                                ? { ...issue, status: data.data.new_status }
                                : issue
                        ));
                    }
                };

                wsRef.current.onclose = () => {
                    setWsConnected(false);
                    setTimeout(connectWebSocket, 3000);
                };
            } catch (err) {
                console.error('Map WebSocket failed:', err);
            }
        };

        connectWebSocket();
        return () => {
            if (wsRef.current) wsRef.current.close();
        };
    }, []);

    useEffect(() => {
        parseKML();
        loadIssues();
    }, []);

    useEffect(() => {
        if (selectedType === 'all') {
            setFilteredIssues(issues);
        } else {
            setFilteredIssues(issues.filter(i => i.issue_type === selectedType));
        }
    }, [selectedType, issues]);

    // Generate heatmap points from filtered issues
    // Each point is [lat, lng, intensity]
    const heatmapPoints = useMemo(() => {
        return filteredIssues
            .filter(i => i.latitude && i.longitude)
            .map(i => [i.latitude, i.longitude, (i.risk_score || 50) / 100]);
    }, [filteredIssues]);

    // Compute issue type clusters for the heatmap stats
    const clusterStats = useMemo(() => {
        const typeCounts = {};
        filteredIssues.forEach(issue => {
            const type = issue.issue_type || 'unknown';
            typeCounts[type] = (typeCounts[type] || 0) + 1;
        });
        return Object.entries(typeCounts)
            .sort((a, b) => b[1] - a[1])
            .map(([type, count]) => ({ type, count }));
    }, [filteredIssues]);

    const uniqueTypes = ['all', ...new Set(issues.map(i => i.issue_type).filter(Boolean))];

    return (
        <div>
            <div className="page-header">
                <h1>Issue Map</h1>
                <p>Geospatial visualization of civic issues with ward boundaries & heatmaps</p>
            </div>

            {/* Filters */}
            <div className="card" style={{ marginBottom: '1.5rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', flexWrap: 'wrap' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                        <Filter size={18} />
                        <span>Filter by type:</span>
                    </div>

                    {uniqueTypes.map(type => (
                        <button
                            key={type}
                            onClick={() => setSelectedType(type)}
                            className={`btn ${selectedType === type ? 'btn-primary' : 'btn-secondary'}`}
                            style={{ padding: '0.5rem 1rem', fontSize: '0.875rem' }}
                        >
                            {type === 'all' ? `All Issues (${issues.length})` : `${typeIcons[type] || '📍'} ${type.replace(/_/g, ' ').charAt(0).toUpperCase() + type.replace(/_/g, ' ').slice(1)}`}
                        </button>
                    ))}

                    <div style={{ marginLeft: 'auto', display: 'flex', gap: '0.5rem' }}>
                        {/* Heatmap Toggle */}
                        <button
                            className={`btn ${showHeatmap ? 'btn-primary' : 'btn-secondary'}`}
                            style={{ padding: '0.5rem 1rem', fontSize: '0.875rem', display: 'flex', alignItems: 'center', gap: '0.375rem' }}
                            onClick={() => setShowHeatmap(!showHeatmap)}
                            title="Toggle heatmap overlay"
                        >
                            <Flame size={16} /> Heatmap
                        </button>

                        {/* Markers Toggle */}
                        <button
                            className={`btn ${showMarkers ? 'btn-primary' : 'btn-secondary'}`}
                            style={{ padding: '0.5rem 1rem', fontSize: '0.875rem', display: 'flex', alignItems: 'center', gap: '0.375rem' }}
                            onClick={() => setShowMarkers(!showMarkers)}
                            title="Toggle issue markers"
                        >
                            <MapPin size={16} /> Markers
                        </button>

                        <button className="btn btn-secondary" style={{ padding: '0.5rem 1rem', fontSize: '0.875rem' }} onClick={loadIssues}>
                            <RefreshCw size={16} /> Refresh
                        </button>
                    </div>
                </div>
            </div>

            {/* Stats + Cluster Info */}
            <div className="card" style={{ marginBottom: '1.5rem' }}>
                <div style={{ display: 'flex', gap: '2rem', flexWrap: 'wrap', alignItems: 'flex-start' }}>
                    <div>
                        <div style={{ fontSize: '0.875rem', color: '#94a3b8', marginBottom: '0.25rem' }}>Total Issues</div>
                        <div style={{ fontSize: '1.5rem', fontWeight: 700 }}>{issues.length}</div>
                    </div>
                    <div>
                        <div style={{ fontSize: '0.875rem', color: '#94a3b8', marginBottom: '0.25rem' }}>Filtered</div>
                        <div style={{ fontSize: '1.5rem', fontWeight: 700 }}>{filteredIssues.length}</div>
                    </div>
                    <div>
                        <div style={{ fontSize: '0.875rem', color: '#94a3b8', marginBottom: '0.25rem' }}>Wards Loaded</div>
                        <div style={{ fontSize: '1.5rem', fontWeight: 700 }}>{wardBoundaries.length}</div>
                    </div>
                    <div>
                        <div style={{ fontSize: '0.875rem', color: '#94a3b8', marginBottom: '0.25rem' }}>Heatmap Points</div>
                        <div style={{ fontSize: '1.5rem', fontWeight: 700, color: showHeatmap ? '#f97316' : '#64748b' }}>{heatmapPoints.length}</div>
                    </div>

                    {/* Issue type cluster badges */}
                    <div style={{ marginLeft: 'auto' }}>
                        <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginBottom: '0.5rem' }}>Issue Clusters:</div>
                        <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
                            {clusterStats.slice(0, 6).map(({ type, count }) => (
                                <span
                                    key={type}
                                    onClick={() => setSelectedType(type)}
                                    style={{
                                        padding: '0.25rem 0.75rem',
                                        borderRadius: '20px',
                                        fontSize: '0.75rem',
                                        fontWeight: 600,
                                        background: `${typeColors[type] || '#64748b'}20`,
                                        color: typeColors[type] || '#64748b',
                                        cursor: 'pointer',
                                        border: selectedType === type ? `2px solid ${typeColors[type] || '#64748b'}` : '2px solid transparent',
                                        transition: 'all 0.2s ease'
                                    }}
                                >
                                    {typeIcons[type] || '📍'} {type.replace(/_/g, ' ')} ({count})
                                </span>
                            ))}
                        </div>
                    </div>
                </div>
            </div>

            {/* Map */}
            <div className="card">
                {loading ? (
                    <div style={{ height: '500px', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                        <p>Loading map data...</p>
                    </div>
                ) : (
                    <div className="map-container" style={{ height: '600px' }}>
                        <MapContainer
                            center={[19.05, 72.95]}
                            zoom={11}
                            style={{ height: '100%', width: '100%', borderRadius: '12px' }}
                        >
                            <TileLayer
                                url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
                                attribution='&copy; OpenStreetMap contributors'
                            />

                            {/* Ward Boundaries */}
                            {wardBoundaries.map((ward, idx) => (
                                <Polygon
                                    key={idx}
                                    positions={ward.coordinates}
                                    pathOptions={{
                                        color: '#06b6d4',
                                        fillColor: '#06b6d4',
                                        fillOpacity: 0.1,
                                        weight: 2,
                                        opacity: 0.6
                                    }}
                                >
                                    <Popup>
                                        <div style={{ color: '#1e293b' }}>
                                            <h4 style={{ margin: 0 }}>{ward.name}</h4>
                                        </div>
                                    </Popup>
                                </Polygon>
                            ))}

                            {/* Heatmap Overlay */}
                            {showHeatmap && heatmapPoints.length > 0 && (
                                <HeatmapLayer
                                    points={heatmapPoints}
                                    options={{
                                        radius: 30,
                                        blur: 20,
                                        maxZoom: 15,
                                        minOpacity: 0.4,
                                        gradient: {
                                            0.1: '#3b82f6',
                                            0.3: '#06b6d4',
                                            0.5: '#22c55e',
                                            0.7: '#f59e0b',
                                            0.85: '#f97316',
                                            1.0: '#ef4444'
                                        }
                                    }}
                                />
                            )}

                            {/* Issue Markers */}
                            {showMarkers && filteredIssues.map(issue => (
                                issue.latitude && issue.longitude && (
                                    <CircleMarker
                                        key={issue.id}
                                        center={[issue.latitude, issue.longitude]}
                                        radius={(issue.risk_score || 50) / 8}
                                        pathOptions={{
                                            color: riskColors[issue.status],
                                            fillColor: riskColors[issue.status],
                                            fillOpacity: 0.7,
                                            weight: 2
                                        }}
                                    >
                                        <Popup>
                                            <div style={{ color: '#1e293b', minWidth: '220px' }}>
                                                <h4 style={{ margin: '0 0 0.5rem 0' }}>
                                                    {typeIcons[issue.issue_type] || '📍'} {issue.title || 'Untitled Issue'}
                                                </h4>
                                                <p style={{ margin: '0.25rem 0' }}>
                                                    <strong>Type:</strong> {issue.issue_type || 'Unknown'}
                                                </p>
                                                <p style={{ margin: '0.25rem 0' }}>
                                                    <strong>Risk Score:</strong> {issue.risk_score || 'N/A'}/100
                                                </p>
                                                <p style={{ margin: '0.25rem 0' }}>
                                                    <strong>Ward:</strong> {issue.ward_id || 'Not assigned'}
                                                </p>
                                                <p style={{ margin: '0.25rem 0' }}>
                                                    <strong>Status:</strong>
                                                    <span style={{
                                                        background: riskColors[issue.status],
                                                        color: 'white',
                                                        padding: '0.125rem 0.5rem',
                                                        borderRadius: '10px',
                                                        marginLeft: '0.5rem',
                                                        fontSize: '0.75rem'
                                                    }}>
                                                        {issue.status}
                                                    </span>
                                                </p>
                                                <div style={{ display: 'flex', gap: '0.75rem', marginTop: '0.5rem', paddingTop: '0.5rem', borderTop: '1px solid #e2e8f0' }}>
                                                    {issue.blockchain_tx_create && (
                                                        <a
                                                            href={`https://sepolia.etherscan.io/tx/${issue.blockchain_tx_create}`}
                                                            target="_blank"
                                                            rel="noopener noreferrer"
                                                            style={{ color: '#8b5cf6', fontSize: '0.75rem', textDecoration: 'none', display: 'flex', alignItems: 'center', gap: '0.25rem' }}
                                                        >
                                                            ⛓️ Blockchain
                                                        </a>
                                                    )}
                                                    {issue.ipfs_hash && (
                                                        <a
                                                            href={`https://gateway.pinata.cloud/ipfs/${issue.ipfs_hash}`}
                                                            target="_blank"
                                                            rel="noopener noreferrer"
                                                            style={{ color: '#06b6d4', fontSize: '0.75rem', textDecoration: 'none', display: 'flex', alignItems: 'center', gap: '0.25rem' }}
                                                        >
                                                            📦 IPFS
                                                        </a>
                                                    )}
                                                </div>
                                            </div>
                                        </Popup>
                                    </CircleMarker>
                                )
                            ))}
                        </MapContainer>
                    </div>
                )}
            </div>

            {/* Legend */}
            <div className="card" style={{ marginTop: '1.5rem' }}>
                <h3 className="card-title" style={{ marginBottom: '1rem' }}>Legend</h3>
                <div style={{ display: 'flex', gap: '2rem', flexWrap: 'wrap' }}>
                    <div>
                        <div style={{ fontWeight: 600, marginBottom: '0.5rem' }}>Risk Levels:</div>
                        <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap' }}>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                <div style={{ width: 16, height: 16, borderRadius: '50%', background: riskColors.critical }} />
                                Critical (80-100)
                            </div>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                <div style={{ width: 16, height: 16, borderRadius: '50%', background: riskColors.high }} />
                                High (60-79)
                            </div>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                <div style={{ width: 16, height: 16, borderRadius: '50%', background: riskColors.medium }} />
                                Medium (40-59)
                            </div>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                <div style={{ width: 16, height: 16, borderRadius: '50%', background: riskColors.low }} />
                                Low (0-39)
                            </div>
                        </div>
                    </div>
                    <div>
                        <div style={{ fontWeight: 600, marginBottom: '0.5rem' }}>Heatmap Density:</div>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                            <div style={{
                                width: 120, height: 12, borderRadius: '6px',
                                background: 'linear-gradient(to right, #3b82f6, #06b6d4, #22c55e, #f59e0b, #f97316, #ef4444)'
                            }} />
                            <span style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Low → High concentration</span>
                        </div>
                    </div>
                    <div>
                        <div style={{ fontWeight: 600, marginBottom: '0.5rem' }}>Ward Boundaries:</div>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                            <div style={{ width: 24, height: 3, background: '#06b6d4', opacity: 0.6 }} />
                            Ward Borders (from KML)
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}

export default IssueMap;
