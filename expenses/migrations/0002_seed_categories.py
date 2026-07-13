from django.db import migrations

DEFAULT_CATEGORIES = [
    "Software",
    "Travel",
    "Meals",
    "Equipment",
    "Office Supplies",
    "Marketing",
    "Professional Services",
    "Utilities",
]


def seed_categories(apps, schema_editor):
    """Create default categories if they don't already exist."""
    Category = apps.get_model("expenses", "Category")
    for name in DEFAULT_CATEGORIES:
        Category.objects.get_or_create(name=name, defaults={"is_default": True})


def remove_default_categories(apps, schema_editor):
    """Reverse migration: remove only the categories this migration created."""
    Category = apps.get_model("expenses", "Category")
    Category.objects.filter(name__in=DEFAULT_CATEGORIES, is_default=True).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("expenses", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_categories, remove_default_categories),
    ]