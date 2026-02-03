import React, { useState } from 'react';
import {
    View,
    Text,
    StyleSheet,
    TouchableOpacity,
    TextInput,
    ScrollView,
    Image,
    Alert,
    ActivityIndicator
} from 'react-native';
import * as ImagePicker from 'expo-image-picker';
import * as Location from 'expo-location';
import api from '../services/api';

const issueTypes = [
    { id: 'pothole', label: 'Pothole', icon: '🕳️' },
    { id: 'open_manhole', label: 'Open Manhole', icon: '⚠️' },
    { id: 'garbage_overflow', label: 'Garbage', icon: '🗑️' },
    { id: 'broken_streetlight', label: 'Streetlight', icon: '💡' },
    { id: 'drainage_block', label: 'Drainage', icon: '🌊' },
    { id: 'water_leakage', label: 'Water Leak', icon: '💧' },
];

interface LocationCoords {
    latitude: number;
    longitude: number;
}

export default function ReportIssue({ navigation }: { navigation: any }) {
    const [image, setImage] = useState<string | null>(null);
    const [imageFile, setImageFile] = useState<any>(null);
    const [location, setLocation] = useState<LocationCoords | null>(null);
    const [selectedType, setSelectedType] = useState<string | null>(null);
    const [title, setTitle] = useState('');
    const [description, setDescription] = useState('');
    const [loading, setLoading] = useState(false);

    const pickImage = async () => {
        const { status } = await ImagePicker.requestCameraPermissionsAsync();
        if (status !== 'granted') {
            Alert.alert('Permission needed', 'Camera permission is required to capture issues');
            return;
        }

        const result = await ImagePicker.launchCameraAsync({
            mediaTypes: ImagePicker.MediaTypeOptions.Images,
            allowsEditing: true,
            aspect: [4, 3],
            quality: 0.8,
        });

        if (!result.canceled) {
            setImage(result.assets[0].uri);
            setImageFile(result.assets[0]);
            getLocation();
        }
    };

    const getLocation = async () => {
        const { status } = await Location.requestForegroundPermissionsAsync();
        if (status !== 'granted') {
            Alert.alert('Permission needed', 'Location permission is required for geo-tagging');
            return;
        }

        const loc = await Location.getCurrentPositionAsync({});
        setLocation({
            latitude: loc.coords.latitude,
            longitude: loc.coords.longitude
        });
    };

    const submitReport = async () => {
        if (!image || !selectedType || !title) {
            Alert.alert('Missing Information', 'Please capture an image, select issue type, and add a title');
            return;
        }

        if (!location) {
            Alert.alert('Location Required', 'Please enable location services for geo-tagging');
            return;
        }

        setLoading(true);

        try {
            // Create FormData for multipart upload
            const formData = new FormData();
            formData.append('title', title);
            formData.append('latitude', location.latitude.toString());
            formData.append('longitude', location.longitude.toString());
            formData.append('issue_type', selectedType);

            if (description) {
                formData.append('description', description);
            }

            // Append image
            if (imageFile) {
                const filename = imageFile.uri.split('/').pop() || 'image.jpg';
                const match = /\.(\w+)$/.exec(filename);
                const type = match ? `image/${match[1]}` : 'image/jpeg';

                formData.append('images', {
                    uri: imageFile.uri,
                    name: filename,
                    type,
                } as any);
            }

            const response = await api.createIssue(formData);

            Alert.alert(
                'Report Submitted! 🎉',
                `Your issue has been reported and is being analyzed by AI.\n\nTracking ID: ${response.tracking_id}\n\n${response.blockchain_tx_create ? 'Recorded on Sepolia blockchain for transparency.' : ''}`,
                [{ text: 'OK', onPress: () => navigation.navigate('Home') }]
            );
        } catch (error: any) {
            Alert.alert(
                'Submission Failed',
                error.message || 'Unable to submit report. Please try again.'
            );
        } finally {
            setLoading(false);
        }
    };

    return (
        <ScrollView style={styles.container}>
            {/* Camera Section */}
            <TouchableOpacity style={styles.cameraSection} onPress={pickImage}>
                {image ? (
                    <Image source={{ uri: image }} style={styles.capturedImage} />
                ) : (
                    <View style={styles.cameraPlaceholder}>
                        <Text style={styles.cameraIcon}>📸</Text>
                        <Text style={styles.cameraText}>Tap to capture issue</Text>
                        <Text style={styles.cameraSubtext}>Take a clear photo of the issue</Text>
                    </View>
                )}
            </TouchableOpacity>

            {/* Location Info */}
            {location && (
                <View style={styles.locationBar}>
                    <Text style={styles.locationIcon}>📍</Text>
                    <Text style={styles.locationText}>
                        GPS captured: {location.latitude.toFixed(6)}, {location.longitude.toFixed(6)}
                    </Text>
                </View>
            )}

            {/* Issue Type Selection */}
            <View style={styles.section}>
                <Text style={styles.sectionTitle}>Issue Type *</Text>
                <View style={styles.typeGrid}>
                    {issueTypes.map((type) => (
                        <TouchableOpacity
                            key={type.id}
                            style={[
                                styles.typeCard,
                                selectedType === type.id && styles.typeCardSelected
                            ]}
                            onPress={() => setSelectedType(type.id)}
                        >
                            <Text style={styles.typeIcon}>{type.icon}</Text>
                            <Text style={[
                                styles.typeLabel,
                                selectedType === type.id && styles.typeLabelSelected
                            ]}>
                                {type.label}
                            </Text>
                        </TouchableOpacity>
                    ))}
                </View>
            </View>

            {/* Title */}
            <View style={styles.section}>
                <Text style={styles.sectionTitle}>Title *</Text>
                <TextInput
                    style={styles.input}
                    placeholder="Brief description of the issue"
                    placeholderTextColor="#64748b"
                    value={title}
                    onChangeText={setTitle}
                />
            </View>

            {/* Description */}
            <View style={styles.section}>
                <Text style={styles.sectionTitle}>Details (Optional)</Text>
                <TextInput
                    style={[styles.input, styles.textArea]}
                    placeholder="Add more details about the issue..."
                    placeholderTextColor="#64748b"
                    multiline
                    numberOfLines={4}
                    value={description}
                    onChangeText={setDescription}
                />
            </View>

            {/* Submit Button */}
            <TouchableOpacity
                style={[styles.submitButton, loading && styles.submitButtonDisabled]}
                onPress={submitReport}
                disabled={loading}
            >
                {loading ? (
                    <ActivityIndicator color="#fff" />
                ) : (
                    <Text style={styles.submitButtonText}>Submit Report</Text>
                )}
            </TouchableOpacity>

            {/* AI & Blockchain Note */}
            <View style={styles.aiNote}>
                <Text style={styles.aiNoteIcon}>✨</Text>
                <Text style={styles.aiNoteText}>
                    AI will analyze your image for severity and priority. Report will be recorded on Sepolia blockchain for transparency.
                </Text>
            </View>
        </ScrollView>
    );
}

const styles = StyleSheet.create({
    container: {
        flex: 1,
        backgroundColor: '#0f172a',
    },
    cameraSection: {
        height: 250,
        margin: 16,
        borderRadius: 16,
        overflow: 'hidden',
        backgroundColor: '#1e293b',
        borderWidth: 2,
        borderColor: '#334155',
        borderStyle: 'dashed',
    },
    cameraPlaceholder: {
        flex: 1,
        justifyContent: 'center',
        alignItems: 'center',
    },
    cameraIcon: {
        fontSize: 48,
        marginBottom: 12,
    },
    cameraText: {
        fontSize: 18,
        fontWeight: '600',
        color: '#f8fafc',
    },
    cameraSubtext: {
        fontSize: 14,
        color: '#64748b',
        marginTop: 4,
    },
    capturedImage: {
        width: '100%',
        height: '100%',
    },
    locationBar: {
        flexDirection: 'row',
        alignItems: 'center',
        backgroundColor: 'rgba(34, 197, 94, 0.1)',
        marginHorizontal: 16,
        padding: 12,
        borderRadius: 8,
        gap: 8,
    },
    locationIcon: {
        fontSize: 16,
    },
    locationText: {
        fontSize: 12,
        color: '#22c55e',
    },
    section: {
        padding: 16,
    },
    sectionTitle: {
        fontSize: 16,
        fontWeight: '600',
        color: '#f8fafc',
        marginBottom: 12,
    },
    typeGrid: {
        flexDirection: 'row',
        flexWrap: 'wrap',
        gap: 12,
    },
    typeCard: {
        width: '30%',
        backgroundColor: '#1e293b',
        padding: 16,
        borderRadius: 12,
        alignItems: 'center',
        borderWidth: 2,
        borderColor: '#334155',
    },
    typeCardSelected: {
        borderColor: '#3b82f6',
        backgroundColor: 'rgba(59, 130, 246, 0.1)',
    },
    typeIcon: {
        fontSize: 24,
        marginBottom: 8,
    },
    typeLabel: {
        fontSize: 11,
        color: '#94a3b8',
        textAlign: 'center',
    },
    typeLabelSelected: {
        color: '#3b82f6',
        fontWeight: '600',
    },
    input: {
        backgroundColor: '#1e293b',
        borderRadius: 12,
        padding: 16,
        color: '#f8fafc',
        fontSize: 16,
        borderWidth: 1,
        borderColor: '#334155',
    },
    textArea: {
        height: 100,
        textAlignVertical: 'top',
    },
    submitButton: {
        backgroundColor: '#3b82f6',
        margin: 16,
        padding: 18,
        borderRadius: 12,
        alignItems: 'center',
    },
    submitButtonDisabled: {
        opacity: 0.6,
    },
    submitButtonText: {
        color: '#fff',
        fontSize: 18,
        fontWeight: '600',
    },
    aiNote: {
        flexDirection: 'row',
        alignItems: 'center',
        margin: 16,
        marginTop: 0,
        padding: 12,
        gap: 8,
        backgroundColor: 'rgba(139, 92, 246, 0.1)',
        borderRadius: 8,
    },
    aiNoteIcon: {
        fontSize: 16,
    },
    aiNoteText: {
        flex: 1,
        fontSize: 12,
        color: '#a78bfa',
    },
});
