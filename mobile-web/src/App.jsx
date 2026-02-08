import { useState, useEffect, useRef } from 'react';
import confetti from 'canvas-confetti';
import './index.css';

// API Config
const API_BASE = '/api/v1';

// WebSocket for real-time updates
let wsConnection = null;
const wsListeners = new Set();

function connectWebSocket(userId) {
  if (wsConnection && wsConnection.readyState === WebSocket.OPEN) return;

  const wsUrl = window.location.hostname === 'localhost'
    ? `ws://localhost:8000/ws/mobile/${userId}`
    : `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/ws/mobile/${userId}`;

  try {
    wsConnection = new WebSocket(wsUrl);

    wsConnection.onopen = () => {
      console.log('📱 Mobile WebSocket connected');
    };

    wsConnection.onmessage = (event) => {
      const data = JSON.parse(event.data);
      console.log('📨 WS Message:', data);
      // Notify all listeners
      wsListeners.forEach(listener => listener(data));
    };

    wsConnection.onclose = () => {
      console.log('📱 WebSocket disconnected, reconnecting in 5s...');
      setTimeout(() => connectWebSocket(userId), 5000);
    };

    wsConnection.onerror = (err) => {
      console.error('WebSocket error:', err);
    };
  } catch (e) {
    console.error('Failed to connect WebSocket:', e);
  }
}

function addWsListener(callback) {
  wsListeners.add(callback);
  return () => wsListeners.delete(callback);
}

// --- Services ---
const api = {
  token: localStorage.getItem('token'),
  user: JSON.parse(localStorage.getItem('user') || 'null'),

  async listWards() {
    const res = await fetch(`${API_BASE}/wards/`);
    return await res.json();
  },

  async login(role = 'surveyor', customEmail = null) {
    const email = customEmail || (role === 'surveyor' ? 'surveyor@civiclens.com' : 'engineer@civiclens.com');
    const password = 'demo123';
    console.log(`[API] Starting login for ${email}`);

    const controller = new AbortController();
    const tId = setTimeout(() => controller.abort(), 10000);

    try {
      // 1. Try Login
      const loginRes = await fetch(`${API_BASE}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
        signal: controller.signal
      });

      if (loginRes.ok) {
        clearTimeout(tId);
        const data = await loginRes.json();
        this.token = data.access_token;
        this.user = {
          id: data.user.id,
          name: data.user.name,
          role: role === 'surveyor' ? 'SURVEYOR' : 'ENGINEER',
          email: data.user.email
        };
        localStorage.setItem('token', data.access_token);
        localStorage.setItem('user', JSON.stringify(this.user));
        return true;
      }

      // 2. If Login failed (only for surveyor, auto-register)
      if (role === 'surveyor' && !customEmail) {
        console.log("[API] Surveyor not found, auto-registering...");
        await fetch(`${API_BASE}/auth/register`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            email, password,
            name: 'Demo Surveyor',
            role: 'surveyor'
          }),
          signal: controller.signal
        });
        clearTimeout(tId);
        return this.login('surveyor');
      }

      clearTimeout(tId);
      throw new Error(`Authentication failed (Status ${loginRes.status})`);
    } catch (e) {
      clearTimeout(tId);
      console.error("[API] Auth Error:", e);
      throw e;
    }
  },

  async getWard(lat, lng) {
    const res = await fetch(`${API_BASE}/wards/identify?lat=${lat}&lng=${lng}`, {
      headers: { 'Authorization': `Bearer ${this.token}` }
    });
    return await res.json();
  },

  async submitIssue(imageFile, location, wardId) {
    const formData = new FormData();
    formData.append('title', `Issue at ${location.lat.toFixed(4)}, ${location.lng.toFixed(4)}`);
    formData.append('latitude', location.lat);
    formData.append('longitude', location.lng);
    formData.append('images', imageFile);
    if (wardId) formData.append('ward_id', wardId);
    const res = await fetch(`${API_BASE}/issues/`, {
      method: 'POST',
      headers: { 'Authorization': `Bearer ${this.token}` },
      body: formData
    });
    return await res.json();
  },

  async getMyTasks() {
    const res = await fetch(`${API_BASE}/issues/my/tasks`, {
      headers: { 'Authorization': `Bearer ${this.token}` }
    });
    return await res.json();
  },

  async getMyReports() {
    const res = await fetch(`${API_BASE}/issues/my/reports`, {
      headers: { 'Authorization': `Bearer ${this.token}` }
    });
    return await res.json();
  },

  async getFunds() {
    const res = await fetch(`${API_BASE}/funds/`, {
      headers: { 'Authorization': `Bearer ${this.token}` }
    });
    return await res.json();
  },

  async resolveIssue(trackingId, imageFile) {
    const formData = new FormData();
    formData.append('after_image', imageFile);
    const res = await fetch(`${API_BASE}/issues/${trackingId}/resolve`, {
      method: 'POST',
      headers: { 'Authorization': `Bearer ${this.token}` },
      body: formData
    });
    return await res.json();
  },

  async uploadBill(trackingId, billFile) {
    const formData = new FormData();
    formData.append('issue_tracking_id', trackingId);
    formData.append('bill_file', billFile);
    const res = await fetch(`${API_BASE}/funds/upload-bill`, {
      method: 'POST',
      headers: { 'Authorization': `Bearer ${this.token}` },
      body: formData
    });
    return await res.json();
  }
};

// --- Icons ---
const IconHome = () => <svg width="24" height="24" viewBox="0 0 24 24" fill="currentColor"><path d="M10 20v-6h4v6h5v-8h3L12 3 2 12h3v8z" /></svg>;
const IconCamera = () => <svg width="24" height="24" viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="12" r="3.2" /><path d="M9 2L7.17 4H4c-1.1 0-2 .9-2 2v12c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V6c0-1.1-.9-2-2-2h-3.17L15 2H9zm3 15c-2.76 0-5-2.24-5-5s2.24-5 5-5 5 2.24 5 5-2.24 5-5 5z" /></svg>;
const IconList = () => <svg width="24" height="24" viewBox="0 0 24 24" fill="currentColor"><path d="M3 13h2v-2H3v2zm0 4h2v-2H3v2zm0-8h2V7H3v2zm4 4h14v-2H7v2zm0 4h14v-2H7v2zM7 7v2h14V7H7z" /></svg>;
const IconCheck = () => <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3"><path d="M20 6L9 17l-5-5" /></svg>;

// --- Components ---

function WardSelect({ onSelect, onBack }) {
  const [wards, setWards] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedWardId, setSelectedWardId] = useState('');

  useEffect(() => {
    api.listWards().then(data => {
      setWards(data.items);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  const handleContinue = () => {
    const ward = wards.find(w => w.id === selectedWardId);
    if (ward) onSelect(ward);
  };

  return (
    <div style={{ padding: '30px 20px', height: '100vh', background: '#000', display: 'flex', flexDirection: 'column' }}>
      <button onClick={onBack} style={{ background: 'none', border: 'none', color: '#0A84FF', fontSize: 17, fontWeight: 600, textAlign: 'left', marginBottom: 25, display: 'flex', alignItems: 'center', gap: 4 }}>
        <span style={{ fontSize: 20 }}>‹</span> Back
      </button>
      <h2 style={{ fontSize: 34, fontWeight: 900, margin: '0 0 8px 0', letterSpacing: -1 }}>Select Ward</h2>
      <p style={{ color: '#8e8e93', fontSize: 15, marginBottom: 35, lineHeight: 1.5, fontWeight: 500 }}>
        Please select your assigned administrative ward to access the engineer dashboard.
      </p>

      {loading ? (
        <div style={{ textAlign: 'center', padding: 60 }}>
          <div className="spinning" style={{ fontSize: 32, marginBottom: 16 }}>⚙️</div>
          <div style={{ color: '#8e8e93', fontSize: 14 }}>Loading Wards...</div>
        </div>
      ) : (
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 20 }}>
          <div className="card-glass" style={{ padding: 4 }}>
            <select
              value={selectedWardId}
              onChange={(e) => setSelectedWardId(e.target.value)}
              style={{
                width: '100%',
                padding: 16,
                borderRadius: 12,
                background: 'transparent',
                color: 'white',
                border: 'none',
                fontSize: 16,
                outline: 'none'
              }}
            >
              <option value="" disabled style={{ color: '#8e8e93' }}>Tap to select ward...</option>
              {wards.map(ward => (
                <option key={ward.id} value={ward.id} style={{ background: '#1c1c1e', color: 'white' }}>
                  {ward.name} ({ward.code}) - {ward.zone}
                </option>
              ))}
            </select>
          </div>

          {selectedWardId && (
            <div style={{ padding: '0 10px', color: '#8e8e93', fontSize: 13 }}>
              <p>You are logging in as the designated engineer for <strong>{wards.find(w => w.id === selectedWardId)?.name}</strong>.</p>
            </div>
          )}

          <button
            disabled={!selectedWardId}
            onClick={handleContinue}
            style={{
              marginTop: 'auto',
              marginBottom: 40,
              padding: '20px',
              borderRadius: 16,
              background: !selectedWardId ? '#1c1c1e' : '#0A84FF',
              color: !selectedWardId ? '#636366' : 'white',
              fontWeight: 700,
              fontSize: 17,
              border: 'none',
              cursor: !selectedWardId ? 'default' : 'pointer',
              transition: 'all 0.2s ease',
              opacity: !selectedWardId ? 0.5 : 1
            }}
          >
            Access Dashboard
          </button>
        </div>
      )}
    </div>
  );
}

function CameraView({ onCapture, onBack }) {
  const [gpsStatus, setGpsStatus] = useState('acquiring'); // acquiring, locked, error
  const [location, setLocation] = useState(null);
  const [address, setAddress] = useState(null);
  const [wardInfo, setWardInfo] = useState(null);
  const [gpsError, setGpsError] = useState(null);
  const fileInputRef = useRef(null);
  const watchIdRef = useRef(null);

  // Reverse geocoding to get address from coordinates
  const fetchAddress = async (lat, lng) => {
    try {
      const response = await fetch(
        `https://nominatim.openstreetmap.org/reverse?format=json&lat=${lat}&lon=${lng}&zoom=18&addressdetails=1`,
        { headers: { 'User-Agent': 'CivicLens-App' } }
      );
      const data = await response.json();
      if (data.display_name) {
        setAddress(data.display_name);
      }
    } catch (e) {
      console.log('Geocoding failed:', e);
    }
  };

  useEffect(() => {
    // Request high-accuracy GPS
    if (!navigator.geolocation) {
      setGpsStatus('error');
      setGpsError('Geolocation not supported by your browser');
      return;
    }

    setGpsStatus('acquiring');

    const successHandler = async (position) => {
      const { latitude, longitude, accuracy, altitude } = position.coords;
      const newLocation = {
        lat: latitude,
        lng: longitude,
        accuracy: accuracy,
        altitude: altitude,
        timestamp: position.timestamp
      };

      setLocation(newLocation);
      // GPS is locked as soon as we have valid coordinates
      setGpsStatus('locked');

      // Fetch address and ward info
      fetchAddress(latitude, longitude);

      try {
        const wardData = await api.getWard(latitude, longitude);
        if (wardData) {
          setWardInfo(wardData);
        }
      } catch (e) {
        console.log('Ward fetch failed:', e);
      }
    };

    const errorHandler = (error) => {
      console.error('GPS Error:', error);
      setGpsStatus('error');
      switch (error.code) {
        case error.PERMISSION_DENIED:
          setGpsError('Location permission denied. Please enable GPS access.');
          break;
        case error.POSITION_UNAVAILABLE:
          setGpsError('Location unavailable. Please check GPS settings.');
          break;
        case error.TIMEOUT:
          setGpsError('Location request timed out. Retrying...');
          // Auto-retry on timeout
          setTimeout(() => {
            if (watchIdRef.current) {
              navigator.geolocation.clearWatch(watchIdRef.current);
            }
            watchIdRef.current = navigator.geolocation.watchPosition(
              successHandler, errorHandler, gpsOptions
            );
          }, 2000);
          break;
        default:
          setGpsError('Unable to get location.');
      }
    };

    const gpsOptions = {
      enableHighAccuracy: true,
      timeout: 15000,
      maximumAge: 0
    };

    // Start watching position
    watchIdRef.current = navigator.geolocation.watchPosition(
      successHandler, errorHandler, gpsOptions
    );

    return () => {
      if (watchIdRef.current) {
        navigator.geolocation.clearWatch(watchIdRef.current);
      }
    };
  }, []);

  const handleCapture = (e) => {
    const file = e.target.files[0];
    if (file && location) {
      onCapture(file, URL.createObjectURL(file), location, wardInfo, address);
    }
  };

  const canCapture = gpsStatus === 'locked' && location;

  return (
    <div style={{ height: '100vh', background: '#000', display: 'flex', flexDirection: 'column' }}>
      {/* Header */}
      <div style={{ padding: '20px 16px', background: 'linear-gradient(180deg, rgba(0,0,0,0.9) 0%, transparent 100%)' }}>
        <button onClick={onBack} style={{ background: 'none', border: 'none', color: '#0A84FF', fontSize: 17, fontWeight: 600 }}>
          ← Cancel
        </button>
        <h2 style={{ color: 'white', margin: '10px 0 5px', fontSize: 24, fontWeight: 700 }}>Report Issue</h2>
        <p style={{ color: '#8e8e93', margin: 0, fontSize: 14 }}>Capture infrastructure defect with GPS tag</p>
      </div>

      {/* GPS Status Card */}
      <div style={{ padding: '0 16px', marginBottom: 20 }}>
        <div className="card-glass" style={{
          borderLeft: `4px solid ${gpsStatus === 'locked' ? '#30D158' : gpsStatus === 'error' ? '#FF453A' : '#FFD60A'}`
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 12 }}>
            <div style={{
              width: 40, height: 40, borderRadius: 10,
              background: gpsStatus === 'locked' ? 'rgba(48,209,88,0.2)' : gpsStatus === 'error' ? 'rgba(255,69,58,0.2)' : 'rgba(255,214,10,0.2)',
              display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 20
            }}>
              {gpsStatus === 'locked' ? '📍' : gpsStatus === 'error' ? '⚠️' : '🛰️'}
            </div>
            <div>
              <div style={{ fontSize: 14, fontWeight: 700, color: gpsStatus === 'locked' ? '#30D158' : gpsStatus === 'error' ? '#FF453A' : '#FFD60A' }}>
                {gpsStatus === 'locked' ? 'GPS LOCKED' : gpsStatus === 'error' ? 'GPS ERROR' : 'ACQUIRING GPS...'}
              </div>
              <div style={{ fontSize: 12, color: '#8e8e93' }}>
                {gpsStatus === 'locked' ? `Accuracy: ±${location?.accuracy?.toFixed(0)}m` : gpsStatus === 'error' ? gpsError : 'Please wait...'}
              </div>
            </div>
          </div>

          {location && (
            <>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10, marginBottom: 10 }}>
                <div>
                  <div style={{ fontSize: 10, color: '#8e8e93', fontWeight: 700 }}>LATITUDE</div>
                  <div style={{ fontSize: 15, fontWeight: 600, fontFamily: 'monospace' }}>{location.lat.toFixed(6)}</div>
                </div>
                <div>
                  <div style={{ fontSize: 10, color: '#8e8e93', fontWeight: 700 }}>LONGITUDE</div>
                  <div style={{ fontSize: 15, fontWeight: 600, fontFamily: 'monospace' }}>{location.lng.toFixed(6)}</div>
                </div>
              </div>

              {address && (
                <div style={{ paddingTop: 10, borderTop: '1px solid rgba(255,255,255,0.1)' }}>
                  <div style={{ fontSize: 10, color: '#8e8e93', fontWeight: 700, marginBottom: 4 }}>ADDRESS</div>
                  <div style={{ fontSize: 13, color: '#e5e5e7', lineHeight: 1.4 }}>{address}</div>
                </div>
              )}

              {wardInfo && (
                <div style={{ marginTop: 10, padding: '8px 12px', background: 'rgba(10,132,255,0.1)', borderRadius: 8 }}>
                  <div style={{ fontSize: 10, color: '#0A84FF', fontWeight: 700 }}>WARD DETECTED</div>
                  <div style={{ fontSize: 14, fontWeight: 600 }}>{wardInfo.ward} ({wardInfo.code}) - {wardInfo.zone}</div>
                </div>
              )}
            </>
          )}
        </div>
      </div>

      {/* Camera Capture Area */}
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', padding: 20 }}>
        <input
          type="file"
          accept="image/*"
          capture="environment"
          ref={fileInputRef}
          style={{ display: 'none' }}
          onChange={handleCapture}
        />

        <div
          onClick={() => canCapture && fileInputRef.current.click()}
          style={{
            width: 160, height: 160, borderRadius: '50%',
            background: canCapture ? 'linear-gradient(135deg, #0A84FF, #5E5CE6)' : '#1c1c1e',
            display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center',
            cursor: canCapture ? 'pointer' : 'not-allowed',
            opacity: canCapture ? 1 : 0.5,
            boxShadow: canCapture ? '0 10px 40px rgba(10,132,255,0.4)' : 'none',
            transition: 'all 0.3s ease'
          }}
        >
          <div style={{ fontSize: 48, marginBottom: 5 }}>📷</div>
          <div style={{ fontSize: 12, fontWeight: 700, color: 'white' }}>
            {canCapture ? 'TAP TO CAPTURE' : 'WAITING FOR GPS'}
          </div>
        </div>

        {/* Add Photo Button for Accessibility */}
        <button
          onClick={() => canCapture && fileInputRef.current.click()}
          style={{
            marginTop: 32,
            padding: '16px 32px',
            borderRadius: 12,
            background: canCapture ? '#d32f2f' : '#888',
            color: '#fff',
            fontWeight: 800,
            fontSize: 18,
            border: 'none',
            cursor: canCapture ? 'pointer' : 'not-allowed',
            opacity: canCapture ? 1 : 0.5,
            boxShadow: canCapture ? '0 2px 8px rgba(211,47,47,0.2)' : 'none',
            transition: 'all 0.2s',
            letterSpacing: 1
          }}
        >
          Add Photo
        </button>

        <p style={{ color: '#8e8e93', fontSize: 13, textAlign: 'center', marginTop: 20, maxWidth: 280 }}>
          {canCapture
            ? 'GPS location will be automatically tagged to your photo'
            : 'Please wait for GPS lock before capturing'
          }
        </p>
      </div>
    </div>
  );
}

function AnalysisView({ imageFile, imageSrc, location, wardInfo, address, onConfirm, onRetake }) {
  const [status, setStatus] = useState('uploading'); // uploading, analyzing, completed, error
  const [result, setResult] = useState(null);
  const [errorMsg, setErrorMsg] = useState(null);

  const performUpload = async () => {
    setStatus('uploading');
    setErrorMsg(null);

    try {
      const data = await api.submitIssue(imageFile, location, wardInfo?.ward_id);

      if (data.detail) {
        throw new Error(typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail));
      }

      if (data.id || data.tracking_id) {
        setResult(data);
        setStatus('completed');
      } else {
        throw new Error('Invalid server response');
      }
    } catch (err) {
      console.error('Upload error:', err);
      setStatus('error');
      setErrorMsg(err.message || 'Failed to submit issue');
    }
  };

  useEffect(() => {
    performUpload();
  }, []);

  // Extract AI analysis data
  const ai = result?.ai_analysis || {};
  const issueType = result?.issue_type || ai?.detected_type || 'unknown';
  const severity = ai?.severity_assessment || result?.priority || 'medium';
  const riskScore = result?.risk_score || 50;
  const estimatedCost = ai?.estimated_repair_cost || 'Calculating...';
  const reasoning = ai?.reasoning || 'AI analysis completed successfully.';
  const repairDays = ai?.estimated_repair_days || 'TBD';
  const department = ai?.recommended_department || 'Public Works';
  const safetyRisk = ai?.safety_risk || false;
  const confidence = ai?.confidence || 0.85;
  const authenticity = ai?.authenticity_score || 0.95;

  const getSeverityColor = (sev) => {
    switch (sev?.toLowerCase()) {
      case 'critical': return '#FF453A';
      case 'high': return '#FF9F0A';
      case 'medium': return '#0A84FF';
      default: return '#30D158';
    }
  };

  if (status === 'error') {
    return (
      <div style={{ padding: 30, height: '100vh', background: '#000', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', textAlign: 'center' }}>
        <div style={{ fontSize: 64, marginBottom: 20 }}>❌</div>
        <h3 style={{ fontSize: 22, fontWeight: 700, marginBottom: 10, color: '#FF453A' }}>Submission Failed</h3>
        <p style={{ color: '#8e8e93', fontSize: 15, marginBottom: 30, maxWidth: 280 }}>{errorMsg}</p>
        <button onClick={performUpload} style={{ width: '100%', maxWidth: 300, padding: 16, borderRadius: 12, background: '#0A84FF', color: 'white', fontWeight: 700, marginBottom: 12, border: 'none' }}>
          Retry Submission
        </button>
        <button onClick={onRetake} style={{ color: '#8e8e93', background: 'none', border: 'none', fontWeight: 600, fontSize: 15 }}>
          ← Retake Photo
        </button>
      </div>
    );
  }

  return (
    <div style={{ minHeight: '100vh', background: '#000', color: 'white' }}>
      {/* Image Preview */}
      <div style={{ position: 'relative', height: '35vh' }}>
        <img src={imageSrc} style={{ width: '100%', height: '100%', objectFit: 'cover' }} alt="Captured issue" />

        {status !== 'completed' && (
          <div style={{
            position: 'absolute', top: 0, left: 0, right: 0, bottom: 0,
            background: 'rgba(0,0,0,0.7)',
            display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center'
          }}>
            <div className="spinning" style={{ fontSize: 40, marginBottom: 15 }}>🔍</div>
            <div style={{ fontWeight: 700, marginBottom: 5 }}>
              {status === 'uploading' ? 'Uploading Image...' : 'AI Analyzing...'}
            </div>
            <div style={{ fontSize: 13, color: '#8e8e93' }}>Please wait</div>
          </div>
        )}

        {status === 'completed' && (
          <div style={{ position: 'absolute', top: 15, right: 15, display: 'flex', gap: 8 }}>
            <span className="badge" style={{ background: '#30D158', color: '#000', fontWeight: 800, fontSize: 11 }}>
              ✓ VERIFIED
            </span>
          </div>
        )}
      </div>

      <div style={{ padding: 20 }}>
        {/* Tracking ID */}
        {result?.tracking_id && (
          <div style={{ textAlign: 'center', marginBottom: 20 }}>
            <div style={{ fontSize: 11, color: '#8e8e93', fontWeight: 700, marginBottom: 4 }}>TRACKING ID</div>
            <div style={{ fontSize: 20, fontWeight: 800, letterSpacing: 1, fontFamily: 'monospace', color: '#0A84FF' }}>
              {result.tracking_id}
            </div>
          </div>
        )}

        {status === 'completed' && (
          <>
            {/* AI Analysis Card */}
            <div className="card-glass" style={{ marginBottom: 15, borderLeft: '4px solid #BF5AF2' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 15 }}>
                <div style={{ fontSize: 12, color: '#BF5AF2', fontWeight: 800 }}>🤖 AI ANALYSIS</div>
                <span style={{ fontSize: 11, color: '#8e8e93' }}>Confidence: {(confidence * 100).toFixed(0)}%</span>
              </div>

              {/* Issue Type & Severity */}
              <div style={{ display: 'flex', gap: 10, marginBottom: 15, flexWrap: 'wrap' }}>
                <div style={{
                  padding: '10px 16px', borderRadius: 10,
                  background: 'rgba(10,132,255,0.15)', border: '1px solid rgba(10,132,255,0.3)'
                }}>
                  <div style={{ fontSize: 10, color: '#8e8e93', marginBottom: 2 }}>TYPE</div>
                  <div style={{ fontSize: 15, fontWeight: 700, color: '#0A84FF' }}>
                    {issueType.replace(/_/g, ' ').toUpperCase()}
                  </div>
                </div>
                <div style={{
                  padding: '10px 16px', borderRadius: 10,
                  background: `${getSeverityColor(severity)}15`, border: `1px solid ${getSeverityColor(severity)}40`
                }}>
                  <div style={{ fontSize: 10, color: '#8e8e93', marginBottom: 2 }}>SEVERITY</div>
                  <div style={{ fontSize: 15, fontWeight: 700, color: getSeverityColor(severity) }}>
                    {severity.toUpperCase()}
                  </div>
                </div>
              </div>

              {/* AI Reasoning */}
              <div style={{ marginBottom: 15 }}>
                <div style={{ fontSize: 10, color: '#8e8e93', fontWeight: 700, marginBottom: 5 }}>ANALYSIS</div>
                <p style={{ fontSize: 14, lineHeight: 1.6, margin: 0, color: '#e5e5e7' }}>{reasoning}</p>
              </div>

              {/* Stats Grid */}
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 10 }}>
                <div style={{ textAlign: 'center', padding: '10px', background: 'rgba(255,255,255,0.05)', borderRadius: 8 }}>
                  <div style={{ fontSize: 18, fontWeight: 800, color: '#30D158' }}>₹{estimatedCost}</div>
                  <div style={{ fontSize: 9, color: '#8e8e93', fontWeight: 600 }}>EST. COST</div>
                </div>
                <div style={{ textAlign: 'center', padding: '10px', background: 'rgba(255,255,255,0.05)', borderRadius: 8 }}>
                  <div style={{ fontSize: 18, fontWeight: 800, color: '#FFD60A' }}>{repairDays}</div>
                  <div style={{ fontSize: 9, color: '#8e8e93', fontWeight: 600 }}>EST. DAYS</div>
                </div>
                <div style={{ textAlign: 'center', padding: '10px', background: 'rgba(255,255,255,0.05)', borderRadius: 8 }}>
                  <div style={{ fontSize: 18, fontWeight: 800, color: riskScore > 70 ? '#FF453A' : riskScore > 40 ? '#FF9F0A' : '#30D158' }}>
                    {riskScore.toFixed(0)}
                  </div>
                  <div style={{ fontSize: 9, color: '#8e8e93', fontWeight: 600 }}>RISK SCORE</div>
                </div>
              </div>

              {/* Safety Warning */}
              {safetyRisk && (
                <div style={{ marginTop: 12, padding: '10px', background: 'rgba(255,69,58,0.15)', borderRadius: 8, border: '1px solid rgba(255,69,58,0.3)' }}>
                  <div style={{ fontSize: 12, fontWeight: 700, color: '#FF453A' }}>⚠️ SAFETY HAZARD DETECTED</div>
                  <div style={{ fontSize: 11, color: '#8e8e93' }}>This issue poses immediate risk to public safety</div>
                </div>
              )}

              {/* Duplicate Detection Warning */}
              {ai?.duplicate_detection?.is_duplicate && (
                <div style={{ marginTop: 12, padding: '12px', background: 'rgba(255,159,10,0.15)', borderRadius: 10, border: '1px solid rgba(255,159,10,0.3)' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4 }}>
                    <span style={{ fontSize: 16 }}>📑</span>
                    <div style={{ fontSize: 12, fontWeight: 800, color: '#FF9F0A' }}>POTENTIAL DUPLICATE</div>
                  </div>
                  <div style={{ fontSize: 13, color: '#e5e5e7', lineHeight: 1.4, marginBottom: 8 }}>
                    Similar issue already reported nearby: <strong>#{ai.duplicate_detection.existing_issue_id || ai.duplicate_detection.existing_issue?.tracking_id}</strong>
                  </div>
                  <div style={{ fontSize: 11, color: '#8e8e93', display: 'flex', justifyContent: 'space-between' }}>
                    <span>Similarity: {ai.duplicate_detection.similarity.toFixed(1)}%</span>
                    <span>Distance: {ai.duplicate_detection.existing_issue?.distance_meters || '?'}m</span>
                  </div>
                </div>
              )}
            </div>

            {/* Location Card */}
            <div className="card-glass" style={{ marginBottom: 15 }}>
              <div style={{ fontSize: 12, color: '#8e8e93', fontWeight: 800, marginBottom: 10 }}>📍 LOCATION TAGGED</div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10, marginBottom: 10 }}>
                <div>
                  <div style={{ fontSize: 10, color: '#8e8e93' }}>LATITUDE</div>
                  <div style={{ fontSize: 14, fontWeight: 600, fontFamily: 'monospace' }}>{location?.lat?.toFixed(6)}</div>
                </div>
                <div>
                  <div style={{ fontSize: 10, color: '#8e8e93' }}>LONGITUDE</div>
                  <div style={{ fontSize: 14, fontWeight: 600, fontFamily: 'monospace' }}>{location?.lng?.toFixed(6)}</div>
                </div>
              </div>

              {(address || result?.address) && (
                <div style={{ paddingTop: 10, borderTop: '1px solid rgba(255,255,255,0.1)' }}>
                  <div style={{ fontSize: 10, color: '#8e8e93', marginBottom: 3 }}>ADDRESS</div>
                  <div style={{ fontSize: 13, lineHeight: 1.4 }}>{address || result?.address}</div>
                </div>
              )}

              <button
                onClick={() => window.open(`https://www.google.com/maps?q=${location?.lat},${location?.lng}`, '_blank')}
                style={{ marginTop: 12, width: '100%', padding: 12, borderRadius: 8, background: 'rgba(10,132,255,0.2)', border: '1px solid rgba(10,132,255,0.3)', color: '#0A84FF', fontWeight: 600, fontSize: 13 }}
              >
                Open in Google Maps →
              </button>
            </div>

            {/* Department Assignment */}
            <div className="card-glass" style={{ marginBottom: 20 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div>
                  <div style={{ fontSize: 10, color: '#8e8e93', fontWeight: 700 }}>ASSIGNED DEPARTMENT</div>
                  <div style={{ fontSize: 15, fontWeight: 600 }}>{department}</div>
                </div>
                <div style={{ fontSize: 11, color: '#8e8e93' }}>
                  Auth: {(authenticity * 100).toFixed(0)}%
                </div>
              </div>
            </div>
          </>
        )}

        {/* Action Buttons */}
        <button
          onClick={onConfirm}
          disabled={status !== 'completed'}
          style={{
            width: '100%',
            padding: 18,
            borderRadius: 14,
            background: status === 'completed' ? 'linear-gradient(135deg, #30D158, #34C759)' : '#1c1c1e',
            border: 'none',
            color: 'white',
            fontWeight: 700,
            fontSize: 17,
            opacity: status !== 'completed' ? 0.5 : 1,
            marginBottom: 12
          }}
        >
          {status === 'completed' ? '✓ Confirm & Submit Report' : 'Processing...'}
        </button>

        <button
          onClick={onRetake}
          style={{ width: '100%', padding: 14, background: 'transparent', border: 'none', color: '#8e8e93', fontWeight: 600, fontSize: 15 }}
        >
          ← Retake Photo
        </button>
      </div>
    </div>
  );
}

function Dashboard({ onStartReport }) {
  const [recentIssues, setRecentIssues] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getMyReports().then(data => {
      setRecentIssues(data.items.slice(0, 3));
      setLoading(false);
    });
  }, []);

  return (
    <div className="main-content" style={{ position: 'relative', minHeight: '100vh', paddingBottom: 100 }}>
      <div style={{ padding: '20px 16px' }}>
        <div style={{ fontSize: 28, fontWeight: 700 }}>Hello, {api.user?.name || 'Surveyor'} 👋</div>
        <div style={{ color: '#8e8e93', fontSize: 14 }}>Field Operations • Live Node</div>
      </div>
      <div className="card-glass highlight-card" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <div><div style={{ fontSize: 32, fontWeight: 700 }}>{recentIssues.length}</div><div style={{ fontSize: 12, opacity: 0.8 }}>Recent Reports</div></div>
        <div style={{ fontSize: 40 }}>🛰️</div>
      </div>
      <div style={{ padding: '24px 16px 8px', fontSize: 13, color: '#8e8e93' }}>LIVE ACTIVITY</div>

      {loading ? (
        <div style={{ textAlign: 'center', padding: 30 }} className="spinning">⚙️</div>
      ) : recentIssues.length === 0 ? (
        <div style={{ textAlign: 'center', padding: 40, color: '#8e8e93' }}>No recent reports</div>
      ) : (
        recentIssues.map(issue => (
          <div key={issue.id} className="card-glass" style={{ margin: '8px 16px', padding: 16, display: 'flex', gap: 12 }}>
            <div style={{ width: 44, height: 44, borderRadius: 8, overflow: 'hidden' }}>
              <img src={issue.image_urls[0]} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
            </div>
            <div style={{ flex: 1 }}>
              <div style={{ fontWeight: 600 }}>{issue.issue_type.replace('_', ' ').toUpperCase()}</div>
              <div style={{ fontSize: 11, color: '#8e8e93' }}>{issue.tracking_id} • {new Date(issue.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</div>
            </div>
            <div className={`badge ${issue.status === 'ai_verified' ? 'badge-blue' : 'badge-yellow'}`} style={{ alignSelf: 'center', fontSize: 9 }}>
              {issue.status.replace('_', ' ')}
            </div>
          </div>
        ))
      )}
      {/* Floating Action Button for Add/Report, always visible bottom right */}
      <button
        className="fab"
        onClick={onStartReport}
        style={{
          position: 'fixed',
          bottom: 90,
          right: 24,
          width: 64,
          height: 64,
          borderRadius: '50%',
          background: '#d32f2f',
          color: '#fff',
          border: 'none',
          boxShadow: '0 4px 16px rgba(211,47,47,0.2)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          fontSize: 36,
          zIndex: 1000,
          cursor: 'pointer',
          transition: 'background 0.2s',
        }}
        aria-label="Add Report"
        title="Add Report"
      >
        +
      </button>
    </div>
  );
}

function ResolveView({ task, onBack, onComplete }) {
  const [step, setStep] = useState('DETAILS'); // DETAILS, CAPTURE, VERIFYING, RESULT, BILL_UPLOAD, AUDITING, BILL_RESULT
  const [afterImage, setAfterImage] = useState(null);
  const [verification, setVerification] = useState(null);
  const [auditResult, setAuditResult] = useState(null);
  const fileInputRef = useRef(null);
  const billInputRef = useRef(null);

  const handleCapture = (e) => {
    const file = e.target.files[0];
    if (file) {
      setAfterImage(URL.createObjectURL(file));
      verify(file);
    }
  };

  const verify = async (file) => {
    setStep('VERIFYING');
    try {
      const data = await api.resolveIssue(task.tracking_id, file);
      setVerification(data);
      setStep('RESULT');
    } catch (e) { setStep('CAPTURE'); }
  };

  const handleBillUpload = async (e) => {
    const file = e.target.files[0];
    if (file) {
      setStep('AUDITING');
      try {
        const data = await api.uploadBill(task.tracking_id, file);
        setAuditResult(data.audit_data);
        setStep('BILL_RESULT');
      } catch (e) { setStep('RESULT'); }
    }
  };

  const openInMaps = () => {
    const url = `https://www.google.com/maps?q=${task.latitude},${task.longitude}`;
    window.open(url, '_blank');
  };

  const getPriorityColor = (priority) => {
    switch (priority) {
      case 'critical': return '#FF453A';
      case 'high': return '#FF9F0A';
      case 'medium': return '#0A84FF';
      default: return '#30D158';
    }
  };

  // Details View - Show complete issue information
  if (step === 'DETAILS') {
    return (
      <div style={{ height: '100vh', background: '#000', color: 'white', display: 'flex', flexDirection: 'column', overflowY: 'auto' }}>
        <div style={{ padding: '20px 16px' }}>
          <button onClick={onBack} style={{ background: 'none', border: 'none', color: '#0A84FF', fontSize: 16, textAlign: 'left', marginBottom: 10 }}>← Back to Tasks</button>

          {/* Header with tracking ID and priority */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 15 }}>
            <div>
              <h2 style={{ margin: 0, fontSize: 22 }}>Issue Details</h2>
              <p style={{ color: '#8e8e93', fontSize: 14, margin: '5px 0 0' }}>{task.tracking_id}</p>
            </div>
            <span className="badge" style={{
              background: getPriorityColor(task.priority) + '20',
              color: getPriorityColor(task.priority),
              padding: '6px 12px',
              borderRadius: 8,
              fontWeight: 700,
              fontSize: 11,
              textTransform: 'uppercase'
            }}>
              {task.priority || 'Medium'}
            </span>
          </div>

          {/* Issue Image */}
          <div style={{ position: 'relative', marginBottom: 15 }}>
            <img
              src={task.image_urls?.[0] || '/placeholder.jpg'}
              style={{ width: '100%', height: 200, objectFit: 'cover', borderRadius: 12 }}
              alt="Issue"
            />
            <div style={{
              position: 'absolute',
              bottom: 10,
              left: 10,
              background: 'rgba(0,0,0,0.7)',
              padding: '4px 10px',
              borderRadius: 6,
              fontSize: 12,
              fontWeight: 600
            }}>
              {task.issue_type?.replace('_', ' ').toUpperCase() || 'CIVIC ISSUE'}
            </div>
          </div>

          {/* Issue Details Card */}
          <div className="card-glass" style={{ marginBottom: 15 }}>
            <div style={{ fontSize: 12, color: '#8e8e93', marginBottom: 5, fontWeight: 600 }}>DESCRIPTION</div>
            <p style={{ fontSize: 15, lineHeight: 1.5, margin: 0 }}>
              {task.description || task.title || 'No description provided'}
            </p>
          </div>

          {/* Location Card */}
          <div className="card-glass" style={{ marginBottom: 15 }} onClick={openInMaps}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
              <div style={{ flex: 1 }}>
                <div style={{ fontSize: 12, color: '#8e8e93', marginBottom: 5, fontWeight: 600 }}>📍 LOCATION</div>
                <p style={{ fontSize: 14, margin: '0 0 8px', lineHeight: 1.4 }}>
                  {task.address || `${task.latitude?.toFixed(6)}, ${task.longitude?.toFixed(6)}`}
                </p>
                <div style={{ fontSize: 12, color: '#0A84FF' }}>Tap to open in Google Maps →</div>
              </div>
              <div style={{
                width: 80,
                height: 80,
                borderRadius: 8,
                background: '#1c1c1e',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontSize: 30
              }}>
                🗺️
              </div>
            </div>
          </div>

          {/* Additional Info Grid */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10, marginBottom: 15 }}>
            <div className="card-glass">
              <div style={{ fontSize: 10, color: '#8e8e93', marginBottom: 3 }}>STATUS</div>
              <div style={{ fontSize: 14, fontWeight: 600, color: '#FF9F0A' }}>
                {task.status?.replace('_', ' ').toUpperCase() || 'ASSIGNED'}
              </div>
            </div>
            <div className="card-glass">
              <div style={{ fontSize: 10, color: '#8e8e93', marginBottom: 3 }}>RISK SCORE</div>
              <div style={{ fontSize: 14, fontWeight: 600, color: task.risk_score > 70 ? '#FF453A' : task.risk_score > 40 ? '#FF9F0A' : '#30D158' }}>
                {task.risk_score?.toFixed(0) || 'N/A'}/100
              </div>
            </div>
            <div className="card-glass">
              <div style={{ fontSize: 10, color: '#8e8e93', marginBottom: 3 }}>REPORTED</div>
              <div style={{ fontSize: 14, fontWeight: 600 }}>
                {task.created_at ? new Date(task.created_at).toLocaleDateString() : 'N/A'}
              </div>
            </div>
            <div className="card-glass">
              <div style={{ fontSize: 10, color: '#8e8e93', marginBottom: 3 }}>WARD</div>
              <div style={{ fontSize: 14, fontWeight: 600 }}>
                {task.ward_id || 'N/A'}
              </div>
            </div>
          </div>

          {/* Department Card */}
          {task.department && (
            <div className="card-glass" style={{ marginBottom: 15, borderLeft: '3px solid #0A84FF' }}>
              <div style={{ fontSize: 12, color: '#0A84FF', marginBottom: 5, fontWeight: 600 }}>🏢 ASSIGNED DEPARTMENT</div>
              <p style={{ fontSize: 15, margin: 0, fontWeight: 600, color: '#e5e5e7' }}>
                {task.department}
              </p>
            </div>
          )}

          {/* AI Analysis if available */}
          {task.ai_analysis && (
            <div className="card-glass" style={{ marginBottom: 15, borderLeft: '3px solid #BF5AF2' }}>
              <div style={{ fontSize: 12, color: '#BF5AF2', marginBottom: 5, fontWeight: 600 }}>🤖 AI ANALYSIS</div>
              <p style={{ fontSize: 13, margin: 0, lineHeight: 1.5, color: '#e5e5e7' }}>
                {typeof task.ai_analysis === 'string' ? task.ai_analysis : JSON.stringify(task.ai_analysis)}
              </p>
            </div>
          )}

          {/* Start Resolution Button */}
          <button
            onClick={() => setStep('CAPTURE')}
            style={{
              width: '100%',
              padding: 16,
              borderRadius: 12,
              background: 'linear-gradient(135deg, #0A84FF, #5E5CE6)',
              border: 'none',
              color: 'white',
              fontWeight: 700,
              fontSize: 16,
              marginTop: 10
            }}
          >
            📷 Start Resolution - Upload After Image
          </button>
        </div>
      </div>
    );
  }

  // Resolution Capture View
  return (
    <div style={{ height: '100vh', background: '#000', color: 'white', padding: 20, display: 'flex', flexDirection: 'column', overflowY: 'auto' }}>
      <button onClick={() => setStep('DETAILS')} style={{ background: 'none', border: 'none', color: '#0A84FF', fontSize: 16, textAlign: 'left' }}>← Back to Details</button>
      <h2 style={{ margin: '15px 0 5px' }}>Resolution Center</h2>
      <p style={{ color: '#8e8e93', fontSize: 14, marginBottom: 20 }}>{task.tracking_id}</p>

      {/* Before/After Display */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10, marginBottom: 20 }}>
        <div style={{ position: 'relative' }}>
          <div style={{ position: 'absolute', top: 5, left: 5, background: 'rgba(0,0,0,0.6)', padding: '2px 6px', borderRadius: 4, fontSize: 10 }}>BEFORE</div>
          <img src={task.image_urls[0]} style={{ width: '100%', aspectRatio: '1/1', objectFit: 'cover', borderRadius: 12 }} />
        </div>
        <div onClick={() => step === 'CAPTURE' && fileInputRef.current.click()} style={{ position: 'relative', background: '#1c1c1e', borderRadius: 12, display: 'flex', alignItems: 'center', justifyContent: 'center', border: step === 'CAPTURE' ? '2px dashed #333' : 'none' }}>
          <div style={{ position: 'absolute', top: 5, left: 5, background: 'rgba(0,0,0,0.6)', padding: '2px 6px', borderRadius: 4, fontSize: 10 }}>AFTER</div>
          {afterImage ? <img src={afterImage} style={{ width: '100%', aspectRatio: '1/1', objectFit: 'cover', borderRadius: 12 }} /> : <div style={{ textAlign: 'center' }}><div style={{ fontSize: 24 }}>📷</div><div style={{ fontSize: 10, color: '#8e8e93' }}>Capture Proof</div></div>}
          <input type="file" ref={fileInputRef} onChange={handleCapture} accept="image/*" capture="environment" style={{ display: 'none' }} />
        </div>
      </div>

      {step === 'VERIFYING' && <div className="card-glass" style={{ textAlign: 'center', padding: 40 }}><div className="spinning" style={{ fontSize: 32 }}>⚙️</div><div style={{ marginTop: 15, fontWeight: 600 }}>AI Evaluating Repair...</div></div>}

      {(step === 'RESULT' || step === 'BILL_UPLOAD' || step === 'AUDITING' || step === 'BILL_RESULT') && verification && (
        <div className="card-glass" style={{ border: `1px solid ${verification.status === 'success' ? '#30D158' : '#FF453A'}` }}>
          <div style={{ fontSize: 18, fontWeight: 700, color: verification.status === 'success' ? '#30D158' : '#FF453A', marginBottom: 10 }}>{verification.status === 'success' ? 'Resolution Verified' : 'Resolution Refused'}</div>
          <p style={{ fontSize: 14 }}>{verification.message}</p>

          {verification.status === 'success' && step === 'RESULT' && (
            <button onClick={() => billInputRef.current.click()} style={{ width: '100%', marginTop: 20, padding: 14, borderRadius: 12, background: '#0A84FF', border: 'none', color: 'white', fontWeight: 600 }}>
              Upload Contractor Bill/Quotation
            </button>
          )}
          <input type="file" ref={billInputRef} onChange={handleBillUpload} accept="image/*" style={{ display: 'none' }} />
        </div>
      )}

      {step === 'AUDITING' && <div className="card-glass" style={{ textAlign: 'center', padding: 40 }}><div className="spinning" style={{ fontSize: 32 }}>📄</div><div style={{ marginTop: 15, fontWeight: 600 }}>AI Auditing Bill...</div><div style={{ fontSize: 12, opacity: 0.6 }}>Extracting GST, Items & Amount</div></div>}

      {step === 'BILL_RESULT' && auditResult && (
        <div className="card-glass" style={{ border: '1px solid #0A84FF', background: 'rgba(10, 132, 255, 0.05)' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 15 }}>
            <span style={{ fontSize: 14, fontWeight: 700 }}>AI AUDIT REPORT</span>
            <span className="badge badge-blue">Verified</span>
          </div>

          <div style={{ marginBottom: 12 }}>
            <div style={{ fontSize: 10, color: '#8e8e93' }}>CONTRACTOR</div>
            <div style={{ fontSize: 15, fontWeight: 600 }}>{auditResult.contractor_name}</div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10, marginBottom: 12 }}>
            <div>
              <div style={{ fontSize: 10, color: '#8e8e93' }}>GSTIN</div>
              <div style={{ fontSize: 13, fontFamily: 'monospace' }}>{auditResult.gst_number || 'N/A'}</div>
            </div>
            <div>
              <div style={{ fontSize: 10, color: '#8e8e93' }}>TOTAL AMOUNT</div>
              <div style={{ fontSize: 16, fontWeight: 700, color: '#30D158' }}>₹{auditResult.total_amount?.toLocaleString()}</div>
            </div>
          </div>

          <button onClick={onComplete} style={{ width: '100%', marginTop: 10, padding: 14, borderRadius: 12, background: '#30D158', border: 'none', color: 'white', fontWeight: 600 }}>
            Submit to Finance Dept
          </button>
        </div>
      )}
    </div>
  );
}

function ActivityLog({ role }) {
  const [reports, setReports] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchHistory = async () => {
      try {
        if (role === 'ENGINEER') {
          // Engineers see funds (money received)
          const data = await api.getFunds();
          setReports(data.map(f => ({
            id: f.id,
            tracking_id: f.issue_tracking_id,
            issue_type: 'REPAIR WORK',
            status: f.status,
            approved_amount: f.approved_amount
          })));
        } else {
          // Surveyors see reports
          const data = await api.getMyReports();
          setReports(data.items.map(i => ({
            id: i.id,
            tracking_id: i.tracking_id,
            issue_type: i.issue_type,
            status: i.status
          })));
        }
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    };
    fetchHistory();
  }, [role]);

  return (
    <div className="main-content">
      <div style={{ padding: '20px 16px' }}>
        <h2>{role === 'ENGINEER' ? 'Disbursement Ledger' : 'Reporting History'}</h2>
        <p style={{ color: '#8e8e93', fontSize: 14 }}>Real-time Governance Ledger</p>
      </div>
      {loading ? (
        <div style={{ textAlign: 'center', padding: 40 }} className="spinning">⚙️</div>
      ) : reports.length === 0 ? (
        <div style={{ textAlign: 'center', padding: 40, color: '#8e8e93' }}>No activity records found</div>
      ) : (
        reports.map(item => (
          <div key={item.id} className="card-glass" style={{ margin: '8px 16px', display: 'flex', gap: 12, borderLeft: item.status === 'released' ? '4px solid #30D158' : '1px solid #333' }}>
            <div style={{ flex: 1 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span style={{ fontWeight: 600 }}>{item.issue_type.toUpperCase()}</span>
                <span className={`badge ${item.status === 'released' ? 'badge-green' : 'badge-yellow'}`} style={{ fontSize: 9 }}>{item.status.replace('_', ' ')}</span>
              </div>
              <div style={{ fontSize: 12, color: '#8e8e93', marginTop: 4 }}>Ref: {item.tracking_id}</div>

              {item.status === 'released' && (
                <div style={{ marginTop: 10, padding: '8px 12px', background: 'rgba(48, 209, 88, 0.1)', borderRadius: 8, border: '1px solid rgba(48, 209, 88, 0.2)' }}>
                  <div style={{ fontSize: 10, color: '#30D158', fontWeight: 700 }}>PAYMENT RECEIVED</div>
                  <div style={{ fontSize: 18, fontWeight: 800, color: '#fff' }}>₹{item.approved_amount?.toLocaleString()}</div>
                  <div style={{ fontSize: 9, opacity: 0.6 }}>On-Chain Fund Release</div>
                </div>
              )}
            </div>
          </div>
        ))
      )}
    </div>
  );
}

function TaskList({ onSelectTask }) {
  const [tasks, setTasks] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getMyTasks()
      .then(res => { setTasks(res); setLoading(false); })
      .catch(() => setLoading(false));
  }, []);

  const getPriorityColor = (priority) => {
    switch (priority) {
      case 'critical': return '#FF453A';
      case 'high': return '#FF9F0A';
      case 'medium': return '#0A84FF';
      default: return '#30D158';
    }
  };

  return (
    <div className="main-content">
      <div style={{ padding: '20px 16px' }}>
        <h2>Engineer Tasks</h2>
        <p style={{ color: '#8e8e93', fontSize: 14 }}>Field assignments for resolution</p>
      </div>
      {loading ? (
        <div style={{ textAlign: 'center', padding: 40 }} className="spinning">⚙️</div>
      ) : tasks.length === 0 ? (
        <div style={{ textAlign: 'center', padding: 60, color: '#8e8e93' }}>No active assignments</div>
      ) : (
        tasks.map(task => (
          <div key={task.id} className="card-glass" onClick={() => onSelectTask(task)} style={{ margin: '8px 16px', display: 'flex', gap: 15, borderLeft: `4px solid ${getPriorityColor(task.priority)}`, cursor: 'pointer' }}>
            <img src={task.image_urls?.[0] || '/placeholder.jpg'} style={{ width: 70, height: 70, borderRadius: 10, objectFit: 'cover' }} alt="" />
            <div style={{ flex: 1 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <div style={{ fontWeight: 600, fontSize: 15 }}>{task.issue_type?.replace('_', ' ').toUpperCase() || 'ISSUE'}</div>
                <span className="badge" style={{ background: getPriorityColor(task.priority) + '30', color: getPriorityColor(task.priority), fontSize: 9 }}>
                  {task.priority?.toUpperCase() || 'ASSIGNED'}
                </span>
              </div>
              <div style={{ fontSize: 12, color: '#8e8e93', marginTop: 2 }}>{task.tracking_id}</div>
              {task.department && (
                <div style={{ fontSize: 11, color: '#0A84FF', marginTop: 4, display: 'flex', alignItems: 'center', gap: 4 }}>
                  <span>🏢</span>
                  <span>{task.department}</span>
                </div>
              )}
              <div style={{ fontSize: 11, color: '#8e8e93', marginTop: 4, display: 'flex', alignItems: 'center', gap: 4 }}>
                <span>📍</span>
                <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', maxWidth: 180 }}>
                  {task.address || `${task.latitude?.toFixed(4)}, ${task.longitude?.toFixed(4)}`}
                </span>
              </div>
            </div>
            <div style={{ alignSelf: 'center', color: '#8e8e93' }}>→</div>
          </div>
        ))
      )}
    </div>
  );
}

function App() {
  const [view, setView] = useState('LOGIN');
  const [role, setRole] = useState(null);
  const [activeTab, setActiveTab] = useState('HOME');
  const [capturedData, setCapturedData] = useState(null);
  const [selectedTask, setSelectedTask] = useState(null);
  const [isLoggingIn, setIsLoggingIn] = useState(false);
  const [notifications, setNotifications] = useState([]);

  // Connect WebSocket after login
  useEffect(() => {
    if (role && api.token) {
      // Extract user ID from token or use a placeholder
      const userId = api.user?.id || 'mobile-user';
      connectWebSocket(userId);

      // Listen for real-time updates
      const removeListener = addWsListener((data) => {
        if (data.type === 'STATUS_UPDATE') {
          setNotifications(prev => [{
            id: Date.now(),
            message: `Issue ${data.data.issue?.tracking_id} status: ${data.data.new_status}`,
            time: new Date().toLocaleTimeString()
          }, ...prev.slice(0, 4)]);
        } else if (data.type === 'NOTIFICATION') {
          setNotifications(prev => [{
            id: Date.now(),
            message: data.data.message || 'New notification',
            time: new Date().toLocaleTimeString()
          }, ...prev.slice(0, 4)]);
        }
      });

      return removeListener;
    }
  }, [role]);

  const handleLogin = async (r) => {
    setIsLoggingIn(true);
    try {
      const success = await api.login(r);
      setIsLoggingIn(false);
      if (success) {
        setRole(r === 'surveyor' ? 'SURVEYOR' : 'ENGINEER');
        setView('DASHBOARD');
      }
    } catch (err) {
      setIsLoggingIn(false);
      alert(`System connection failed: ${err.message}. Please check if backend is running on 127.0.0.1:8000`);
    }
  };

  const handleReset = () => {
    localStorage.clear();
    window.location.reload();
  };

  if (view === 'LOGIN') return (
    <div style={{ height: '100vh', background: '#000', display: 'flex', flexDirection: 'column', padding: 30, justifyContent: 'center', position: 'relative', overflow: 'hidden' }}>
      {/* Decorative background elements */}
      <div style={{ position: 'absolute', top: '-10%', right: '-10%', width: '60%', height: '40%', background: 'radial-gradient(circle, rgba(10, 132, 255, 0.15) 0%, transparent 70%)', zIndex: 0 }}></div>
      <div style={{ position: 'absolute', bottom: '-10%', left: '-10%', width: '60%', height: '40%', background: 'radial-gradient(circle, rgba(88, 86, 214, 0.1) 0%, transparent 70%)', zIndex: 0 }}></div>

      <div style={{ position: 'relative', zIndex: 1 }}>
        <h1 style={{ fontSize: 48, fontWeight: 900, margin: 0, letterSpacing: -2, background: 'linear-gradient(to bottom, #fff, #8e8e93)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' }}>CivicLens</h1>
        <p style={{ color: '#8e8e93', marginBottom: 60, fontSize: 18, fontWeight: 500 }}>Infrastructure Verification Engine</p>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          <button
            disabled={isLoggingIn}
            onClick={() => handleLogin('surveyor')}
            style={{
              padding: '28px 24px',
              borderRadius: 24,
              background: 'rgba(28, 28, 30, 0.6)',
              backdropFilter: 'blur(20px)',
              border: '1px solid rgba(255, 255, 255, 0.1)',
              color: 'white',
              textAlign: 'left',
              opacity: isLoggingIn ? 0.5 : 1,
              cursor: 'pointer',
              boxShadow: '0 4px 24px rgba(0,0,0,0.2)'
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <div style={{ fontSize: 20, fontWeight: 800, marginBottom: 4, display: 'flex', alignItems: 'center', gap: 8 }}>
                  <span style={{ fontSize: 24 }}>🔭</span> Field Surveyor
                </div>
                <div style={{ fontSize: 13, color: '#8e8e93', fontWeight: 500 }}>Global reporting & verification</div>
              </div>
              <div style={{ fontSize: 24, opacity: 0.5 }}>→</div>
            </div>
          </button>

          <button
            disabled={isLoggingIn}
            onClick={() => setView('WARD_SELECT')}
            style={{
              padding: '28px 24px',
              borderRadius: 24,
              background: 'rgba(28, 28, 30, 0.6)',
              backdropFilter: 'blur(20px)',
              border: '1px solid rgba(255, 255, 255, 0.1)',
              color: 'white',
              textAlign: 'left',
              opacity: isLoggingIn ? 0.5 : 1,
              cursor: 'pointer',
              boxShadow: '0 4px 24px rgba(0,0,0,0.2)'
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <div style={{ fontSize: 20, fontWeight: 800, marginBottom: 4, display: 'flex', alignItems: 'center', gap: 8 }}>
                  <span style={{ fontSize: 24 }}>👷</span> Ward Engineer
                </div>
                <div style={{ fontSize: 13, color: '#8e8e93', fontWeight: 500 }}>Boundary-specific maintenance</div>
              </div>
              <div style={{ fontSize: 24, opacity: 0.5 }}>→</div>
            </div>
          </button>
        </div>

        <div style={{ textAlign: 'center', marginTop: 80 }}>
          <button onClick={handleReset} style={{ background: 'none', border: 'none', color: '#636366', fontSize: 12, cursor: 'pointer', fontWeight: 600, letterSpacing: 0.5 }}>RESET SYSTEM CACHE</button>
        </div>
      </div>
    </div>
  );

  if (view === 'WARD_SELECT') return (
    <WardSelect onBack={() => setView('LOGIN')} onSelect={async (ward) => {
      setIsLoggingIn(true);
      try {
        const email = `engineer.${ward.code.toLowerCase()}@civiclens.com`;
        const success = await api.login('engineer', email);
        setIsLoggingIn(false);
        if (success) {
          setRole('ENGINEER');
          setView('DASHBOARD');
        }
      } catch (err) {
        setIsLoggingIn(false);
        alert("Ward access failed. This ward might not have an assigned engineer yet.");
      }
    }} />
  );

  if (view === 'CAMERA') return <CameraView onCapture={(f, u, l, w, addr) => { setCapturedData({ f, u, l, w, addr }); setView('ANALYSIS'); }} onBack={() => setView('DASHBOARD')} />;
  if (view === 'ANALYSIS' && capturedData) return <AnalysisView imageFile={capturedData.f} imageSrc={capturedData.u} location={capturedData.l} wardInfo={capturedData.w} address={capturedData.addr} onConfirm={() => { confetti(); setView('DASHBOARD'); setCapturedData(null); }} onRetake={() => setView('CAMERA')} />;
  if (view === 'RESOLVE' && selectedTask) return <ResolveView task={selectedTask} onBack={() => setView('DASHBOARD')} onComplete={() => { confetti(); setView('DASHBOARD'); setSelectedTask(null); }} />;

  return (
    <div className="app-container">
      <header className="header">
        <div className="header-title-container"><span className="header-label">CIVICLENS • {role}</span><span className="header-title">{role === 'SURVEYOR' ? 'Field Ops' : 'Maintenance'}</span></div>
        {/* Notification indicator */}
        {notifications.length > 0 && (
          <div style={{
            position: 'absolute',
            right: 16,
            top: '50%',
            transform: 'translateY(-50%)',
            background: '#ff453a',
            color: 'white',
            borderRadius: 10,
            padding: '2px 8px',
            fontSize: 12,
            fontWeight: 600
          }}>
            {notifications.length}
          </div>
        )}
      </header>

      {/* Real-time notification banner */}
      {notifications.length > 0 && (
        <div style={{
          background: 'linear-gradient(90deg, #007AFF, #5856D6)',
          padding: '8px 16px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <span style={{ fontSize: 14 }}>🔔</span>
            <span style={{ fontSize: 13 }}>{notifications[0]?.message}</span>
          </div>
          <button
            onClick={() => setNotifications([])}
            style={{ background: 'none', border: 'none', color: 'white', fontSize: 18, cursor: 'pointer' }}
          >
            ×
          </button>
        </div>
      )}

      {activeTab === 'HOME' && (role === 'SURVEYOR' ? <Dashboard onStartReport={() => setView('CAMERA')} /> : <TaskList onSelectTask={(t) => { setSelectedTask(t); setView('RESOLVE'); }} />)}
      <nav className="tab-bar">
        <button className={`tab-btn ${activeTab === 'HOME' ? 'active' : ''}`} onClick={() => setActiveTab('HOME')}><span className="tab-icon"><IconHome /></span><span className="tab-label">Home</span></button>
        <div style={{ width: 48 }}></div>
        <button className={`tab-btn ${activeTab === 'REPORTS' ? 'active' : ''}`} onClick={() => setActiveTab('REPORTS')}><span className="tab-icon"><IconList /></span><span className="tab-label">Activity</span></button>
      </nav>
    </div>
  );
}
export default App;
