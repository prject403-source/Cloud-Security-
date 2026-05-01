from django.contrib import admin

from .models import BlockchainLog, BlockchainRecord, MigrationLog


@admin.register(MigrationLog)
class MigrationLogAdmin(admin.ModelAdmin):
    list_display = ["id", "user", "actor_id", "action", "location", "file_size", "timestamp", "anomaly", "hash_value"]
    list_filter = ["anomaly", "action", "location", "user"]
    search_fields = ["user__username", "actor_id", "action", "location", "hash_value"]
    ordering = ["-timestamp"]


@admin.register(BlockchainRecord)
class BlockchainRecordAdmin(admin.ModelAdmin):
    list_display = ["block_index", "hash_value", "on_chain", "stored_at"]
    list_filter = ["on_chain"]
    ordering = ["-stored_at"]


@admin.register(BlockchainLog)
class BlockchainLogAdmin(admin.ModelAdmin):
    list_display = ["block_number", "hash_value", "previous_hash", "transaction_id", "timestamp"]
    search_fields = ["hash_value", "previous_hash", "transaction_id"]
    ordering = ["block_number"]
