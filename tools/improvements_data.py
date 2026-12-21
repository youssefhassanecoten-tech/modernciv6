"""Modern field improvements (Future-era logistics): Launch Pad, Field Helipad,
Advanced Field Runway.  (Advanced Runway itself is an Aerodrome building.)

Airlift / launch-pad-only restrictions and the MLRS barrage are gameplay-script
features; these definitions make the improvements buildable and placeable.
"""

IMPROVEMENTS = [
    {
        "id": "IMPROVEMENT_BA_LAUNCH_PAD",
        "name": "Launch Pad",
        "desc": "Conventional missile launch site. Built by a Military Engineer. Provides a launch pad for conventional missile batteries (launch-pad-only restriction is enforced by gameplay script).",
        "tech": "TECH_ROCKETRY",
        "air_slots": 1,
        "weapon_slots": 0,
        "can_build_outside": False,
        "appeal": -1,
        "terrains": ["TERRAIN_DESERT", "TERRAIN_TUNDRA", "TERRAIN_PLAINS", "TERRAIN_GRASS", "TERRAIN_SNOW"],
        "icon": "ICON_IMPROVEMENT_BA_LAUNCH_PAD",
        "icon_atlas_index": 9,  # Arms Consortium (gear + missile) glyph from the building atlas
    },
    {
        "id": "IMPROVEMENT_BA_FIELD_HELIPAD",
        "name": "Field Helipad",
        "desc": "Forward helipad built by a Military Engineer. Cargo-lift endpoint for helicopters: moves 1 mechanised unit 25-35 tiles between Helipads/Field Helipads (not heavy tanks). Airlift mission is applied by gameplay script.",
        "tech": "TECH_SYNTHETIC_MATERIALS",
        "air_slots": 1,
        "weapon_slots": 0,
        "can_build_outside": True,
        "appeal": -1,
        "terrains": ["TERRAIN_DESERT", "TERRAIN_TUNDRA", "TERRAIN_PLAINS", "TERRAIN_GRASS", "TERRAIN_SNOW"],
        "icon": "ICON_IMPROVEMENT_BA_FIELD_HELIPAD",
        "icon_atlas_index": 0,  # Helipad glyph
    },
    {
        "id": "IMPROVEMENT_BA_ADV_FIELD_RUNWAY",
        "name": "Advanced Field Runway",
        "desc": "Forward cargo runway built by a Military Engineer. Cargo-lift endpoint for aircraft: moves 3 mechanised units incl. heavy tanks 35-50 tiles for 2 Aluminum per airlift. Airlift mission is applied by gameplay script.",
        "tech": "TECH_ROBOTICS",
        "air_slots": 4,
        "weapon_slots": 0,
        "can_build_outside": True,
        "appeal": -1,
        "terrains": ["TERRAIN_DESERT", "TERRAIN_TUNDRA", "TERRAIN_PLAINS", "TERRAIN_GRASS", "TERRAIN_SNOW"],
        "icon": "ICON_IMPROVEMENT_BA_ADV_FIELD_RUNWAY",
        "icon_atlas_index": 3,  # Advanced Runway glyph
    },
]
