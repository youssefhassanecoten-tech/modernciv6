"""Gameplay abilities + modifiers for the Broken Arrow units.

Each ability is attached to a unit by giving BOTH the ability (see UnitAbilities.xml
TypeTags) and the unit (Units.xml TypeTags) the class tag "CLASS_" + ability_id.
"""


def _opp_tag(amount, tag):
    return {"type": "MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH", "amount": amount, "req": ("opp_tag", [tag])}


def _opp_any(amount, tags):
    return {"type": "MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH", "amount": amount, "req": ("opp_any", tags)}


def _near(amount, tag, maxdist):
    return {"type": "MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH", "amount": amount,
            "req": ("near_tag", [(tag, maxdist)])}


def _range_near(amount, tag, maxdist):
    return {"type": "MODIFIER_UNIT_ADJUST_ATTACK_RANGE", "amount": amount,
            "req": ("near_tag", [(tag, maxdist)])}


def _extra_attack(amount):
    return {"type": "MODIFIER_UNIT_ADJUST_NUM_ATTACKS", "amount": amount, "req": None}


def ability(aid, name, desc, mods=None):
    return {"id": aid, "name": name, "desc": desc, "mods": mods or []}


ABILITIES = [
    # --- tank branch doctrines -------------------------------------------------
    ability("ABILITY_BA_HEAVY_TANK", "Heavy Tank",
            "+12 [ICON_Strength] Combat Strength when fighting tanks and armoured vehicles.",
            [_opp_tag(12, "CLASS_BA_TANK")]),
    ability("ABILITY_BA_ARMORED", "Armoured Vehicle",
            "+10 [ICON_Strength] Combat Strength when fighting infantry.",
            [_opp_tag(10, "CLASS_BA_INFANTRY")]),
    ability("ABILITY_BA_LIGHT_TANK", "Light Tank",
            "Can attack twice per turn.",
            [_extra_attack(1)]),
    # --- ATGM / SHORAD / drone traits -----------------------------------------
    ability("ABILITY_BA_ATGM", "Anti-Tank Guided Missile Team",
            "+15 [ICON_Strength] Combat Strength when fighting tanks and armoured vehicles.",
            [_opp_tag(15, "CLASS_BA_TANK")]),
    ability("ABILITY_BA_SHORAD", "Short-Range Air Defense",
            "+10 [ICON_Strength] Combat Strength against helicopters and drones.",
            [_opp_any(10, ["CLASS_BA_HELI", "CLASS_BA_DRONE"])]),
    ability("ABILITY_BA_DRONE_WEAK", "Armed Drone",
            "Low attack power. -20 [ICON_Strength] Combat Strength against heavy tanks (cannot penetrate tank armour).",
            [_opp_tag(-20, "CLASS_BA_HEAVY_TANK")]),
    # --- combined arms auras ---------------------------------------------------
    ability("ABILITY_BA_ARMOR_SUPPORT", "Armor Support",
            "+3 [ICON_Strength] Combat Strength while adjacent to a friendly armoured vehicle.",
            [_near(3, "CLASS_BA_ARMORED_VEHICLE", 1)]),
    ability("ABILITY_BA_INFANTRY_SCREEN", "Infantry Screen",
            "+4 [ICON_Strength] Combat Strength while adjacent to a friendly infantry unit.",
            [_near(4, "CLASS_BA_INFANTRY", 1)]),
    # --- drone links: ground receivers (+2 / +3 / +4) --------------------------
    ability("ABILITY_BA_DRONELINK_G1", "Drone Link I (Ground)",
            "+2 Range while a friendly Tier 1 drone link source is within 1 tile.",
            [_range_near(2, "CLASS_BA_DRONE_T1", 1)]),
    ability("ABILITY_BA_DRONELINK_G2", "Drone Link II (Ground)",
            "+3 Range while a friendly Tier 2 drone is within 2 tiles.",
            [_range_near(3, "CLASS_BA_DRONE_T2", 2)]),
    ability("ABILITY_BA_DRONELINK_G3", "Drone Link III (Ground)",
            "+4 Range while a friendly Tier 3 drone is within 3 tiles.",
            [_range_near(4, "CLASS_BA_DRONE_T3", 3)]),
    # --- drone links: aircraft & missile artillery (+3 / +4 / +5) --------------
    ability("ABILITY_BA_DRONELINK_A1", "Drone Link I (Air & Missile Artillery)",
            "+3 Range while a friendly Tier 1 drone link source is within 1 tile.",
            [_range_near(3, "CLASS_BA_DRONE_T1", 1)]),
    ability("ABILITY_BA_DRONELINK_A2", "Drone Link II (Air & Missile Artillery)",
            "+4 Range while a friendly Tier 2 drone is within 2 tiles.",
            [_range_near(4, "CLASS_BA_DRONE_T2", 2)]),
    ability("ABILITY_BA_DRONELINK_A3", "Drone Link III (Air & Missile Artillery)",
            "+5 Range while a friendly Tier 3 drone is within 3 tiles.",
            [_range_near(5, "CLASS_BA_DRONE_T3", 3)]),
    # --- information / flavour abilities ---------------------------------------
    ability("ABILITY_BA_INFO_MG", "Machine Gun Team",
            "+8 [ICON_Strength] Combat Strength against infantry.",
            [_opp_tag(8, "CLASS_BA_INFANTRY")]),
    ability("ABILITY_BA_INFO_SAM", "Long-Range SAM System",
            "Engages aircraft at long range. Weak in melee."),
    ability("ABILITY_BA_INFO_SPG", "Self-Propelled Gun",
            "Single-target heavy shell: full Bombard damage and can move and fire in the same turn. Weak in melee."),
    ability("ABILITY_BA_INFO_MLRS", "Rocket Artillery",
            "Rocket barrage: direct hit deals 50% Bombard damage (area burn via gameplay script). Cannot fire after moving (Siege Setup). Larger drone-link range bonus (+3/+4/+5)."),
    ability("ABILITY_BA_INFO_HELI", "Attack Helicopter",
            "Ignores terrain movement costs."),
    ability("ABILITY_BA_INFO_DRONE", "Recon Drone",
            "Reveals hidden units. Supplies the drone link to friendly units in range."),
    ability("ABILITY_BA_INFO_MISSILE", "Conventional Missile Battery",
            "Long-range conventional strike unit based at an Airstrip or Aerodrome. No nuclear warhead and no fallout."),
    ability("ABILITY_BA_INFO_RECON", "Recon Vehicle",
            "Reveals hidden units. Acts as a Tier 1 drone link source."),
    ability("ABILITY_BA_RU_DOCTRINE", "Integrated Air Defense",
            "+3 [ICON_Strength] Combat Strength against aircraft and helicopters.",
            [_opp_any(3, ["CLASS_AIRCRAFT", "CLASS_BA_HELI"])]),
    # --- building-granted refits (trained units only; filtered by unit tag) -----
    ability("ABILITY_BA_TANK_FACTORY_REFIT", "Tank Factory Refit",
            "+50% combat experience (granted by the Tank Factory).",
            [{"type": "MODIFIER_PLAYER_UNIT_ADJUST_UNIT_EXPERIENCE_MODIFIER", "amount": 50, "permanent": True,
              "req": ("unit_tag", ["CLASS_BA_TANK"])}]),
    ability("ABILITY_BA_JTF_AIRBORNE", "Joint Task Force Airborne",
            "Can paradrop and +6 [ICON_Strength] Combat Strength (granted by the Joint Task Force Barracks).",
            [{"type": "MODIFIER_PLAYER_UNIT_ADJUST_PARADROP_ABILITY", "argname": "CanDrop", "argvalue": "true",
              "req": ("unit_tag", ["CLASS_BA_INFANTRY"])},
             {"type": "MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH", "amount": 6,
              "req": ("unit_tag", ["CLASS_BA_INFANTRY"])}]),
    ability("ABILITY_BA_HELIFACTORY_REFIT", "Helifactory Refit",
            "+2 Movement and +12 [ICON_Strength] Combat Strength (granted by the Helifactory).",
            [{"type": "MODIFIER_PLAYER_UNIT_ADJUST_MOVEMENT", "amount": 2,
              "req": ("unit_tag", ["CLASS_BA_HELI"])},
             {"type": "MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH", "amount": 12,
              "req": ("unit_tag", ["CLASS_BA_HELI"])}]),
    ability("ABILITY_BA_ADV_AIRCRAFT_REFIT", "Advanced Aircraft Refit",
            "+1 Range and +12 [ICON_Strength] Combat Strength (granted by the Advanced Aircraft Factory).",
            [{"type": "MODIFIER_UNIT_ADJUST_ATTACK_RANGE", "amount": 1,
              "req": ("unit_tag", ["CLASS_AIRCRAFT"])},
             {"type": "MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH", "amount": 12,
              "req": ("unit_tag", ["CLASS_AIRCRAFT"])}]),
    ability("ABILITY_BA_RADAR_SCHOOL_REFIT", "Radar School Refit",
            "+1 Sight (granted by the Radar School to anti-air units).",
            [{"type": "MODIFIER_PLAYER_UNIT_ADJUST_SIGHT", "amount": 1,
              "req": ("unit_tag", ["CLASS_ANTI_AIR"])}]),
    ability("ABILITY_BA_NCA_REFIT", "National Command Refit",
            "+50% combat experience for infantry and armour (granted by the National Command Authority).",
            [{"type": "MODIFIER_PLAYER_UNIT_ADJUST_UNIT_EXPERIENCE_MODIFIER", "amount": 50, "permanent": True,
              "req": ("unit_tag_any", ["CLASS_BA_INFANTRY", "CLASS_BA_TANK"])}]),
    ability("ABILITY_BA_ROBOTICS_EXOSKELETON", "Robotics Center Exoskeleton Training",
            "Infantry trained here start with the Exoskeleton promotion (granted by the Robotics Center).",
            [{"type": "MODIFIER_PLAYER_UNITS_GRANT_PROMOTION", "argname": "PromotionType",
              "argvalue": "PROMOTION_BA_INF_EXOSKELETON", "permanent": True,
              "req": ("unit_tag", ["CLASS_BA_INFANTRY"])}]),
]

ABILITIES_BY_ID = {a["id"]: a for a in ABILITIES}


def ability_class_tag(aid):
    return "CLASS_" + aid
