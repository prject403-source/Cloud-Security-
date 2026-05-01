"""
Detection App Models
"""
from django.db import models


class MigrationLog(models.Model):
    """Represents a single cloud migration log entry."""
    user_id = models.CharField(max_length=100, default='unknown')
    file_size = models.BigIntegerField(default=0)          # bytes
    location = models.CharField(max_length=200, default='')
    timestamp = models.DateTimeField()
    action = models.CharField(max_length=100, default='migrate')
    anomaly = models.BooleanField(default=False)           # True = suspicious
    anomaly_score = models.FloatField(default=0.0)         # raw Isolation Forest score
    hash_value = models.CharField(max_length=64, blank=True, null=True)  # SHA-256 hex

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.user_id} | {self.action} | {'⚠' if self.anomaly else '✓'}"


class BlockchainRecord(models.Model):
    """Stores hashes that have been submitted to the blockchain (or DB fallback)."""
    log = models.OneToOneField(MigrationLog, on_delete=models.CASCADE, related_name='blockchain_record')
    hash_value = models.CharField(max_length=64)
    block_index = models.IntegerField(default=0)           # index in blockchain / local counter
    transaction_hash = models.CharField(max_length=200, blank=True, null=True)  # Ethereum tx hash
    stored_at = models.DateTimeField(auto_now_add=True)
    on_chain = models.BooleanField(default=False)          # True if sent to Ganache

    class Meta:
        ordering = ['-stored_at']

    def __str__(self):
        return f"Block #{self.block_index} | {self.hash_value[:16]}..."
