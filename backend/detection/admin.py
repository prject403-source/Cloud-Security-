from django.contrib import admin
from .models import MigrationLog, BlockchainRecord


@admin.register(MigrationLog)
class MigrationLogAdmin(admin.ModelAdmin):
    list_display = ['user_id', 'action', 'location', 'file_size', 'timestamp', 'anomaly', 'hash_value']
    list_filter = ['anomaly', 'action', 'location']
    search_fields = ['user_id', 'action', 'location']
    ordering = ['-timestamp']


@admin.register(BlockchainRecord)
class BlockchainRecordAdmin(admin.ModelAdmin):
    list_display = ['block_index', 'hash_value', 'on_chain', 'stored_at']
    list_filter = ['on_chain']
    ordering = ['-stored_at']
