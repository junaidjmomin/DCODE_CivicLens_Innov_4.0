import { useState, useEffect } from 'react';
import { FileText, Download, Calendar, Sparkles, FileCheck, RefreshCw } from 'lucide-react';
import api from '../services/api';

function Reports() {
    const [reports, setReports] = useState([]);
    const [loading, setLoading] = useState(true);

    const fetchReports = async () => {
        setLoading(true);
        try {
            // In a real app, there might be a dedicated reports endpoint.
            // For now, we'll derive some "reports" from recent activity.
            const issues = await api.getIssues({ limit: 5 });

            const generatedReports = [
                { id: 'R-001', name: 'Weekly System Audit', type: 'audit', date: new Date().toISOString().split('T')[0], format: 'PDF' },
                { id: 'R-002', name: 'AI Risk Analysis - Ward Highlights', type: 'ai', date: new Date().toISOString().split('T')[0], format: 'PDF' },
                ...issues.map((issue, idx) => ({
                    id: `ISS-${idx}`,
                    name: `Incident Report: ${issue.tracking_id}`,
                    type: 'auto',
                    date: issue.created_at.split('T')[0],
                    format: 'PDF'
                }))
            ];

            setReports(generatedReports);
        } catch (err) {
            console.error('Failed to fetch reports:', err);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchReports();
    }, []);

    return (
        <div>
            <div className="page-header">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div>
                        <h1>Reports</h1>
                        <p>AI-generated reports, audits, and compliance documentation</p>
                    </div>
                    <button onClick={fetchReports} className="btn btn-secondary" disabled={loading}>
                        <RefreshCw size={16} className={loading ? 'spinning' : ''} />
                        Refresh
                    </button>
                </div>
            </div>

            {/* Quick Actions */}
            <div className="metrics-grid" style={{ marginBottom: '1.5rem' }}>
                <div className="card" style={{ cursor: 'pointer', transition: 'transform 0.2s' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                        <div style={{ width: 48, height: 48, borderRadius: 12, background: 'rgba(139, 92, 246, 0.2)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                            <Sparkles size={24} color="#8b5cf6" />
                        </div>
                        <div>
                            <h3 style={{ margin: 0 }}>Generate AI Report</h3>
                            <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '0.875rem' }}>Custom analysis with insights</p>
                        </div>
                    </div>
                </div>

                <div className="card" style={{ cursor: 'pointer', transition: 'transform 0.2s' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                        <div style={{ width: 48, height: 48, borderRadius: 12, background: 'rgba(59, 130, 246, 0.2)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                            <FileCheck size={24} color="#3b82f6" />
                        </div>
                        <div>
                            <h3 style={{ margin: 0 }}>RTI Response</h3>
                            <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '0.875rem' }}>Auto-generate RTI docs</p>
                        </div>
                    </div>
                </div>

                <div className="card" style={{ cursor: 'pointer', transition: 'transform 0.2s' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                        <div style={{ width: 48, height: 48, borderRadius: 12, background: 'rgba(34, 197, 94, 0.2)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                            <Calendar size={24} color="#22c55e" />
                        </div>
                        <div>
                            <h3 style={{ margin: 0 }}>Schedule Report</h3>
                            <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '0.875rem' }}>Automated delivery</p>
                        </div>
                    </div>
                </div>
            </div>

            {/* Reports List */}
            <div className="card">
                <div className="card-header">
                    <h3 className="card-title">Generated Documentation</h3>
                </div>
                <table className="data-table">
                    <thead>
                        <tr>
                            <th>Report Name</th>
                            <th>Type</th>
                            <th>Generated</th>
                            <th>Format</th>
                            <th>Action</th>
                        </tr>
                    </thead>
                    <tbody>
                        {reports.length > 0 ? reports.map((report) => (
                            <tr key={report.id}>
                                <td style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                                    <FileText size={18} color="var(--text-muted)" />
                                    {report.name}
                                </td>
                                <td>
                                    <span className={`badge ${report.type === 'ai' ? 'medium' : report.type === 'audit' ? 'high' : 'low'}`}>
                                        {report.type === 'ai' && <Sparkles size={12} style={{ marginRight: '0.25rem' }} />}
                                        {report.type.toUpperCase()}
                                    </span>
                                </td>
                                <td style={{ color: 'var(--text-secondary)' }}>{report.date}</td>
                                <td>{report.format}</td>
                                <td>
                                    <button className="btn btn-secondary" style={{ padding: '0.5rem 1rem' }}>
                                        <Download size={14} /> Download
                                    </button>
                                </td>
                            </tr>
                        )) : (
                            <tr>
                                <td colSpan={5} style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-secondary)' }}>
                                    {loading ? 'Scanning archives...' : 'No reports generated yet'}
                                </td>
                            </tr>
                        )}
                    </tbody>
                </table>
            </div>
        </div>
    );
}

export default Reports;
