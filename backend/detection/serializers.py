"""
Detection App Serializers
"""
from rest_framework import serializers
from .models import MigrationLog, BlockchainRecord


class MigrationLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = MigrationLog
        fields = [
            'id', 'user_id', 'file_size', 'location',
            'timestamp', 'action', 'anomaly', 'anomaly_score', 'hash_value'
        ]


class BlockchainRecordSerializer(serializers.ModelSerializer):
    user_id = serializers.CharField(source='log.user_id', read_only=True)
    action = serializers.CharField(source='log.action', read_only=True)
    location = serializers.CharField(source='log.location', read_only=True)

    class Meta:
        model = BlockchainRecord
        fields = [
            'id', 'hash_value', 'block_index', 'transaction_hash',
            'stored_at', 'on_chain', 'user_id', 'action', 'location'
        ]
