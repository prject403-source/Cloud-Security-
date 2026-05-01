"""Detection app serializers."""

from rest_framework import serializers

from .models import BlockchainLog, BlockchainRecord, MigrationLog


class MigrationLogSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    user_id = serializers.CharField(source="actor_id")

    class Meta:
        model = MigrationLog
        fields = [
            "id",
            "user",
            "username",
            "user_id",
            "file_size",
            "location",
            "timestamp",
            "action",
            "anomaly",
            "anomaly_score",
            "hash_value",
        ]
        read_only_fields = ["user", "username"]


class BlockchainRecordSerializer(serializers.ModelSerializer):
    user_id = serializers.CharField(source="log.actor_id", read_only=True)
    action = serializers.CharField(source="log.action", read_only=True)
    location = serializers.CharField(source="log.location", read_only=True)

    class Meta:
        model = BlockchainRecord
        fields = [
            "id",
            "hash_value",
            "block_index",
            "transaction_hash",
            "stored_at",
            "on_chain",
            "user_id",
            "action",
            "location",
        ]


class BlockchainLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = BlockchainLog
        fields = [
            "id",
            "hash_value",
            "previous_hash",
            "block_number",
            "timestamp",
            "transaction_id",
        ]
