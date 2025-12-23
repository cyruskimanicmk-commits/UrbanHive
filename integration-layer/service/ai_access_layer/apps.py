from django.apps import AppConfig


class AiAccessLayerConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'ai_access_layer'

    def ready(self):
        # Import signals or perform startup tasks
        pass
