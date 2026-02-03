import React, { useState, useEffect } from 'react';
import { View, Text, ScrollView, StyleSheet, TouchableOpacity, ActivityIndicator, RefreshControl } from 'react-native';
import api from '../services/api';

const statusConfig = {
    reported: { label: 'Reported', color: '#f59e0b', bg: 'rgba(245, 158, 11, 0.2)' },
    verified: { label: 'Verified', color: '#8b5cf6', bg: 'rgba(139, 92, 246, 0.2)' },
    assigned: { label: 'Assigned', color: '#3b82f6', bg: 'rgba(59, 130, 246, 0.2)' },
    in_progress: { label: 'In Progress', color: '#f59e0b', bg: 'rgba(245, 158, 11, 0.2)' },
    resolved: { label: 'Resolved', color: '#22c55e', bg: 'rgba(34, 197, 94, 0.2)' },
    // Fallback
    pending: { label: 'Pending', color: '#94a3b8', bg: 'rgba(148, 163, 184, 0.2)' }
};

export default function MyReports({ navigation }) {
    const [reports, setReports] = useState([]);
    const [loading, setLoading] = useState(true);
    const [refreshing, setRefreshing] = useState(false);

    const fetchReports = async () => {
        try {
            const data = await api.getMyReports();
            setReports(Array.isArray(data) ? data : (data.items || []));
        } catch (error) {
            console.error(error);
        } finally {
            setLoading(false);
            setRefreshing(false);
        }
    };

    useEffect(() => {
        fetchReports();
    }, []);

    const onRefresh = () => {
        setRefreshing(true);
        fetchReports();
    };

    if (loading && !refreshing) {
        return (
            <View style={[styles.container, styles.center]}>
                <ActivityIndicator size="large" color="#3b82f6" />
            </View>
        );
    }

    return (
        <ScrollView
            style={styles.container}
            refreshControl={
                <RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor="#fff" />
            }
        >
            {/* Stats */}
            <View style={styles.statsRow}>
                <View style={styles.statCard}>
                    <Text style={styles.statNumber}>{reports.length}</Text>
                    <Text style={styles.statLabel}>Total Reports</Text>
                </View>
                <View style={styles.statCard}>
                    <Text style={[styles.statNumber, { color: '#22c55e' }]}>
                        {reports.filter(r => r.status === 'resolved').length}
                    </Text>
                    <Text style={styles.statLabel}>Resolved</Text>
                </View>
                <View style={styles.statCard}>
                    <Text style={[styles.statNumber, { color: '#f59e0b' }]}>
                        {reports.filter(r => r.status !== 'resolved').length}
                    </Text>
                    <Text style={styles.statLabel}>Pending</Text>
                </View>
            </View>

            {/* Reports List */}
            <View style={styles.section}>
                <Text style={styles.sectionTitle}>Your Reports</Text>
                {reports.length === 0 ? (
                    <Text style={styles.emptyText}>No reports yet.</Text>
                ) : (
                    reports.map((report) => {
                        const status = statusConfig[report.status] || statusConfig['pending'];
                        return (
                            <TouchableOpacity
                                key={report.id || report.tracking_id}
                                style={styles.reportCard}
                                onPress={() => console.log('Report:', report)}
                            >
                                <View style={styles.reportHeader}>
                                    <Text style={styles.reportType}>{report.title || report.issue_type}</Text>
                                    <View style={[styles.statusBadge, { backgroundColor: status.bg }]}>
                                        <Text style={[styles.statusText, { color: status.color }]}>
                                            {status.label}
                                        </Text>
                                    </View>
                                </View>
                                <Text style={styles.reportId}>{report.tracking_id || report.id}</Text>
                                <View style={styles.reportFooter}>
                                    <Text style={styles.reportDate}>📅 {new Date(report.created_at).toLocaleDateString()}</Text>
                                    <View style={styles.riskScore}>
                                        <Text style={styles.riskLabel}>Priority: </Text>
                                        <Text style={[styles.riskValue, {
                                            color: report.priority === 'high' ? '#ef4444' :
                                                report.priority === 'medium' ? '#f59e0b' : '#22c55e'
                                        }]}>
                                            {report.priority || 'N/A'}
                                        </Text>
                                    </View>
                                </View>

                                {/* Progress Bar - Simple visualization based on status for now */}
                                <View style={styles.progressContainer}>
                                    <View style={styles.progressTrack}>
                                        <View style={[styles.progressFill, {
                                            width: report.status === 'resolved' ? '100%' :
                                                report.status === 'in_progress' ? '75%' : '25%',
                                            backgroundColor: status.color
                                        }]} />
                                    </View>
                                </View>
                            </TouchableOpacity>
                        );
                    })
                )}
            </View>

            {/* Trust Score */}
            <View style={styles.trustCard}>
                <Text style={styles.trustIcon}>⭐</Text>
                <View style={{ flex: 1 }}>
                    <Text style={styles.trustTitle}>Your Trust Score</Text>
                    <Text style={styles.trustScore}>85/100</Text>
                    <Text style={styles.trustText}>
                        High trust score! Your reports are prioritized.
                    </Text>
                </View>
            </View>
        </ScrollView>
    );
}

const styles = StyleSheet.create({
    container: {
        flex: 1,
        backgroundColor: '#0f172a',
    },
    statsRow: {
        flexDirection: 'row',
        padding: 16,
        gap: 12,
    },
    statCard: {
        flex: 1,
        backgroundColor: '#1e293b',
        padding: 16,
        borderRadius: 12,
        alignItems: 'center',
    },
    statNumber: {
        fontSize: 24,
        fontWeight: 'bold',
        color: '#f8fafc',
    },
    statLabel: {
        fontSize: 11,
        color: '#94a3b8',
        marginTop: 4,
    },
    section: {
        padding: 16,
    },
    sectionTitle: {
        fontSize: 18,
        fontWeight: '600',
        color: '#f8fafc',
        marginBottom: 12,
    },
    reportCard: {
        backgroundColor: '#1e293b',
        padding: 16,
        borderRadius: 12,
        marginBottom: 12,
        borderWidth: 1,
        borderColor: '#334155',
    },
    reportHeader: {
        flexDirection: 'row',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: 8,
    },
    reportType: {
        fontSize: 16,
        fontWeight: '600',
        color: '#f8fafc',
    },
    statusBadge: {
        paddingHorizontal: 10,
        paddingVertical: 4,
        borderRadius: 12,
    },
    statusText: {
        fontSize: 11,
        fontWeight: '600',
    },
    reportId: {
        fontSize: 12,
        color: '#64748b',
        fontFamily: 'monospace',
        marginBottom: 8,
    },
    reportFooter: {
        flexDirection: 'row',
        justifyContent: 'space-between',
        marginBottom: 12,
    },
    reportDate: {
        fontSize: 12,
        color: '#94a3b8',
    },
    riskScore: {
        flexDirection: 'row',
    },
    riskLabel: {
        fontSize: 12,
        color: '#94a3b8',
    },
    riskValue: {
        fontSize: 12,
        fontWeight: '600',
    },
    progressContainer: {
        marginTop: 4,
    },
    progressTrack: {
        height: 4,
        backgroundColor: '#334155',
        borderRadius: 2,
    },
    progressFill: {
        height: '100%',
        borderRadius: 2,
    },
    trustCard: {
        flexDirection: 'row',
        backgroundColor: 'rgba(245, 158, 11, 0.1)',
        margin: 16,
        padding: 16,
        borderRadius: 12,
        gap: 12,
        borderWidth: 1,
        borderColor: 'rgba(245, 158, 11, 0.3)',
    },
    trustIcon: {
        fontSize: 32,
    },
    trustTitle: {
        fontSize: 14,
        color: '#94a3b8',
    },
    trustScore: {
        fontSize: 24,
        fontWeight: 'bold',
        color: '#f59e0b',
    },
    trustText: {
        fontSize: 12,
        color: '#94a3b8',
        marginTop: 4,
    },
    center: {
        justifyContent: 'center',
        alignItems: 'center',
    },
    emptyText: {
        color: '#64748b',
        fontSize: 14,
        textAlign: 'center',
        marginTop: 20,
    },
});
