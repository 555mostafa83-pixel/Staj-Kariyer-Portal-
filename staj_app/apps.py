from django.apps import AppConfig


class StajAppConfig(AppConfig):
    name = 'staj_app'

    def ready(self):
        from . import notices  # noqa: F401
