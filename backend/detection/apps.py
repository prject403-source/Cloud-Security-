from django.apps import AppConfig
from django.db.utils import OperationalError, ProgrammingError


class DetectionConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'detection'
    verbose_name = 'Cloud Security Detection'

    def ready(self):
        # Bootstrap genesis block when DB is ready.
        try:
            from .blockchain_service import ensure_genesis_block

            ensure_genesis_block()
        except (OperationalError, ProgrammingError):
            # DB might not be migrated yet (startup/migrate stage).
            pass
