"""Modern+ district buildings (agreed design).

Fields:
  id, name, district, tech, prereq_building (optional), cost, maint,
  yields {YIELD_X: n}, gp {GREAT_PERSON_CLASS_X: n}, outer_str / outer_hp (optional),
  icon (vanilla building icon name to alias), desc.
"""


def _b(**kw):
    kw.setdefault("prereq", None)
    kw.setdefault("yields", {})
    kw.setdefault("gp", {})
    kw.setdefault("outer_str", 0)
    kw.setdefault("outer_hp", 0)
    return kw


BUILDINGS = [
    # ------------------------------------------------------------------ AERODROME
    _b(id="BUILDING_BA_HELIPAD", name="Helipad", district="DISTRICT_AERODROME",
       tech="TECH_COMPUTERS", cost=580, maint=2, gp={"GREAT_PERSON_CLASS_ENGINEER": 1},
       icon="ICON_BUILDING_HANGAR",
       desc="Forward helipad attached to an Aerodrome. Prerequisite for the Helifactory. +1 Great Engineer point per turn."),
    _b(id="BUILDING_BA_HELIFACTORY", name="Helifactory", district="DISTRICT_AERODROME",
       tech="TECH_SYNTHETIC_MATERIALS", prereq="BUILDING_BA_HELIPAD", cost=900, maint=3,
       gp={"GREAT_PERSON_CLASS_ENGINEER": 1}, icon="ICON_BUILDING_FACTORY",
       desc="Helicopters built in this city cost 50% less Production, gain +2 Movement and +45% Combat Strength. +1 Great Engineer point per turn."),
    _b(id="BUILDING_BA_ADV_AIRCRAFT_FACTORY", name="Advanced Aircraft Factory", district="DISTRICT_AERODROME",
       tech="TECH_LASERS", prereq="BUILDING_HANGAR", cost=1100, maint=4,
       gp={"GREAT_PERSON_CLASS_ENGINEER": 2}, icon="ICON_BUILDING_AIRPORT",
       desc="Aircraft built in this city cost 70% less Production, gain +1 Range and +40% Combat Strength, and need no strategic resource upkeep. +2 Great Engineer points per turn."),
    _b(id="BUILDING_BA_ADV_RUNWAY", name="Advanced Runway", district="DISTRICT_AERODROME",
       tech="TECH_ROBOTICS", prereq="BUILDING_AIRPORT", cost=1000, maint=3,
       yields={"YIELD_PRODUCTION": 4, "YIELD_GOLD": 4, "YIELD_FOOD": 2},
       gp={"GREAT_PERSON_CLASS_MERCHANT": 1}, icon="ICON_BUILDING_AIRPORT",
       desc="+4 Production, +4 Gold and +2 Food. Trade Routes from this city earn +100% Gold. Enables long-range cargo airlift (30-50 tiles) to and from this city. +1 Great Merchant point per turn."),
    _b(id="BUILDING_BA_DRONE_CONTROL", name="Drone Control Center", district="DISTRICT_AERODROME",
       tech="TECH_COMPUTERS", prereq="BUILDING_HANGAR", cost=760, maint=3,
       gp={"GREAT_PERSON_CLASS_SCIENTIST": 1}, icon="ICON_BUILDING_HANGAR",
       desc="+2 air slots. Drones and recon units built here gain +1 drone-link radius and +1 link range bonus. +15% Production toward drones and recon units. +1 Great Scientist point per turn."),
    # ------------------------------------------------------------------ ENCAMPMENT
    _b(id="BUILDING_BA_TANK_FACTORY", name="Tank Factory", district="DISTRICT_ENCAMPMENT",
       tech="TECH_COMBUSTION", prereq="BUILDING_STABLE", cost=780, maint=3,
       gp={"GREAT_PERSON_CLASS_ENGINEER": 1}, icon="ICON_BUILDING_FACTORY",
       desc="Tanks and armoured vehicles built in this city cost 50% less Production and earn +50% combat experience. +1 Great Engineer point per turn."),
    _b(id="BUILDING_BA_JTF_BARRACKS", name="Joint Task Force Barracks", district="DISTRICT_ENCAMPMENT",
       tech="TECH_REPLACEABLE_PARTS", prereq="BUILDING_BARRACKS", cost=780, maint=3,
       gp={"GREAT_PERSON_CLASS_GENERAL": 1}, icon="ICON_BUILDING_BARRACKS",
       desc="Infantry built in this city cost 30% less Production, gain +20% Combat Strength and can paradrop. +1 Great General point per turn."),
    # ------------------------------------------------------------------ INDUSTRIAL ZONE
    _b(id="BUILDING_BA_DEFENSE_PLANT", name="Defense Plant", district="DISTRICT_INDUSTRIAL_ZONE",
       tech="TECH_REPLACEABLE_PARTS", cost=760, maint=3,
       yields={"YIELD_PRODUCTION": 2}, gp={"GREAT_PERSON_CLASS_ENGINEER": 1}, icon="ICON_BUILDING_FACTORY",
       desc="+2 Production. +15% Production toward Broken Arrow ground vehicles. +1 Oil per turn. +1 Great Engineer point per turn."),
    _b(id="BUILDING_BA_MUNITIONS_COMPLEX", name="Munitions Complex", district="DISTRICT_INDUSTRIAL_ZONE",
       tech="TECH_COMBINED_ARMS", prereq="BUILDING_BA_DEFENSE_PLANT", cost=980, maint=4,
       yields={"YIELD_PRODUCTION": 3}, gp={"GREAT_PERSON_CLASS_ENGINEER": 1}, icon="ICON_BUILDING_FACTORY",
       desc="+3 Production. +15% Production toward Broken Arrow aircraft and helicopters. +1 Aluminum per turn. +1 Great Engineer point per turn."),
    _b(id="BUILDING_BA_ARMS_CONSORTIUM", name="Arms Consortium", district="DISTRICT_INDUSTRIAL_ZONE",
       tech="TECH_ROBOTICS", prereq="BUILDING_BA_MUNITIONS_COMPLEX", cost=1250, maint=5,
       yields={"YIELD_PRODUCTION": 4}, gp={"GREAT_PERSON_CLASS_ENGINEER": 2}, icon="ICON_BUILDING_FACTORY",
       desc="+4 Production. +25% Production toward all Broken Arrow units. +1 Oil and +1 Aluminum per turn. +2 Great Engineer points per turn."),
    # ------------------------------------------------------------------ CAMPUS
    _b(id="BUILDING_BA_RADAR_SCHOOL", name="Radar School", district="DISTRICT_CAMPUS",
       tech="TECH_ADVANCED_BALLISTICS", prereq="BUILDING_UNIVERSITY", cost=700, maint=3,
       yields={"YIELD_SCIENCE": 2}, gp={"GREAT_PERSON_CLASS_SCIENTIST": 1}, icon="ICON_BUILDING_UNIVERSITY",
       desc="+2 Science. +15% Production toward anti-air units. AA and SAM units built here gain +1 sight and +5 Anti-Air Strength. +1 Great Scientist point per turn."),
    _b(id="BUILDING_BA_ROBOTICS_CENTER", name="Robotics Center", district="DISTRICT_CAMPUS",
       tech="TECH_ROBOTICS", prereq="BUILDING_BA_RADAR_SCHOOL", cost=1250, maint=5,
       gp={"GREAT_PERSON_CLASS_SCIENTIST": 2}, icon="ICON_BUILDING_RESEARCH_LAB",
       desc="Infantry built in this city start with the Exoskeleton promotion. Giant Death Robots built here cost 60% less and deal +150% damage. +2 Great Scientist points per turn."),
    # ------------------------------------------------------------------ COMMERCIAL HUB
    _b(id="BUILDING_BA_TRADE_HUB", name="Trade Hub", district="DISTRICT_COMMERCIAL_HUB",
       tech="TECH_REPLACEABLE_PARTS", prereq="BUILDING_STOCK_EXCHANGE", cost=760, maint=3,
       yields={"YIELD_GOLD": 3, "YIELD_PRODUCTION": 2}, gp={"GREAT_PERSON_CLASS_MERCHANT": 1}, icon="ICON_BUILDING_BANK",
       desc="+3 Gold, +2 Production. Trade Routes from this city earn +25% Gold. +1 Great Merchant point per turn."),
    _b(id="BUILDING_BA_FINANCIAL_CENTER", name="Financial Center", district="DISTRICT_COMMERCIAL_HUB",
       tech="TECH_COMBINED_ARMS", prereq="BUILDING_BA_TRADE_HUB", cost=980, maint=4,
       yields={"YIELD_GOLD": 5, "YIELD_PRODUCTION": 2}, gp={"GREAT_PERSON_CLASS_MERCHANT": 2}, icon="ICON_BUILDING_BANK",
       desc="+5 Gold, +2 Production. +1 Trade Route capacity. Gold purchases in this city cost 15% less. +2 Great Merchant points per turn."),
    _b(id="BUILDING_BA_ECONOMIC_HUB", name="Economic Hub", district="DISTRICT_COMMERCIAL_HUB",
       tech="TECH_ROBOTICS", prereq="BUILDING_BA_FINANCIAL_CENTER", cost=1250, maint=5,
       yields={"YIELD_GOLD": 8, "YIELD_PRODUCTION": 3}, gp={"GREAT_PERSON_CLASS_MERCHANT": 3}, icon="ICON_BUILDING_STOCK_EXCHANGE",
       desc="+8 Gold, +3 Production. Trade Routes from this city earn +100% Gold. +1 Trade Route capacity. +3 Great Merchant points per turn."),
    # ------------------------------------------------------------------ CITY CENTER
    _b(id="BUILDING_BA_CIVIL_DEFENSE_HQ", name="Civil Defense HQ", district="DISTRICT_CITY_CENTER",
       tech="TECH_REPLACEABLE_PARTS", cost=640, maint=2, outer_str=5, outer_hp=100,
       gp={"GREAT_PERSON_CLASS_ENGINEER": 1}, icon="ICON_BUILDING_WALLS",
       desc="+5 city defense strength, +100 outer defense hit points, +1 city ranged strike range. +1 Great Engineer point per turn."),
    _b(id="BUILDING_BA_BUNKER_NETWORK", name="Bunker Network", district="DISTRICT_CITY_CENTER",
       tech="TECH_ADVANCED_BALLISTICS", prereq="BUILDING_BA_CIVIL_DEFENSE_HQ", cost=900, maint=3,
       outer_str=10, outer_hp=150, gp={"GREAT_PERSON_CLASS_GENERAL": 1}, icon="ICON_BUILDING_WALLS",
       desc="+10 city defense strength, +150 outer defense hit points. Civilian shelters: atomic bombs kill at most 1 citizen and thermonuclear bombs at most 3. +1 Great General point per turn."),
    # ------------------------------------------------------------------ HARBOR
    _b(id="BUILDING_BA_NAVAL_BASE", name="Naval Base", district="DISTRICT_HARBOR",
       tech="TECH_COMBINED_ARMS", prereq="BUILDING_SHIPYARD", cost=820, maint=3,
       gp={"GREAT_PERSON_CLASS_ADMIRAL": 1}, icon="ICON_BUILDING_SHIPYARD",
       desc="Naval units built in this city cost 40% less, have 50% lower maintenance and +60% Combat Strength. +1 Great Admiral point per turn."),
    # ------------------------------------------------------------------ GOVERNMENT PLAZA (tier-3 option)
    _b(id="BUILDING_BA_NATIONAL_COMMAND", name="National Command Authority", district="DISTRICT_GOVERNMENT",
       tech="TECH_ROBOTICS", cost=1200, maint=4, gp={"GREAT_PERSON_CLASS_GENERAL": 2},
       icon="ICON_BUILDING_MILITARY_ACADEMY",
       desc="+1 Military policy slot. +25% Production toward all Broken Arrow units and +50% combat experience for Broken Arrow infantry and armor units. +2 Great General points per turn."),
]
