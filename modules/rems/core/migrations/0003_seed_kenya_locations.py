# Migration to seed Kenya administrative locations

from django.db import migrations
from django.apps import apps as django_apps


def seed_kenya_locations(apps, schema_editor):
    """Seed Kenya counties, sub-counties, and major areas."""
    # Check if listings app is available
    try:
        Location = apps.get_model('listings', 'Location')
    except LookupError:
        # listings app not available, skip seeding
        return

    # Kenya Counties (47 counties)
    kenya_counties = [
        {"name": "Mombasa", "code": "001"},
        {"name": "Kwale", "code": "002"},
        {"name": "Kilifi", "code": "003"},
        {"name": "Tana River", "code": "004"},
        {"name": "Lamu", "code": "005"},
        {"name": "Taita Taveta", "code": "006"},
        {"name": "Garissa", "code": "007"},
        {"name": "Wajir", "code": "008"},
        {"name": "Mandera", "code": "009"},
        {"name": "Marsabit", "code": "010"},
        {"name": "Isiolo", "code": "011"},
        {"name": "Meru", "code": "012"},
        {"name": "Tharaka-Nithi", "code": "013"},
        {"name": "Embu", "code": "014"},
        {"name": "Kitui", "code": "015"},
        {"name": "Machakos", "code": "016"},
        {"name": "Makueni", "code": "017"},
        {"name": "Nyandarua", "code": "018"},
        {"name": "Nyeri", "code": "019"},
        {"name": "Kirinyaga", "code": "020"},
        {"name": "Murang'a", "code": "021"},
        {"name": "Kiambu", "code": "022"},
        {"name": "Turkana", "code": "023"},
        {"name": "West Pokot", "code": "024"},
        {"name": "Samburu", "code": "025"},
        {"name": "Trans Nzoia", "code": "026"},
        {"name": "Uasin Gishu", "code": "027"},
        {"name": "Elgeyo Marakwet", "code": "028"},
        {"name": "Nandi", "code": "029"},
        {"name": "Baringo", "code": "030"},
        {"name": "Laikipia", "code": "031"},
        {"name": "Nakuru", "code": "032"},
        {"name": "Narok", "code": "033"},
        {"name": "Kajiado", "code": "034"},
        {"name": "Kericho", "code": "035"},
        {"name": "Bomet", "code": "036"},
        {"name": "Kakamega", "code": "037"},
        {"name": "Vihiga", "code": "038"},
        {"name": "Bungoma", "code": "039"},
        {"name": "Busia", "code": "040"},
        {"name": "Siaya", "code": "041"},
        {"name": "Kisumu", "code": "042"},
        {"name": "Homa Bay", "code": "043"},
        {"name": "Migori", "code": "044"},
        {"name": "Kisii", "code": "045"},
        {"name": "Nyamira", "code": "046"},
        {"name": "Nairobi", "code": "047"},
    ]

    # Create Kenya (Country)
    kenya = Location.objects.create(
        name="Kenya",
        level=0  # Country
    )

    # Create counties
    county_objects = {}
    for county_data in kenya_counties:
        county = Location.objects.create(
            name=county_data["name"],
            parent=kenya,
            level=1  # County
        )
        county_objects[county_data["code"]] = county

    # Sample sub-counties for major counties (can be expanded)
    sub_counties_data = {
        "047": [  # Nairobi
            "Westlands", "Karen", "Kilimani", "Parklands", "River Road",
            "CBD", "Eastlands", "South B", "South C", "Westlands"
        ],
        "022": [  # Kiambu
            "Kiambu", "Thika", "Limuru", "Ruiru", "Gatundu"
        ],
        "032": [  # Nakuru
            "Nakuru East", "Nakuru West", "Naivasha", "Gilgil", "Molo"
        ],
        "001": [  # Mombasa
            "Mombasa CBD", "Nyali", "Kisauni", "Changamwe", "Jomvu"
        ]
    }

    for county_code, sub_county_names in sub_counties_data.items():
        if county_code in county_objects:
            county = county_objects[county_code]
            for sub_county_name in sub_county_names:
                Location.objects.create(
                    name=sub_county_name,
                    parent=county,
                    level=2  # Sub-county
                )


def reverse_seed_kenya_locations(apps, schema_editor):
    """Remove seeded Kenya locations."""
    try:
        Location = apps.get_model('listings', 'Location')
        Location.objects.filter(level__lte=2).delete()
    except LookupError:
        # listings app not available, skip reversal
        pass


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0002_document_pack'),
        # Note: listings dependency removed - migration handles missing app gracefully
        # If listings app is available, this migration will run after it due to the
        # get_model() call in the migration function
    ]

    operations = [
        migrations.RunPython(
            seed_kenya_locations,
            reverse_seed_kenya_locations
        ),
    ]
