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

  useEffect(() => {
    api.listWards().then(data => {
      setWards(data.items);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  return (
    <div style={{ padding: '30px 20px', height: '100vh', background: '#000', display: 'flex', flexDirection: 'column' }}>
      <button onClick={onBack} style={{ background: 'none', border: 'none', color: '#0A84FF', fontSize: 17, fontWeight: 600, textAlign: 'left', marginBottom: 25, display: 'flex', alignItems: 'center', gap: 4 }}>
        <span style={{ fontSize: 20 }}>‹</span> Back
      </button>
      <h2 style={{ fontSize: 34, fontWeight: 900, margin: '0 0 8px 0', letterSpacing: -1 }}>Select Ward</h2>
      <p style={{ color: '#8e8e93', fontSize: 15, marginBottom: 35, lineHeight: 1.5, fontWeight: 500 }}>Operational visibility is scoped to your administrative boundary.</p>

      <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 12 }}>
        {loading ? (
          <div style={{ textAlign: 'center', padding: 60 }}>
            <div className="spinning" style={{ fontSize: 32, marginBottom: 16 }}>⚙️</div>
            <div style={{ color: '#8e8e93', fontSize: 14 }}>Fetching Ward Ledger...</div>
          </div>
        ) : wards.length === 0 ? (
          <div style={{ textAlign: 'center', padding: 40, color: '#8e8e93' }}>No administrative wards found.</div>
        ) : wards.map(ward => (
          <div
            key={ward.id}
            onClick={() => onSelect(ward)}
            className="card-glass"
            style={{
              margin: 0,
              padding: '24px',
              cursor: 'pointer',
              border: '1px solid rgba(255,255,255,0.08)',
              background: 'rgba(28, 28, 30, 0.4)',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
              <div style={{ flex: 1 }}>
                <div style={{ fontWeight: 800, fontSize: 19, marginBottom: 4 }}>{ward.name}</div>
                <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                  <span className="badge badge-blue" style={{ fontSize: 9 }}>{ward.code}</span>
                  <span style={{ fontSize: 12, color: '#8e8e93' }}>{ward.zone || 'Central Zone'}</span>
                </div>
              </div>
              <div style={{ textAlign: 'right' }}>
                <div style={{ fontSize: 10, color: '#8e8e93', fontWeight: 700, marginBottom: 2 }}>RISK INDEX</div>
                <div style={{ fontWeight: 900, fontSize: 20, color: ward.current_risk_score > 70 ? '#ff453a' : '#30D158' }}>{ward.current_risk_score.toFixed(1)}</div>
              </div>
            </div>
            <div style={{ marginTop: 16, display: 'flex', gap: 12, fontSize: 12, color: '#8e8e93', borderTop: '1px solid rgba(255,255,255,0.05)', paddingTop: 12 }}>
              <div><b>{ward.total_issues || 0}</b> total</div>
              <div><b>{ward.pending_issues || 0}</b> active</div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function CameraView({ onCapture, onBack }) {
  const [gpsLocked, setGpsLocked] = useState(false);
  const [location, setLocation] = useState(null);
  const [wardInfo, setWardInfo] = useState(null);
  const fileInputRef = useRef(null);

  useEffect(() => {
    // For localhost testing, allow manual location if GPS is slow
    const isLocal = window.location.hostname === 'localhost';
    if (isLocal) {
      // Set a default Mumbai location for dev
      const mockLoc = { lat: 19.0176, lng: 72.8561, acc: 10 };
      setLocation(mockLoc);
      setGpsLocked(true);
      api.getWard(mockLoc.lat, mockLoc.lng).then(setWardInfo);
    }

    const watchId = navigator.geolocation.watchPosition(
      async (pos) => {
        const newLoc = {
          lat: pos.coords.latitude,
          lng: pos.coords.longitude,
          acc: pos.coords.accuracy
        };
        setGpsLocked(true);
        setLocation(newLoc);
        // Only fetch ward info once or if location changes significantly
        if (!wardInfo) {
          try {
            const data = await api.getWard(newLoc.lat, newLoc.lng);
            if (data && data.ward) setWardInfo(data);
          } catch (e) {
            console.error("Ward identification failed", e);
          }
        }
      },
      (err) => {
        if (!isLocal) setGpsLocked(false);
      },
      { enableHighAccuracy: true, timeout: 5000 }
    );
    return () => navigator.geolocation.clearWatch(watchId);
  }, []);

  return (
    <div className="upload-container">
      <div className="camera-viewport">
        <input type="file" accept="image/*" capture="environment" ref={fileInputRef} style={{ display: 'none' }} onChange={(e) => {
          const file = e.target.files[0];
          if (file) onCapture(file, URL.createObjectURL(file), location, wardInfo);
        }} />
        <div style={{ position: 'absolute', inset: 0, background: '#1c1c1e', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}>
          <div style={{ fontSize: 48, marginBottom: 24 }}>📸</div>
          <div style={{ color: '#8e8e93', fontSize: 16, fontWeight: 500 }}>Ready to capture</div>
          <div style={{ color: '#444', fontSize: 13, marginTop: 8 }}>Tap the shutter button below</div>
        </div>
        <div className="gps-pill">
          <div className={`gps-dot ${gpsLocked ? 'active' : ''}`} />
          <span style={{ fontSize: 12, fontWeight: 600 }}>{gpsLocked ? (wardInfo ? `${wardInfo.ward} • GPS LOCKED` : "LOCATING WARD...") : "WAITING FOR GPS..."}</span>
        </div>
      </div>
      <div className="camera-controls">
        <button onClick={onBack} style={{ color: 'white', background: 'none', border: 'none', fontSize: 17, fontWeight: 500 }}>Cancel</button>
        <button className={`shutter-btn ${!gpsLocked ? 'disabled' : ''}`} onClick={() => (gpsLocked || window.location.hostname === 'localhost') && fileInputRef.current.click()}>
          <div className="shutter-inner" />
        </button>
      </div>
    </div>
  );
}

function AnalysisView({ imageFile, imageSrc, location, wardInfo, onConfirm, onRetake }) {
  const [status, setStatus] = useState('uploading'); // uploading, error, completed
  const [result, setResult] = useState(null);
  const [errorMsg, setErrorMsg] = useState(null);

  const performUpload = () => {
    setStatus('uploading');
    setErrorMsg(null);
    api.submitIssue(imageFile, location, wardInfo?.ward_id)
      .then(data => {
        if (data.id || data.tracking_id) {
          setResult(data);
          setStatus('completed');
        } else {
          throw new Error(data.detail || "Server Error");
        }
      })
      .catch((err) => {
        console.error("Upload failed", err);
        setStatus('error');
        setErrorMsg(err.message || "Failed to connect to AI engine");
      });
  };

  useEffect(() => {
    performUpload();
  }, []);

  // Extract duplicate and priority override info from AI analysis
  const duplicateInfo = result?.ai_analysis?.duplicate_detection;
  const priorityOverride = result?.ai_analysis?.priority_override;

  if (status === 'error') {
    return (
      <div style={{ padding: 30, height: '100vh', background: 'black', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', textAlign: 'center' }}>
        <div style={{ fontSize: 60, marginBottom: 20 }}>📡</div>
        <h3 style={{ fontSize: 24, fontWeight: 800, marginBottom: 12, color: '#ff453a' }}>Transmission Error</h3>
        <p style={{ color: '#8e8e93', fontSize: 15, marginBottom: 30, lineHeight: 1.5 }}>{errorMsg}</p>
        <div style={{ display: 'flex', flexDirection: 'column', width: '100%', gap: 12 }}>
          <button onClick={performUpload} style={{ padding: 18, borderRadius: 14, background: '#0A84FF', color: 'white', fontWeight: 600 }}>Retry Upload</button>
          <button onClick={onRetake} style={{ padding: 18, borderRadius: 14, background: '#1c1c1e', color: 'white', fontWeight: 600 }}>Cancel & Retake</button>
        </div>
      </div>
    )
  }

  return (
    <div style={{ padding: 20, height: '100vh', background: 'black', display: 'flex', flexDirection: 'column', overflowY: 'auto' }}>
      <div style={{ position: 'relative', borderRadius: 20, overflow: 'hidden', height: '40vh', marginBottom: 20, flexShrink: 0 }}>
        <img src={imageSrc} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
        {status !== 'completed' && <div className="scan-overlay" />}
        {status === 'completed' && result && (
          <div style={{ position: 'absolute', bottom: 12, left: 12, display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <div className="badge badge-blue">{result.issue_type}</div>
            <div className="badge badge-yellow">Risk: {result.risk_score}</div>
            {priorityOverride && <div className="badge" style={{ background: '#FF3B30' }}>⚡ Priority Boosted</div>}
          </div>
        )}
      </div>

      <div className="card-glass" style={{ marginBottom: 12 }}>
        <div style={{ marginBottom: 16, fontSize: 13, color: '#8e8e93' }}>AI VALIDATION PROTOCOL</div>
        <div className="step-item active completed"><div className="step-icon"><IconCheck /></div><div>Data Upload</div></div>
        <div className={`step-item active ${status === 'completed' ? 'completed' : ''}`}><div className="step-icon"><IconCheck /></div><div>AI Reasoning</div></div>
        <div className={`step-item active ${result?.blockchain_tx_create ? 'completed' : ''}`}><div className="step-icon"><IconCheck /></div><div>On-Chain Lock</div></div>
      </div>

      {/* Duplicate Detection Alert */}
      {duplicateInfo && duplicateInfo.is_duplicate && (
        <div className="card-glass" style={{ marginBottom: 12, borderLeft: '4px solid #FF9500' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 8 }}>
            <span style={{ fontSize: 20 }}>⚠️</span>
            <div style={{ fontSize: 14, fontWeight: 600, color: '#FF9500' }}>Duplicate Detected</div>
          </div>
          <div style={{ fontSize: 12, color: '#8e8e93', marginBottom: 4 }}>
            {(duplicateInfo.similarity * 100).toFixed(1)}% similar to existing issue
          </div>
          <div style={{ fontSize: 11, color: '#636366' }}>
            Ref: {duplicateInfo.existing_issue_id}
          </div>
          <div style={{ fontSize: 11, color: '#FF9500', marginTop: 8 }}>
            📝 {duplicateInfo.recommendation}
          </div>
        </div>
      )}

      {/* Priority Override Alert */}
      {priorityOverride && (
        <div className="card-glass" style={{ marginBottom: 12, borderLeft: '4px solid #FF3B30' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 8 }}>
            <span style={{ fontSize: 20 }}>🚨</span>
            <div style={{ fontSize: 14, fontWeight: 600, color: '#FF3B30' }}>Priority Override Applied</div>
          </div>
          <div style={{ fontSize: 12, marginBottom: 8 }}>
            <span style={{ color: '#8e8e93' }}>Priority:</span>{' '}
            <span style={{ textDecoration: 'line-through', color: '#636366' }}>{priorityOverride.original_priority}</span>{' '}
            <span style={{ color: '#30D158' }}>→</span>{' '}
            <span style={{ fontWeight: 600, color: '#FF3B30' }}>{priorityOverride.final_priority}</span>
            <span style={{ color: '#8e8e93' }}> (+{priorityOverride.boost_applied})</span>
          </div>
          <div style={{ fontSize: 11, color: '#8e8e93', marginBottom: 4 }}>
            <strong>Reason:</strong> {priorityOverride.boost_reasons?.join(', ') || 'Sensitive location'}
          </div>
          <div style={{ fontSize: 11, color: '#30D158', fontStyle: 'italic', background: 'rgba(48, 209, 88, 0.1)', padding: 8, borderRadius: 8, marginTop: 8 }}>
            💡 {priorityOverride.reasoning}
          </div>
        </div>
      )}

      <button onClick={onConfirm} disabled={status !== 'completed'} style={{ marginTop: 'auto', padding: 18, borderRadius: 14, background: '#0A84FF', color: 'white', fontWeight: 600, opacity: status !== 'completed' ? 0.5 : 1, flexShrink: 0 }}>Done</button>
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
    <div className="main-content">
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
      <div className="fab" onClick={onStartReport}><svg width="24" height="24" viewBox="0 0 24 24" fill="white"><path d="M19 13h-6v6h-2v-6H5v-2h6V5h2v6h6v2z" /></svg></div>
    </div>
  );
}

function ResolveView({ task, onBack, onComplete }) {
  const [step, setStep] = useState('CAPTURE'); // CAPTURE, VERIFYING, RESULT, BILL_UPLOAD, AUDITING, BILL_RESULT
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

  return (
    <div style={{ height: '100vh', background: '#000', color: 'white', padding: 20, display: 'flex', flexDirection: 'column', overflowY: 'auto' }}>
      <button onClick={onBack} style={{ background: 'none', border: 'none', color: '#0A84FF', fontSize: 16, textAlign: 'left' }}>← Back</button>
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
          <div key={task.id} className="card-glass" onClick={() => onSelectTask(task)} style={{ margin: '8px 16px', display: 'flex', gap: 15, borderLeft: '4px solid #f59e0b' }}>
            <img src={task.image_urls[0]} style={{ width: 60, height: 60, borderRadius: 10, objectFit: 'cover' }} />
            <div style={{ flex: 1 }}>
              <div style={{ fontWeight: 600 }}>{task.issue_type.toUpperCase()}</div>
              <div style={{ fontSize: 12, color: '#8e8e93' }}>{task.tracking_id}</div>
            </div>
            <div className="badge badge-yellow" style={{ alignSelf: 'center' }}>Assigned</div>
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

  if (view === 'CAMERA') return <CameraView onCapture={(f, u, l, w) => { setCapturedData({ f, u, l, w }); setView('ANALYSIS'); }} onBack={() => setView('DASHBOARD')} />;
  if (view === 'ANALYSIS' && capturedData) return <AnalysisView imageFile={capturedData.f} imageSrc={capturedData.u} location={capturedData.l} wardInfo={capturedData.w} onConfirm={() => { confetti(); setView('DASHBOARD'); setCapturedData(null); }} onRetake={() => setView('CAMERA')} />;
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
