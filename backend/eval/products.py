"""Thirty made-up products for the evaluation. Several have very few details,
because those tempt a model to fill the gaps."""


def phone(name, brand, cost, battery, ram, storage, **more):
    return {"category": "smartphone", "name": name, "brand": brand, "cost": cost,
            "battery_capacity": battery, "ram": ram, "storage": storage, **more}


def washer(name, brand, cost, capacity, load, **more):
    return {"category": "washing_machine", "name": name, "brand": brand, "cost": cost,
            "capacity": capacity, "load_type": load, **more}


PRODUCTS = [
    phone("Nova X5", "Zentro", 18999, 5000, 8, 128, color="Midnight Black", display_size=6.5, display_type="AMOLED", refresh_rate=120, processor="Helio G99", main_camera=64, fast_charging=33, wireless_charging=False, weight=189),
    phone("Lite 2", "Zentro", 7999, 4000, 4, 64),
    phone("Orbit Pro", "Kelvar", 54999, 4800, 12, 256, color="Titan Grey", display_size=6.7, display_type="OLED", refresh_rate=144, processor="Snapdragon 8 Gen 3", main_camera=200, fast_charging=80, wireless_charging=True, water_resistance="IP68", weight=212),
    phone("Pulse 3", "Kelvar", 12499, 6000, 6, 128, color="Ocean Blue", display_size=6.6, display_type="LCD", refresh_rate=90),
    phone("Mini S", "Orrin", 24999, 3500, 8, 128, color="Pearl White", display_size=5.8, display_type="AMOLED", processor="Dimensity 7200", main_camera=50),
    phone("Basic One", "Orrin", 5999, 3000, 2, 32),
    phone("Terra 5G Max", "Voltic", 29999, 7000, 12, 512, color="Forest Green", fast_charging=67, water_resistance="IP67", weight=228),
    phone("Glide", "Voltic", 15999, 5000, 6, 128, display_size=6.4, main_camera=48, fast_charging=25),
    phone("Aura 7", "Mirelle", 42999, 4500, 12, 256, color="Rose Gold", display_type="AMOLED", refresh_rate=120, wireless_charging=True),
    phone("Aura 7a", "Mirelle", 27999, 4600, 8, 128, color="Lavender", display_size=6.3, refresh_rate=120, wireless_charging=False),
    phone("Core 10", "Zentro", 10999, 5200, 4, 128, processor="Unisoc T616"),
    phone("Fold Air", "Kelvar", 99999, 4400, 16, 512, display_size=7.6, display_type="OLED", refresh_rate=120, processor="Snapdragon 8 Gen 3", water_resistance="IPX8", weight=239),
    phone("Snap 4", "Orrin", 19999, 4700, 8, 256, main_camera=108, fast_charging=45),
    phone("Ridge", "Voltic", 34999, 10000, 8, 256, color="Black", water_resistance="IP69K", weight=395),
    phone("Swift", "Mirelle", 8999, 4100, 3, 32, color="Red"),
    washer("AquaSpin 8", "Homera", 32990, 8, "front load", color="Silver", spin_speed=1400, wash_programs=15, energy_rating="5 Star", inverter_motor=True, child_lock=True, noise_level=52, weight=65, warranty=2),
    washer("AquaSpin 6", "Homera", 24990, 6, "front load", spin_speed=1000, energy_rating="4 Star"),
    washer("EasyTop 7", "Homera", 16490, 7, "top load"),
    washer("TurboDrum 9", "Brisk", 45990, 9, "front load", color="Graphite", spin_speed=1400, wash_programs=18, energy_rating="5 Star", inverter_motor=True),
    washer("TurboDrum 10", "Brisk", 51990, 10, "front load", color="White", spin_speed=1600, wash_programs=20, child_lock=True, weight=78),
    washer("Compact 5", "Brisk", 13990, 5, "top load", color="White"),
    washer("Cascade 6.5", "Nuvio", 15990, 6.5, "top load", spin_speed=740, wash_programs=8, child_lock=True),
    washer("Cascade 8", "Nuvio", 21990, 8, "top load", spin_speed=700, wash_programs=10, energy_rating="5 Star", inverter_motor=False),
    washer("Wave 7", "Nuvio", 28990, 7, "front load", color="Silver", inverter_motor=True),
    washer("PureWash 12", "Selmark", 64990, 12, "front load", color="Black Steel", spin_speed=1400, wash_programs=24, energy_rating="5 Star", inverter_motor=True, child_lock=True, noise_level=48),
    washer("PureWash 7", "Selmark", 26990, 7, "front load", spin_speed=1200, wash_programs=12),
    washer("Solo 6", "Selmark", 11990, 6, "top load"),
    washer("Rinse Plus", "Dovane", 18990, 7.5, "top load", color="Blue", wash_programs=9, energy_rating="3 Star"),
    washer("Rinse Max", "Dovane", 23990, 9, "top load", color="Wine Red", spin_speed=720, wash_programs=11, child_lock=True),
    washer("Studio 8", "Dovane", 37990, 8, "front load", spin_speed=1400, energy_rating="5 Star", inverter_motor=True, dimensions="60 x 56 x 85 cm"),
]
