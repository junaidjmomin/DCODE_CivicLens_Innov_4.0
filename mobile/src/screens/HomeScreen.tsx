import React from 'react';
import {
    View,
    Text,
    ScrollView,
    StyleSheet,
    TouchableOpacity,
    RefreshControl
} from 'react-native';

const recentIssues = [
    { id: 'CL-2024-001', type: 'Pothole', status: 'In Progress', priority: 'high', ward: 'Ward 15' },
    { id: 'CL-2024-002', type: 'Garbage', status: 'Assigned', priority: 'medium', ward: 'Ward 08' },
    { id: 'CL-2024-003', type: 'Streetlight', status: 'Resolved', priority: 'low', ward: 'Ward 23' },
];

const priorityColors = {
    critical: '#ef4444',
    high: '#f59e0b',
    medium: '#3b82f6',
    low: '#22c55e'
};

export default function HomeScreen({ navigation }) {
    const [refreshing, setRefreshing] = React.useState(false);

    const onRefresh = React.useCallback(() => {
        setRefreshing(true);
        setTimeout(() => setRefreshing(false), 1000);
    }, []);

    return (
        <ScrollView
            style={styles.container}
            refreshControl={
                <RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor="#3b82f6" />
            }
        >
            {/* Welcome Banner */}
            <View style={styles.welcomeBanner}>
                <Text style={styles.welcomeText}>Welcome back, Citizen! 👋</Text>
                <Text style={styles.subText}>Help make your city better</Text>
            </View>

            {/* Quick Stats */}
            <View style={styles.statsRow}>
                <View style={[styles.statCard, { borderLeftColor: '#3b82f6' }]}>
                    <Text style={styles.statNumber}>1,247</Text>
                    <Text style={styles.statLabel}>Active Issues</Text>
                </View>
                <View style={[styles.statCard, { borderLeftColor: '#22c55e' }]}>
                    <Text style={styles.statNumber}>892</Text>
                    <Text style={styles.statLabel}>Resolved</Text>
                </View>
            </View>

            {/* Report Button */}
            <TouchableOpacity
                style={styles.reportButton}
                onPress={() => navigation.navigate('Report')}
            >
                <Text style={styles.reportButtonIcon}>📸</Text>
                <View>
                    <Text style={styles.reportButtonText}>Report an Issue</Text>
                    <Text style={styles.reportButtonSubtext}>Tap to capture and report</Text>
                </View>
            </TouchableOpacity>

            {/* Recent Issues */}
            <View style={styles.section}>
                <Text style={styles.sectionTitle}>Recent in Your Area</Text>
                {recentIssues.map((issue) => (
                    <TouchableOpacity
                        key={issue.id}
                        style={styles.issueCard}
                        onPress={() => console.log('Issue:', issue)}
                    >
                        <View style={styles.issueHeader}>
                            <Text style={styles.issueType}>{issue.type}</Text>
                            <View style={[styles.priorityBadge, { backgroundColor: priorityColors[issue.priority] + '30' }]}>
                                <Text style={[styles.priorityText, { color: priorityColors[issue.priority] }]}>
                                    {issue.priority.toUpperCase()}
                                </Text>
                            </View>
                        </View>
                        <Text style={styles.issueId}>{issue.id}</Text>
                        <View style={styles.issueFooter}>
                            <Text style={styles.issueWard}>📍 {issue.ward}</Text>
                            <Text style={styles.issueStatus}>{issue.status}</Text>
                        </View>
                    </TouchableOpacity>
                ))}
            </View>

            {/* AI Insight */}
            <View style={styles.aiInsight}>
                <Text style={styles.aiIcon}>✨</Text>
                <View style={{ flex: 1 }}>
                    <Text style={styles.aiTitle}>AI Insight</Text>
                    <Text style={styles.aiText}>
                        Your area has 12% fewer issues this month compared to last month. Keep reporting!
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
    welcomeBanner: {
        padding: 20,
        backgroundColor: '#1e293b',
        borderBottomWidth: 1,
        borderBottomColor: '#334155',
    },
    welcomeText: {
        fontSize: 24,
        fontWeight: 'bold',
        color: '#f8fafc',
    },
    subText: {
        fontSize: 14,
        color: '#94a3b8',
        marginTop: 4,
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
        borderLeftWidth: 4,
    },
    statNumber: {
        fontSize: 28,
        fontWeight: 'bold',
        color: '#f8fafc',
    },
    statLabel: {
        fontSize: 12,
        color: '#94a3b8',
        marginTop: 4,
    },
    reportButton: {
        flexDirection: 'row',
        alignItems: 'center',
        backgroundColor: '#3b82f6',
        margin: 16,
        padding: 20,
        borderRadius: 16,
        gap: 16,
    },
    reportButtonIcon: {
        fontSize: 32,
    },
    reportButtonText: {
        fontSize: 18,
        fontWeight: 'bold',
        color: '#fff',
    },
    reportButtonSubtext: {
        fontSize: 12,
        color: 'rgba(255,255,255,0.7)',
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
    issueCard: {
        backgroundColor: '#1e293b',
        padding: 16,
        borderRadius: 12,
        marginBottom: 12,
        borderWidth: 1,
        borderColor: '#334155',
    },
    issueHeader: {
        flexDirection: 'row',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: 8,
    },
    issueType: {
        fontSize: 16,
        fontWeight: '600',
        color: '#f8fafc',
    },
    priorityBadge: {
        paddingHorizontal: 8,
        paddingVertical: 4,
        borderRadius: 12,
    },
    priorityText: {
        fontSize: 10,
        fontWeight: '600',
    },
    issueId: {
        fontSize: 12,
        color: '#64748b',
        fontFamily: 'monospace',
        marginBottom: 8,
    },
    issueFooter: {
        flexDirection: 'row',
        justifyContent: 'space-between',
    },
    issueWard: {
        fontSize: 12,
        color: '#94a3b8',
    },
    issueStatus: {
        fontSize: 12,
        color: '#3b82f6',
        fontWeight: '500',
    },
    aiInsight: {
        flexDirection: 'row',
        backgroundColor: 'rgba(139, 92, 246, 0.1)',
        margin: 16,
        padding: 16,
        borderRadius: 12,
        borderWidth: 1,
        borderColor: 'rgba(139, 92, 246, 0.3)',
        gap: 12,
    },
    aiIcon: {
        fontSize: 24,
    },
    aiTitle: {
        fontSize: 14,
        fontWeight: '600',
        color: '#8b5cf6',
        marginBottom: 4,
    },
    aiText: {
        fontSize: 13,
        color: '#94a3b8',
        lineHeight: 18,
    },
});
