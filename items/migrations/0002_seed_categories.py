"""Data migration to seed default campus item categories."""

from django.db import migrations
from django.utils.text import slugify


DEFAULT_CATEGORIES = [
    ("Electronics", "laptop", "Phones, laptops, earbuds, chargers, calculators, and USB drives"),
    ("Bags", "briefcase", "Backpacks, tote bags, laptop sleeves, and pouches"),
    ("Books", "book-open", "Textbooks, notebooks, lab manuals, and folders"),
    ("ID Cards", "id-card", "Student ID cards, library cards, and access badges"),
    ("Keys", "key-round", "Dorm keys, bike keys, keychains, and key fobs"),
    ("Clothing", "shirt", "Jackets, hoodies, caps, and sportswear"),
    ("Accessories", "watch", "Watches, glasses, jewelry, wallets, and umbrellas"),
    ("Water Bottles", "cup-soda", "Insulated flasks, tumblers, and sports bottles"),
    ("Other", "package", "Miscellaneous campus belongings"),
]


def seed_categories(apps, schema_editor):
    ItemCategory = apps.get_model("items", "ItemCategory")
    for name, icon, description in DEFAULT_CATEGORIES:
        ItemCategory.objects.get_or_create(
            name=name,
            defaults={
                "slug": slugify(name),
                "icon": icon,
                "description": description,
                "is_active": True,
            },
        )


def unseed_categories(apps, schema_editor):
    ItemCategory = apps.get_model("items", "ItemCategory")
    ItemCategory.objects.filter(name__in=[c[0] for c in DEFAULT_CATEGORIES]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("items", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_categories, reverse_code=unseed_categories),
    ]
