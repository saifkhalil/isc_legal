import os
import django
from django.apps import apps
import json

# Replace with your Django settings module
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
django.setup()

def get_models_with_fields():
    data = {}
    for app_config in apps.get_app_configs():
        models_data = {}
        for model in app_config.get_models():
            fields_data = []
            for field in model._meta.get_fields():
                # Only include actual DB fields (skip reverse relations)
                if not field.auto_created or field.concrete:
                    field_info = {
                        "name": field.name,
                    }
                    fields_data.append(field_info)
            models_data[model.__name__] = fields_data
        if models_data:
            data[app_config.label] = models_data
    return data

if __name__ == "__main__":
    models_with_fields = get_models_with_fields()
    # Print JSON so you can feed it to AI system messages
    print(json.dumps(models_with_fields, indent=4))
