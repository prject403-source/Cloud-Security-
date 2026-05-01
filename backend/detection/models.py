"""Detection app models."""

from django.conf import settings
from django.db import models


class MigrationLog(models.Model):
    """Represents a single cloud migration log entry."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="migration_logs",
        null=True,
        blank=True,
    )
    actor_id = models.CharField(max_length=100, default="unknown")
    file_size = models.BigIntegerField(default=0)
    location = models.CharField(max_length=200, default="")
    timestamp = models.DateTimeField()
    action = models.CharField(max_length=100, default="migrate")
    anomaly = models.BooleanField(default=False)
    anomaly_score = models.FloatField(default=0.0)
    hash_value = models.CharField(max_length=64, blank=True, null=True)

    class Meta:
        ordering = ["-timestamp"]

    def __str__(self):
        status = "suspicious" if self.anomaly else "normal"
        return f"{self.actor_id} | {self.action} | {status}"


class BlockchainRecord(models.Model):
    """
    Legacy model kept for compatibility with older rows.
    New blockchain flow uses BlockchainLog.
    """

    log = models.OneToOneField(MigrationLog, on_delete=models.CASCADE, related_name="blockchain_record")
    hash_value = models.CharField(max_length=64)
    block_index = models.IntegerField(default=0)
    transaction_hash = models.CharField(max_length=200, blank=True, null=True)
    stored_at = models.DateTimeField(auto_now_add=True)
    on_chain = models.BooleanField(default=False)

    class Meta:
        ordering = ["-stored_at"]

    def __str__(self):
        return f"Legacy block #{self.block_index} | {self.hash_value[:16]}..."


class BlockchainLog(models.Model):
    """Simulated blockchain block record."""

    hash_value = models.CharField(max_length=255, db_index=True)
    previous_hash = models.CharField(max_length=255)
    block_number = models.IntegerField(unique=True, db_index=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    transaction_id = models.CharField(max_length=64, unique=True)

    class Meta:
        ordering = ["block_number"]

    def __str__(self):
        return f"Block #{self.block_number} | tx={self.transaction_id}"
