
from django.db import migrations


COMMON_CATEGORIES = [
    # Górne partie ciała
    "Klatka piersiowa",
    "Plecy",
    "Barki",
    "Biceps",
    "Triceps",
    "Przedramiona",

    # Dolne partie ciała
    "Nogi",
    "Czworogłowe uda",
    "Dwugłowe uda",
    "Pośladki",
    "Łydki",
    "Przywodziciele",
    "Odwodziciele",

    # Brzuch i stabilizacja
    "Brzuch",
    "Core",
    "Dolny odcinek pleców",
    "Stabilizacja",

    # Cardio
    "Bieganie",
    "Marsz",
    "Jazda na rowerze",
    "Orbitrek",
    "Wioślarstwo",
    "Pływanie",
    "Skakanka",
    "Schody",

    # Mobilność i regeneracja
    "Rozciąganie",
    "Mobilność",
    "Joga",
    "Pilates",
    "Regeneracja",

    # Trening funkcjonalny i inne
    "Full body",
    "Crossfit",
    "Kettlebell",
    "TRX",
    "Kalistenika",
    "Plyometria",
    "Trening obwodowy",
    "Rozgrzewka",
]


def add_common_categories(apps, schema_editor):
    Category = apps.get_model("core", "Category")

    for name in COMMON_CATEGORIES:
        Category.objects.get_or_create(
            name=name,
            user=None,
        )


def remove_common_categories(apps, schema_editor):
    Category = apps.get_model("core", "Category")

    Category.objects.filter(
        user=None,
        name__in=COMMON_CATEGORIES,
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0010_alter_category_options_category_user_and_more"),
    ]

    operations = [
        migrations.RunPython(
            add_common_categories,
            remove_common_categories,
        ),
    ]
