import { useState, useEffect, useRef } from 'react';
import { Wallet, CheckCircle, Clock, Shield, ExternalLink, RefreshCw, FileText, AlertTriangle, Wifi, WifiOff } from 'lucide-react';
import api from '../services/api';

const statusColors = {
    pending: '#f59e0b',
    allocated: '#8b5cf6',
    escrowed: '#3b82f6',
    audit_pending: '#f59e0b',
    work_verified: '#10b981',
    released: '#22c55e',
    completed: '#22c55e',
    cancelled: '#ef4444'
};

function FundTracking() {
    const [funds, setFunds] = useState([]);
    const [stats, setStats] = useState({
        total_allocated: 0,
        total_released: 0,
        in_escrow_count: 0,
        verification_rate: 100
    });
    const [loading, setLoading] = useState(true);
    const [approvingId, setApprovingId] = useState(null);
    const [newAmount, setNewAmount] = useState('');
    const [selectedFund, setSelectedFund] = useState(null);

    // Real-time updates state
    const [wsConnected, setWsConnected] = useState(false);
    const [budgetAlerts, setBudgetAlerts] = useState([]);
    const [liveUpdates, setLiveUpdates] = useState([]);
    const wsRef = useRef(null);

    // Enhanced fund tracking data
    const [enhancedFundData, setEnhancedFundData] = useState(null);
    const [disbursementAnalytics, setDisbursementAnalytics] = useState(null);

    // ===== WebSocket Connection for Real-time Budget Updates =====
    useEffect(() => {
        const connectWebSocket = () => {
            try {
                const wsUrl = window.location.hostname === 'localhost'
                    ? 'ws://localhost:8000/ws/dashboard'
                    : `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/ws/dashboard`;

                wsRef.current = new WebSocket(wsUrl);

                wsRef.current.onopen = () => {
                    console.log('🔌 Budget WebSocket connected');
                    setWsConnected(true);
                };

                wsRef.current.onmessage = (event) => {
                    const data = JSON.parse(event.data);
                    console.log('📨 Budget WebSocket message:', data);

                    switch (data.type) {
                        case 'BUDGET_CHANGE':
                            setLiveUpdates(prev => [{
                                type: 'budget',
                                message: `Budget updated: ${data.data.department}-${data.data.category}`,
                                time: new Date().toLocaleTimeString(),
                                data: data.data
                            }, ...prev.slice(0, 9)]);

                            // Refresh enhanced fund data
                            fetchEnhancedData();
                            break;

                        case 'DISBURSEMENT_UPDATE':
                            setLiveUpdates(prev => [{
                                type: 'disbursement',
                                message: `Disbursement ${data.data.status}: ₹${data.data.amount?.toLocaleString()}`,
                                time: new Date().toLocaleTimeString(),
                                data: data.data
                            }, ...prev.slice(0, 9)]);

                            // Refresh fund data
                            fetchData();
                            break;

                        case 'THRESHOLD_WARNING':
                            setLiveUpdates(prev => [{
                                type: 'alert',
                                message: `⚠️ ${data.data.message}`,
                                time: new Date().toLocaleTimeString(),
                                data: data.data
                            }, ...prev.slice(0, 9)]);

                            // Update budget alerts
                            fetchBudgetAlerts();
                            break;

                        case 'FUND_TRACKING_UPDATE':
                            setLiveUpdates(prev => [{
                                type: 'fund',
                                message: `Fund tracking updated: ${data.data.fund_reference || 'Unknown'}`,
                                time: new Date().toLocaleTimeString(),
                                data: data.data
                            }, ...prev.slice(0, 9)]);

                            fetchData();
                            break;

                        case 'AI_ANALYSIS_COMPLETE':
                            setLiveUpdates(prev => [{
                                type: 'ai',
                                message: `🤖 ${data.data.message}`,
                                time: new Date().toLocaleTimeString(),
                                data: data.data
                            }, ...prev.slice(0, 9)]);
                            break;
                    }
                };

                wsRef.current.onclose = () => {
                    console.log('🔌 Budget WebSocket disconnected, reconnecting...');
                    setWsConnected(false);
                    setTimeout(connectWebSocket, 3000);
                };

                wsRef.current.onerror = (error) => {
                    console.error('Budget WebSocket error:', error);
                    setWsConnected(false);
                };
            } catch (err) {
                console.error('Budget WebSocket connection failed:', err);
                setWsConnected(false);
            }
        };

        connectWebSocket();

        return () => {
            if (wsRef.current) {
                wsRef.current.close();
            }
        };
    }, []);

    const fetchData = async () => {
        setLoading(true);
        try {
            // Use public endpoints that don't require authentication
            const [fundsData, statsData] = await Promise.all([
                api.request('/analytics/fund-requests'),
                api.request('/analytics/fund-stats-public')
            ]);
            setFunds(fundsData);
            setStats(statsData);
        } catch (err) {
            console.error('Failed to fetch funds data:', err);
        } finally {
            setLoading(false);
        }
    };

    const fetchEnhancedData = async () => {
        try {
            const [enhancedData, analyticsData] = await Promise.all([
                api.request('/analytics/enhanced-fund-tracking'),
                api.request('/analytics/disbursement-analytics')
            ]);
            setEnhancedFundData(enhancedData);
            setDisbursementAnalytics(analyticsData);
        } catch (err) {
            console.error('Failed to fetch enhanced fund data:', err);
        }
    };

    const fetchBudgetAlerts = async () => {
        try {
            const alertsData = await api.request('/analytics/budget-alerts');
            setBudgetAlerts(alertsData.alerts || []);
        } catch (err) {
            console.error('Failed to fetch budget alerts:', err);
        }
    };

    useEffect(() => {
        fetchData();
        fetchEnhancedData();
        fetchBudgetAlerts();

        // Refresh every 30 seconds
        const interval = setInterval(() => {
            fetchData();
            fetchEnhancedData();
        }, 30000);

        return () => clearInterval(interval);
    }, []);

    const handleApprove = async (fundId) => {
        if (!newAmount) return alert('Enter approved amount');

        // Prompt for admin credentials
        const email = prompt('Admin Login Required\n\nEmail:', 'admin@civiclens.com');
        if (!email) return;
        const password = prompt('Enter admin password:', 'admin123');
        if (!password) return;

        try {
            // Step 1: Login to get JWT token
            const loginResult = await api.login(email, password);
            if (!loginResult.access_token) {
                alert('Login failed: Invalid credentials');
                return;
            }

            // Step 2: Approve with authenticated token
            await api.request(`/funds/${fundId}/approve?approved_amount=${parseFloat(newAmount)}`, {
                method: 'POST'
            });
            setApprovingId(null);
            setNewAmount('');
            fetchData();
            alert('✅ Funds approved and released successfully!');
        } catch (err) {
            console.error('Approval error:', err);
            alert('Approval failed: ' + err.message);
        }
    };

    return (
        <div>
            <div className="page-header">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div>
                        <h1>Enhanced Fund Tracking</h1>
                        <p>AI-powered budget management with real-time insights</p>
                    </div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                        {/* WebSocket Status Indicator */}
                        <div style={{
                            display: 'flex',
                            alignItems: 'center',
                            gap: '0.5rem',
                            padding: '0.5rem 1rem',
                            borderRadius: '9999px',
                            background: wsConnected ? 'rgba(34, 197, 94, 0.1)' : 'rgba(239, 68, 68, 0.1)',
                            color: wsConnected ? '#22c55e' : '#ef4444',
                            fontSize: '0.875rem',
                            fontWeight: 500
                        }}>
                            {wsConnected ? <Wifi size={16} /> : <WifiOff size={16} />}
                            {wsConnected ? 'Live' : 'Offline'}
                        </div>
                        <button onClick={() => {
                            fetchData();
                            fetchEnhancedData();
                            fetchBudgetAlerts();
                        }} className="btn btn-secondary" disabled={loading}>
                            <RefreshCw size={16} className={loading ? 'spinning' : ''} />
                            Refresh
                        </button>
                    </div>
                </div>
            </div>

            {/* Budget Alerts */}
            {budgetAlerts.length > 0 && (
                <div className="alert alert-warning" style={{ marginBottom: '1rem' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem' }}>
                        <AlertTriangle size={18} />
                        <strong>Budget Alerts ({budgetAlerts.length})</strong>
                    </div>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
                        {budgetAlerts.slice(0, 3).map((alert, index) => (
                            <span key={index} style={{
                                padding: '0.25rem 0.75rem',
                                borderRadius: '20px',
                                fontSize: '0.75rem',
                                background: alert.alert_type === 'critical' ? 'rgba(239, 68, 68, 0.2)' : 'rgba(245, 158, 11, 0.2)',
                                color: alert.alert_type === 'critical' ? '#ef4444' : '#f59e0b'
                            }}>
                                {alert.message}
                            </span>
                        ))}
                        {budgetAlerts.length > 3 && (
                            <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                                +{budgetAlerts.length - 3} more
                            </span>
                        )}
                    </div>
                </div>
            )}

            {/* Enhanced Summary Cards */}
            <div className="metrics-grid">
                <div className="metric-card primary">
                    <div className="metric-icon"><Wallet size={24} /></div>
                    <div className="metric-value">
                        ₹{enhancedFundData ? (enhancedFundData.total_allocated / 100000).toFixed(2) : (stats.total_allocated / 100000).toFixed(2)}L
                    </div>
                    <div className="metric-label">Total Allocated</div>
                    {enhancedFundData && (
                        <div className="metric-change">
                            {enhancedFundData.utilization_percentage.toFixed(1)}% utilized
                        </div>
                    )}
                </div>
                <div className="metric-card success">
                    <div className="metric-icon"><CheckCircle size={24} /></div>
                    <div className="metric-value">
                        ₹{enhancedFundData ? (enhancedFundData.total_spent / 100000).toFixed(2) : (stats.total_released / 100000).toFixed(2)}L
                    </div>
                    <div className="metric-label">Total Spent</div>
                    {enhancedFundData && enhancedFundData.efficiency_score && (
                        <div className="metric-change positive">
                            Efficiency: {enhancedFundData.efficiency_score}/100
                        </div>
                    )}
                </div>
                <div className="metric-card warning">
                    <div className="metric-icon"><Clock size={24} /></div>
                    <div className="metric-value">
                        {disbursementAnalytics ? disbursementAnalytics.total_disbursements : stats.in_escrow_count}
                    </div>
                    <div className="metric-label">
                        {disbursementAnalytics ? 'Total Disbursements' : 'In Escrow'}
                    </div>
                    {disbursementAnalytics && (
                        <div className="metric-change">
                            Avg: ₹{disbursementAnalytics.average_disbursement_amount.toLocaleString()}
                        </div>
                    )}
                </div>
                <div className="metric-card">
                    <div className="metric-icon" style={{ background: 'rgba(139, 92, 246, 0.2)', color: '#8b5cf6' }}><Shield size={24} /></div>
                    <div className="metric-value">
                        {enhancedFundData && enhancedFundData.governance_rating ?
                            `${enhancedFundData.governance_rating}/100` :
                            `${stats.verification_rate}%`
                        }
                    </div>
                    <div className="metric-label">
                        {enhancedFundData && enhancedFundData.governance_rating ? 'Governance Score' : 'Blockchain Verified'}
                    </div>
                    {enhancedFundData && (
                        <div className="metric-change">
                            Status: {enhancedFundData.budget_health_status}
                        </div>
                    )}
                </div>
            </div>

            {/* Fund Table */}
            <div className="card">
                <div className="card-header">
                    <h3 className="card-title">Fund Requests & Disbursement</h3>
                </div>
                <table className="data-table">
                    <thead>
                        <tr>
                            <th>Fund Ref</th>
                            <th>Issue ID</th>
                            <th>Amount (₹)</th>
                            <th>Contractor</th>
                            <th>Status</th>
                            <th>Action / Proof</th>
                        </tr>
                    </thead>
                    <tbody>
                        {funds.length > 0 ? funds.map((fund) => (
                            <tr key={fund.id}>
                                <td style={{ fontFamily: 'monospace' }}>{fund.fund_reference}</td>
                                <td style={{ fontFamily: 'monospace' }}>{fund.issue_tracking_id}</td>
                                <td>
                                    {approvingId === fund.id ? (
                                        <input
                                            type="number"
                                            className="form-control"
                                            value={newAmount}
                                            onChange={(e) => setNewAmount(e.target.value)}
                                            style={{ width: '120px', padding: '4px' }}
                                        />
                                    ) : (
                                        <span style={{ fontWeight: 600 }}>₹{fund.approved_amount?.toLocaleString() || fund.estimated_amount?.toLocaleString()}</span>
                                    )}
                                </td>
                                <td>{fund.contractor_name || 'Calculating...'}</td>
                                <td>
                                    <span style={{
                                        display: 'inline-flex',
                                        alignItems: 'center',
                                        gap: '0.25rem',
                                        padding: '0.25rem 0.75rem',
                                        borderRadius: '20px',
                                        fontSize: '0.75rem',
                                        fontWeight: 500,
                                        background: `${statusColors[fund.status] || '#64748b'}20`,
                                        color: statusColors[fund.status] || '#64748b'
                                    }}>
                                        {fund.status === 'released' && <CheckCircle size={12} />}
                                        {fund.status === 'audit_pending' && <FileText size={12} />}
                                        {fund.status.charAt(0).toUpperCase() + fund.status.replace('_', ' ').slice(1)}
                                    </span>
                                </td>
                                <td>
                                    <button
                                        onClick={() => setSelectedFund(fund)}
                                        className="btn btn-secondary"
                                        style={{
                                            padding: '4px 12px',
                                            fontSize: '12px',
                                            display: 'flex',
                                            alignItems: 'center',
                                            gap: '4px'
                                        }}
                                    >
                                        <FileText size={12} /> View Details
                                    </button>
                                </td>
                            </tr>
                        )) : (
                            <tr>
                                <td colSpan={6} style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-secondary)' }}>
                                    {loading ? 'Fetching records...' : 'No fund requests found'}
                                </td>
                            </tr>
                        )}
                    </tbody>
                </table>
            </div>

            <div className="ai-insight" style={{ marginTop: '1.5rem' }}>
                <div className="ai-insight-header">
                    <Shield size={18} />
                    Enhanced Budget Management
                </div>
                <p>Real-time budget monitoring with AI-powered insights, threshold warnings, and automated disbursement tracking. WebSocket connection provides live updates for immediate response to budget changes.</p>
                {enhancedFundData && enhancedFundData.ai_predictions && (
                    <div style={{ marginTop: '0.5rem', fontSize: '0.875rem', color: 'var(--text-secondary)' }}>
                        AI Predictions: Next month spending forecast available
                    </div>
                )}
            </div>

            {/* Live Updates Panel */}
            {liveUpdates.length > 0 && (
                <div className="card" style={{ marginTop: '1.5rem' }}>
                    <div className="card-header">
                        <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                            <span style={{
                                width: 8,
                                height: 8,
                                borderRadius: '50%',
                                background: '#22c55e',
                                animation: 'pulse 2s infinite'
                            }} />
                            Live Budget Updates
                        </h3>
                        <button
                            className="btn btn-secondary"
                            onClick={() => setLiveUpdates([])}
                            style={{ fontSize: '0.75rem', padding: '0.25rem 0.5rem' }}
                        >
                            Clear
                        </button>
                    </div>
                    <div style={{ maxHeight: 200, overflowY: 'auto' }}>
                        {liveUpdates.map((update, index) => (
                            <div
                                key={index}
                                style={{
                                    padding: '0.75rem 1rem',
                                    borderBottom: '1px solid var(--border-color)',
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: '0.75rem',
                                    animation: index === 0 ? 'slideIn 0.3s ease' : 'none'
                                }}
                            >
                                <div style={{
                                    width: 8,
                                    height: 8,
                                    borderRadius: '50%',
                                    background: update.type === 'alert' ? '#ef4444'
                                        : update.type === 'budget' ? '#8b5cf6'
                                            : update.type === 'disbursement' ? '#3b82f6'
                                                : update.type === 'ai' ? '#f59e0b'
                                                    : '#22c55e',
                                    flexShrink: 0
                                }} />
                                <div style={{ flex: 1 }}>
                                    <div style={{ fontSize: '0.875rem' }}>{update.message}</div>
                                </div>
                                <div style={{
                                    fontSize: '0.75rem',
                                    color: 'var(--text-secondary)',
                                    flexShrink: 0
                                }}>
                                    {update.time}
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* Fund Details Modal */}
            {selectedFund && (
                <div style={{
                    position: 'fixed',
                    top: 0,
                    left: 0,
                    right: 0,
                    bottom: 0,
                    background: 'rgba(15, 23, 42, 0.6)',
                    backdropFilter: 'blur(4px)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    zIndex: 50
                }} onClick={() => setSelectedFund(null)}>
                    <div style={{
                        background: 'white',
                        borderRadius: '16px',
                        width: '90%',
                        maxWidth: '600px',
                        maxHeight: '90vh',
                        overflow: 'hidden',
                        display: 'flex',
                        flexDirection: 'column',
                        boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.25)'
                    }} onClick={e => e.stopPropagation()}>

                        {/* Header */}
                        <div style={{
                            padding: '1.5rem',
                            borderBottom: '1px solid #e2e8f0',
                            display: 'flex',
                            justifyContent: 'space-between',
                            alignItems: 'center',
                            background: '#f8fafc'
                        }}>
                            <div>
                                <h2 style={{ fontSize: '1.25rem', fontWeight: 700, margin: 0, color: '#0f172a' }}>
                                    Fund Request Details
                                </h2>
                                <p style={{ margin: '0.25rem 0 0', fontSize: '0.875rem', color: '#64748b', fontFamily: 'monospace' }}>
                                    REF: {selectedFund.fund_reference}
                                </p>
                            </div>
                            <button
                                onClick={() => setSelectedFund(null)}
                                style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#64748b' }}
                            >
                                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                                    <line x1="18" y1="6" x2="6" y2="18"></line>
                                    <line x1="6" y1="6" x2="18" y2="18"></line>
                                </svg>
                            </button>
                        </div>

                        {/* Content */}
                        <div style={{ padding: '1.5rem', overflowY: 'auto' }}>

                            {/* Status Badge */}
                            <div style={{ marginBottom: '1.5rem', display: 'flex', alignItems: 'center', gap: '1rem' }}>
                                <span style={{
                                    display: 'inline-flex',
                                    alignItems: 'center',
                                    gap: '0.375rem',
                                    padding: '0.375rem 1rem',
                                    borderRadius: '9999px',
                                    fontSize: '0.875rem',
                                    fontWeight: 600,
                                    background: `${statusColors[selectedFund.status] || '#64748b'}20`,
                                    color: statusColors[selectedFund.status] || '#64748b'
                                }}>
                                    {selectedFund.status === 'released' && <CheckCircle size={14} />}
                                    {selectedFund.status.replace('_', ' ').toUpperCase()}
                                </span>
                                <span style={{ fontSize: '0.875rem', color: '#64748b' }}>
                                    Issued: {new Date(selectedFund.created_at).toLocaleDateString()}
                                </span>
                            </div>

                            {/* Bill Details */}
                            <div style={{ background: '#f8fafc', borderRadius: '12px', padding: '1.25rem', marginBottom: '1.5rem', border: '1px solid #e2e8f0' }}>
                                <h3 style={{ fontSize: '0.875rem', fontWeight: 700, color: '#475569', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '1rem' }}>
                                    Uploaded Bill Extraction (AI Verified)
                                </h3>

                                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1rem' }}>
                                    <div>
                                        <div style={{ fontSize: '0.75rem', color: '#64748b', marginBottom: '0.25rem' }}>Contractor Name</div>
                                        <div style={{ fontWeight: 600, color: '#0f172a' }}>{selectedFund.contractor_name || 'Unknown'}</div>
                                    </div>
                                    <div>
                                        <div style={{ fontSize: '0.75rem', color: '#64748b', marginBottom: '0.25rem' }}>GST Number</div>
                                        <div style={{ fontWeight: 600, fontFamily: 'monospace', color: '#0f172a' }}>{selectedFund.gst_number || 'N/A'}</div>
                                    </div>
                                    <div>
                                        <div style={{ fontSize: '0.75rem', color: '#64748b', marginBottom: '0.25rem' }}>Bill Date</div>
                                        <div style={{ fontWeight: 600, color: '#0f172a' }}>
                                            {selectedFund.bill_date ? new Date(selectedFund.bill_date).toLocaleDateString() : 'N/A'}
                                        </div>
                                    </div>
                                    <div>
                                        <div style={{ fontSize: '0.75rem', color: '#64748b', marginBottom: '0.25rem' }}>Issue Type</div>
                                        <div style={{ fontWeight: 600, color: '#0f172a', textTransform: 'capitalize' }}>
                                            {(selectedFund.bill_issue_type || 'N/A').replace('_', ' ')}
                                        </div>
                                    </div>
                                </div>

                                <div style={{
                                    padding: '0.75rem',
                                    background: 'rgba(59, 130, 246, 0.05)',
                                    borderRadius: '8px',
                                    border: '1px dashed rgba(59, 130, 246, 0.3)',
                                    marginBottom: '1rem',
                                    color: '#1e40af',
                                    fontSize: '0.8rem',
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: '0.5rem'
                                }}>
                                    <Shield size={14} />
                                    <span>Note: This amount is subtracted from the allocated budget of <strong>PWD (Public Works Department)</strong>.</span>
                                </div>

                                <div style={{ borderTop: '1px solid #cbd5e1', paddingTop: '1rem', marginTop: '0.5rem' }}>
                                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
                                        <span style={{ color: '#64748b' }}>Tax Amount (GST)</span>
                                        <span style={{ fontWeight: 600 }}>₹{selectedFund.bill_tax_amount?.toLocaleString() || '0.00'}</span>
                                    </div>
                                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                        <span style={{ color: '#0f172a', fontWeight: 600 }}>Total Amount</span>
                                        <span style={{ fontSize: '1.25rem', fontWeight: 700, color: '#3b82f6' }}>
                                            ₹{selectedFund.bill_total_amount?.toLocaleString() || selectedFund.estimated_amount?.toLocaleString()}
                                        </span>
                                    </div>
                                </div>
                            </div>

                            {/* Line Items Table */}
                            {selectedFund.bill_items && selectedFund.bill_items.length > 0 && (
                                <div style={{ marginBottom: '1.5rem' }}>
                                    <h3 style={{ fontSize: '0.875rem', fontWeight: 700, color: '#475569', marginBottom: '0.75rem' }}>
                                        Itemized Breakdown
                                    </h3>
                                    <table style={{ width: '100%', fontSize: '0.875rem', borderCollapse: 'collapse' }}>
                                        <thead>
                                            <tr style={{ borderBottom: '2px solid #e2e8f0', textAlign: 'left' }}>
                                                <th style={{ padding: '0.5rem', color: '#64748b' }}>Description</th>
                                                <th style={{ padding: '0.5rem', color: '#64748b', textAlign: 'right' }}>Qty</th>
                                                <th style={{ padding: '0.5rem', color: '#64748b', textAlign: 'right' }}>Rate</th>
                                                <th style={{ padding: '0.5rem', color: '#64748b', textAlign: 'right' }}>Amount</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            {selectedFund.bill_items.map((item, idx) => (
                                                <tr key={idx} style={{ borderBottom: '1px solid #f1f5f9' }}>
                                                    <td style={{ padding: '0.5rem', color: '#334155' }}>{item.description}</td>
                                                    <td style={{ padding: '0.5rem', textAlign: 'right', fontFamily: 'monospace' }}>{item.quantity}</td>
                                                    <td style={{ padding: '0.5rem', textAlign: 'right', fontFamily: 'monospace' }}>₹{item.rate}</td>
                                                    <td style={{ padding: '0.5rem', textAlign: 'right', fontWeight: 600 }}>₹{item.amount}</td>
                                                </tr>
                                            ))}
                                        </tbody>
                                    </table>
                                </div>
                            )}

                            {/* Proof Links */}
                            <div style={{ display: 'flex', gap: '1rem', marginTop: '1rem' }}>
                                {selectedFund.bill_image_url && (
                                    <a href={`http://localhost:8000${selectedFund.bill_image_url}`}
                                        target="_blank"
                                        rel="noreferrer"
                                        className="btn btn-secondary"
                                        style={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '0.5rem' }}
                                    >
                                        <FileText size={16} /> View Original Bill
                                    </a>
                                )}
                                {selectedFund.release_tx_hash && (
                                    <a href={`https://sepolia.etherscan.io/tx/${selectedFund.release_tx_hash}`}
                                        target="_blank"
                                        rel="noreferrer"
                                        className="btn btn-primary"
                                        style={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '0.5rem' }}
                                    >
                                        <ExternalLink size={16} /> Blockchain Proof
                                    </a>
                                )}
                            </div>

                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}

export default FundTracking;
