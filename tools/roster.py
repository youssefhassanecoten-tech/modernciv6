"""Broken Arrow unit roster (single source of truth).

Every unit is a dict consumed by build_overlay.py.  IDs follow:
    UNIT_BA_US_<KEY>  /  UNIT_BA_RU_<KEY>
Vanilla units listed in DISABLED_VANILLA are removed from the build lists
(CanTrain=0) and replaced by the faction families below.
"""

USA, RU = "USA", "RUSSIA"

# ---------------------------------------------------------------- vanilla units replaced
DISABLED_VANILLA = [
    "UNIT_TANK", "UNIT_MODERN_ARMOR",
    "UNIT_INFANTRY", "UNIT_MECHANIZED_INFANTRY",
    "UNIT_AT_CREW", "UNIT_MODERN_AT", "UNIT_MACHINE_GUN",
    "UNIT_ANTIAIR_GUN", "UNIT_MOBILE_SAM",
    "UNIT_SPEC_OPS",
    "UNIT_ARTILLERY", "UNIT_ROCKET_ARTILLERY",
    "UNIT_OBSERVATION_BALLOON", "UNIT_DRONE",
    "UNIT_HELICOPTER",
    "UNIT_FIGHTER", "UNIT_JET_FIGHTER", "UNIT_BOMBER", "UNIT_JET_BOMBER",
]

# ---------------------------------------------------------------- abilities (ids from abilities.py)
A_HEAVY = "ABILITY_BA_HEAVY_TANK"
A_ARMORED = "ABILITY_BA_ARMORED"
A_LIGHT = "ABILITY_BA_LIGHT_TANK"
A_ATGM = "ABILITY_BA_ATGM"
A_SHORAD = "ABILITY_BA_SHORAD"
A_DRONE_WEAK = "ABILITY_BA_DRONE_WEAK"
A_ARMOR_SUPPORT = "ABILITY_BA_ARMOR_SUPPORT"
A_INFANTRY_SCREEN = "ABILITY_BA_INFANTRY_SCREEN"
A_DLG1, A_DLG2, A_DLG3 = "ABILITY_BA_DRONELINK_G1", "ABILITY_BA_DRONELINK_G2", "ABILITY_BA_DRONELINK_G3"
A_DLA1, A_DLA2, A_DLA3 = "ABILITY_BA_DRONELINK_A1", "ABILITY_BA_DRONELINK_A2", "ABILITY_BA_DRONELINK_A3"
A_INFO_MG = "ABILITY_BA_INFO_MG"
A_INFO_SAM = "ABILITY_BA_INFO_SAM"
A_INFO_SPG = "ABILITY_BA_INFO_SPG"
A_INFO_MLRS = "ABILITY_BA_INFO_MLRS"
A_INFO_HELI = "ABILITY_BA_INFO_HELI"
A_INFO_DRONE = "ABILITY_BA_INFO_DRONE"
A_INFO_RECON = "ABILITY_BA_INFO_RECON"
A_RU_DOCTRINE = "ABILITY_BA_RU_DOCTRINE"
A_INFO_MISSILE = "ABILITY_BA_INFO_MISSILE"

GROUND_LINK = [A_DLG1, A_DLG2, A_DLG3]
AERIAL_LINK = [A_DLA1, A_DLA2, A_DLA3]

S_AI = ["UNITAI_EXPLORE", "UNITTYPE_SIEGE_SUPPORT"]


# Era of each tech used by our roster (for building production-discount modifiers).
TECH_ERA = {
    "TECH_STEEL": "ERA_MODERN", "TECH_REPLACEABLE_PARTS": "ERA_MODERN", "TECH_COMBUSTION": "ERA_MODERN",
    "TECH_FLIGHT": "ERA_MODERN", "TECH_RADIO": "ERA_MODERN", "TECH_CHEMISTRY": "ERA_MODERN",
    "TECH_PLASTICS": "ERA_ATOMIC", "TECH_ADVANCED_BALLISTICS": "ERA_ATOMIC", "TECH_COMBINED_ARMS": "ERA_ATOMIC",
    "TECH_SYNTHETIC_MATERIALS": "ERA_ATOMIC", "TECH_COMPUTERS": "ERA_ATOMIC", "TECH_ROCKETRY": "ERA_ATOMIC",
    "TECH_ADVANCED_FLIGHT": "ERA_ATOMIC",
    "TECH_ROBOTICS": "ERA_INFORMATION", "TECH_COMPOSITES": "ERA_INFORMATION", "TECH_GUIDANCE_SYSTEMS": "ERA_INFORMATION",
    "TECH_SATELLITES": "ERA_INFORMATION", "TECH_LASERS": "ERA_INFORMATION", "TECH_STEALTH_TECHNOLOGY": "ERA_INFORMATION",
}


def _u(fac, key, name, icon, role, tier, **kw):
    code = "US" if fac == USA else "RU"
    d = dict(id="UNIT_BA_%s_%s" % (code, key), faction=fac, key=key, name=name, icon=icon,
             role=role, tier=tier, abilities=[], tags=[], ai=[], sight=2, range=0,
             rc=0, bombard=0, aa=0, res="OIL", promo=None, domain="DOMAIN_LAND",
             form="FORMATION_CLASS_LAND_COMBAT", art=None, upgrade=None, target_air=False)
    d.update(kw)
    return d


def build_roster():
    U = []
    add = U.append

    # =============================================================== TANK BRANCHES
    heavy_stats = [(80, 95, 480, 6, 4), (90, 108, 580, 7, 4), (100, 120, 680, 8, 4)]
    light_stats = [(68, 84, 430, 5, 5), (76, 94, 520, 6, 5), (84, 104, 620, 7, 6)]
    arm_stats = [(74, 88, 450, 5, 4), (82, 98, 540, 6, 4), (90, 108, 640, 7, 4)]
    techs3 = ["TECH_COMBUSTION", "TECH_COMBINED_ARMS", "TECH_COMPOSITES"]

    for fac, names, icons in (
        (USA, ["M60 Patton", "M1A1 Abrams", "M1A2 SEPv3"], ["US_M60", "US_M1A1_FEP", "US_M1A2_SEPV3"]),
        (RU, ["T-72B3", "T-90M", "T-14 Armata"], ["RU_T72B3", "RU_T90M", "RU_T14"]),
    ):
        for i, (cs, rc, cost, maint, mv) in enumerate(heavy_stats):
            add(_u(fac, "HEAVY_%d" % (i + 1), names[i], icons[i], "heavy_tank", i + 1,
                   tech=techs3[i], cost=cost, maint=maint, moves=mv, cs=cs, rc=rc, range=1,
                   promo="PROMOTION_CLASS_BA_HEAVY_TANK", art="UNIT_MODERN_ARMOR",
                   abilities=[A_HEAVY] + GROUND_LINK,
                   tags=["CLASS_HEAVY_CAVALRY", "CLASS_BA_TANK", "CLASS_BA_HEAVY_TANK"],
                   ai=["UNITAI_COMBAT", "UNITTYPE_MELEE", "UNITTYPE_CAVALRY", "UNITTYPE_LAND_COMBAT"],
                   upgrade=("UNIT_BA_%s_HEAVY_%d" % ("US" if fac == USA else "RU", i + 2)) if i < 2 else None))

    for fac, names, icons in (
        (USA, ["M551 Sheridan", "M8 AGS", "M10 Booker"], ["US_SHERIDAN", "US_M8AGS", "US_BOOKER"]),
        (RU, ["PT-76B", "2S25 Sprut-SD", "2S25M Sprut-SDM1"], ["RU_PT76", "RU_SPRUT_SD", "RU_SPRUT_SDM"]),
    ):
        for i, (cs, rc, cost, maint, mv) in enumerate(light_stats):
            add(_u(fac, "LIGHT_%d" % (i + 1), names[i], icons[i], "light_tank", i + 1,
                   tech=techs3[i], cost=cost, maint=maint, moves=mv, cs=cs, rc=rc, range=1, sight=3,
                   promo="PROMOTION_CLASS_BA_LIGHT_TANK", art="UNIT_TANK",
                   abilities=[A_LIGHT] + GROUND_LINK,
                   tags=["CLASS_LIGHT_CAVALRY", "CLASS_BA_TANK", "CLASS_BA_LIGHT_TANK"],
                   ai=["UNITAI_COMBAT", "UNITAI_EXPLORE", "UNITTYPE_MELEE", "UNITTYPE_CAVALRY", "UNITTYPE_LAND_COMBAT"],
                   upgrade=("UNIT_BA_%s_LIGHT_%d" % ("US" if fac == USA else "RU", i + 2)) if i < 2 else None))

    for fac, names, icons in (
        (USA, ["M2A2 Bradley", "M2A3 Bradley", "M2A4 Bradley"], ["US_BRADLEY_A2", "US_BRADLEY_A3", "US_BRADLEY_FIST"]),
        (RU, ["BMP-1", "BMP-2", "BMP-3"], ["RU_BMP1", "RU_BMP2", "RU_BMP3"]),
    ):
        for i, (cs, rc, cost, maint, mv) in enumerate(arm_stats):
            add(_u(fac, "ARMORED_%d" % (i + 1), names[i], icons[i], "armored", i + 1,
                   tech=techs3[i], cost=cost, maint=maint, moves=mv, cs=cs, rc=rc, range=1,
                   promo="PROMOTION_CLASS_BA_ARMORED", art="UNIT_MECHANIZED_INFANTRY",
                   abilities=[A_ARMORED, A_INFANTRY_SCREEN] + GROUND_LINK,
                   tags=["CLASS_HEAVY_CAVALRY", "CLASS_BA_TANK", "CLASS_BA_ARMORED_VEHICLE"],
                   ai=["UNITAI_COMBAT", "UNITTYPE_MELEE", "UNITTYPE_CAVALRY", "UNITTYPE_LAND_COMBAT"],
                   upgrade=("UNIT_BA_%s_ARMORED_%d" % ("US" if fac == USA else "RU", i + 2)) if i < 2 else None))

    # =============================================================== INFANTRY LINE
    inf_stats = [(75, 430, 6, 2), (88, 650, 8, 3)]
    inf_techs = ["TECH_REPLACEABLE_PARTS", "TECH_SATELLITES"]
    for fac, names, icons, arts in (
        (USA, ["US Army Riflemen", "US Marines"], ["US_CAV_RIFLEMEN", "US_MARINES"], ["UNIT_INFANTRY", "UNIT_INFANTRY"]),
        (RU, ["Motostrelki", "VDV Air Assault"], ["RU_MOTOSTRELKI", "RU_VDV_ASAULT"], ["UNIT_INFANTRY", "UNIT_INFANTRY"]),
    ):
        for i, (cs, cost, maint, mv) in enumerate(inf_stats):
            add(_u(fac, "INF_%d" % (i + 1), names[i], icons[i], "infantry", i + 1,
                   tech=inf_techs[i], cost=cost, maint=maint, moves=mv, cs=cs,
                   promo="PROMOTION_CLASS_BA_INFANTRY", art=arts[i],
                   abilities=[A_ARMOR_SUPPORT],
                   tags=["CLASS_MELEE", "CLASS_BA_INFANTRY"],
                   ai=["UNITAI_COMBAT", "UNITAI_EXPLORE", "UNITTYPE_MELEE", "UNITTYPE_LAND_COMBAT"],
                   upgrade=("UNIT_BA_%s_INF_2" % ("US" if fac == USA else "RU")) if i == 0 else None))

    # =============================================================== SPECIAL FORCES
    spec_stats = [(64, 76, 2, 520, 7, 3), (74, 86, 2, 620, 8, 3)]
    spec_techs = ["TECH_PLASTICS", "TECH_ROBOTICS"]
    for fac, names, icons in (
        (USA, ["Green Berets", "Delta Force"], ["US_GREEN_BERETS", "US_DELTA_FORCE"]),
        (RU, ["Spetsnaz GRU", "Spetsnaz Alpha"], ["RU_SPECNAZ_GRU", "RU_SPECNAZ_ALPHA"]),
    ):
        for i, (cs, rc, rng, cost, maint, mv) in enumerate(spec_stats):
            add(_u(fac, "SPEC_%d" % (i + 1), names[i], icons[i], "specops", i + 1,
                   tech=spec_techs[i], cost=cost, maint=maint, moves=mv, cs=cs, rc=rc, range=rng, sight=3,
                   promo="PROMOTION_CLASS_RECON", art="UNIT_SPEC_OPS",
                   abilities=[A_ARMOR_SUPPORT] + GROUND_LINK,
                   tags=["CLASS_RECON", "CLASS_PARADROP", "CLASS_SNIPER", "CLASS_STEALTH",
                         "CLASS_REVEAL_STEALTH", "CLASS_BA_INFANTRY", "CLASS_BA_RECON"],
                   ai=["UNITAI_COMBAT", "UNITAI_EXPLORE", "UNITTYPE_RANGED", "UNITTYPE_LAND_COMBAT"],
                   upgrade=("UNIT_BA_%s_SPEC_2" % ("US" if fac == USA else "RU")) if i == 0 else None))

    # =============================================================== RANGED: MACHINE GUN TEAMS
    # Modern/Atomic/Information ranged line (vanilla Ranged promotion class, Range 2).
    mg_stats = [(55, 78, 440, 5), (65, 88, 520, 6), (74, 98, 610, 7)]  # cs, rc, cost, maint
    mg_techs = ["TECH_REPLACEABLE_PARTS", "TECH_ADVANCED_BALLISTICS", "TECH_ROBOTICS"]
    for fac, names, icons in (
        (USA, ["M60 Machine Gun Team", "M240 Machine Gun Team", "M250 NGSW-AR Team"], ["US_MECH_MMG"] * 3),
        (RU, ["PKM Machine Gun Team", "PKP Pecheneg Team", "Kord Machine Gun Team"], ["RU_PKP"] * 3),
    ):
        for i, (cs, rc, cost, maint) in enumerate(mg_stats):
            add(_u(fac, "MG_%d" % (i + 1), names[i], icons[i], "mg", i + 1,
                   tech=mg_techs[i], cost=cost, maint=maint, moves=2, cs=cs, rc=rc, range=2,
                   promo="PROMOTION_CLASS_RANGED", art="UNIT_MACHINE_GUN",
                   abilities=[A_INFO_MG, A_ARMOR_SUPPORT] + GROUND_LINK,
                   tags=["CLASS_RANGED", "CLASS_BA_INFANTRY"],
                   ai=["UNITAI_COMBAT", "UNITTYPE_RANGED", "UNITTYPE_LAND_COMBAT"],
                   upgrade=("UNIT_BA_%s_MG_%d" % ("US" if fac == USA else "RU", i + 2)) if i < 2 else None))

    # =============================================================== ATGM TEAMS
    atgm = [(52, 76, 400, 4, 2), (62, 88, 520, 5, 2)]
    at_techs = ["TECH_CHEMISTRY", "TECH_COMPOSITES"]
    for fac, names, icons, arts in (
        (USA, ["Javelin Team", "TOW Team"], ["US_JAVELIN", "US_TOW2"], ["UNIT_AT_CREW", "UNIT_MODERN_AT"]),
        (RU, ["Metis Team", "Kornet Team"], ["RU_METIS", "RU_KORNET"], ["UNIT_AT_CREW", "UNIT_MODERN_AT"]),
    ):
        for i, (cs, rc, cost, maint, mv) in enumerate(atgm):
            add(_u(fac, "ATGM_%d" % (i + 1), names[i], icons[i], "atgm", i + 1,
                   tech=at_techs[i], cost=cost, maint=maint, moves=mv, cs=cs, rc=rc, range=1,
                   promo="PROMOTION_CLASS_SUPPORT", art=arts[i],
                   abilities=[A_ATGM, A_ARMOR_SUPPORT] + GROUND_LINK,
                   tags=["CLASS_BA_INFANTRY"], ai=["UNITAI_EXPLORE", "UNITAI_COMBAT", "UNITTYPE_ANTI_CAVALRY", "UNITTYPE_LAND_COMBAT"],
                   upgrade=("UNIT_BA_%s_ATGM_2" % ("US" if fac == USA else "RU")) if i == 0 else None))

    # =============================================================== SHORAD (short range AA)
    shorad = [(58, 70, 92, 460, 5, 3), (66, 80, 108, 580, 6, 3)]
    aa_techs = ["TECH_ADVANCED_BALLISTICS", "TECH_GUIDANCE_SYSTEMS"]
    for fac, names, icons in (
        (USA, ["M163 PIVADS", "MADIS"], ["US_PIVADS", "US_MADIS"]),
        (RU, ["ZSU-23-4 Shilka", "2K22 Tunguska"], ["RU_ZSU_23_4", "RU_TUNGUSKA"]),
    ):
        for i, (cs, rc, aa, cost, maint, mv) in enumerate(shorad):
            extra = [A_RU_DOCTRINE] if fac == RU else []
            add(_u(fac, "SHORAD_%d" % (i + 1), names[i], icons[i], "shorad", i + 1,
                   tech=aa_techs[i], cost=cost, maint=maint, moves=mv, cs=cs, rc=rc, range=1, aa=aa,
                   promo="PROMOTION_CLASS_SUPPORT", art=("UNIT_ANTIAIR_GUN" if i == 0 else "UNIT_MOBILE_SAM"), target_air=True,
                   abilities=[A_SHORAD, A_INFO_SAM] + extra + GROUND_LINK,
                   tags=["CLASS_ANTI_AIR", "CLASS_SUPPORT"],
                   ai=["UNITTYPE_SIEGE_ALL", "UNITTYPE_SIEGE_SUPPORT"],
                   upgrade=("UNIT_BA_%s_SHORAD_2" % ("US" if fac == USA else "RU")) if i == 0 else None))

    # =============================================================== SAM (long range AA)
    sam = [(40, 105, 3, 500, 5), (45, 125, 4, 620, 6)]
    for fac, names, icons in (
        (USA, ["Patriot PAC-2", "Patriot PAC-3 MSE"], ["US_PATRIOT_PAC2", "US_PATRIOT_MSE"]),
        (RU, ["S-300V4", "S-400 Triumf"], ["RU_S300V", "RU_S400"]),
    ):
        for i, (cs, aa, rng, cost, maint) in enumerate(sam):
            extra = [A_RU_DOCTRINE] if fac == RU else []
            add(_u(fac, "SAM_%d" % (i + 1), names[i], icons[i], "sam", i + 1,
                   tech=aa_techs[i], cost=cost, maint=maint, moves=2, cs=cs, aa=aa, range=rng, sight=3 + i,
                   promo="PROMOTION_CLASS_SUPPORT", art="UNIT_MOBILE_SAM", target_air=True,
                   abilities=[A_INFO_SAM] + extra, tags=["CLASS_ANTI_AIR", "CLASS_SUPPORT"],
                   ai=["UNITTYPE_SIEGE_ALL", "UNITTYPE_SIEGE_SUPPORT"],
                   upgrade=("UNIT_BA_%s_SAM_2" % ("US" if fac == USA else "RU")) if i == 0 else None))

    # =============================================================== SPG (tube artillery)
    # SPG = single-target specialist (full Bombard, move & fire); MLRS = area barrage, half Bombard + Siege Setup.
    spg = [(58, 100, 2, 450, 6, 2), (66, 116, 2, 560, 7, 3), (72, 134, 3, 660, 8, 3)]
    art_techs3 = ["TECH_STEEL", "TECH_COMBINED_ARMS", "TECH_GUIDANCE_SYSTEMS"]
    for fac, names, icons in (
        (USA, ["M109A6 Paladin", "M109A7 Paladin", "M1299 ERCA"], ["US_M109_PALADIN", "US_M109_PALADIN", "US_M109_IRON_THUNDER"]),
        (RU, ["2S3 Akatsiya", "2S19 Msta-S", "2S35 Koalitsiya-SV"], ["RU_2S3_AKACIYA", "RU_MSTA", "RU_Koalitsiya"]),
    ):
        for i, (cs, bmb, rng, cost, maint, mv) in enumerate(spg):
            add(_u(fac, "SPG_%d" % (i + 1), names[i], icons[i], "spg", i + 1,
                   tech=art_techs3[i], cost=cost, maint=maint, moves=mv, cs=cs, bombard=bmb, range=rng,
                   promo="PROMOTION_CLASS_SIEGE", art="UNIT_ARTILLERY",
                   abilities=[A_INFO_SPG] + GROUND_LINK, tags=["CLASS_SIEGE", "CLASS_BA_ARTILLERY"],
                   ai=["UNITAI_COMBAT", "UNITTYPE_LAND_COMBAT", "UNITTYPE_RANGED", "UNITTYPE_SIEGE"],
                   upgrade=("UNIT_BA_%s_SPG_%d" % ("US" if fac == USA else "RU", i + 2)) if i < 2 else None))

    # =============================================================== MLRS (rocket artillery)
    mlrs = [(54, 46, 3, 470, 6, 2), (62, 52, 3, 580, 7, 3), (70, 59, 4, 680, 8, 3)]
    for fac, names, icons in (
        (USA, ["M270 MLRS", "M270A1 MLRS", "M270A2 GMLRS"], ["US_M270A1", "US_M270A1", "US_M270A2"]),
        (RU, ["BM-21 Grad", "BM-30 Smerch", "9K512 Uragan-1M"], ["RU_BM_21", "RU_BM_30", "RU_URAGAN_1M"]),
    ):
        for i, (cs, bmb, rng, cost, maint, mv) in enumerate(mlrs):
            if fac == RU:  # Integrated Air Defense doctrine: cheaper rocket artillery (-20%)
                cost = int(round(cost * 0.8 / 5.0)) * 5
            add(_u(fac, "MLRS_%d" % (i + 1), names[i], icons[i], "mlrs", i + 1,
                   tech=art_techs3[i], cost=cost, maint=maint, moves=mv, cs=cs, bombard=bmb, range=rng,
                   promo="PROMOTION_CLASS_SIEGE", art="UNIT_ROCKET_ARTILLERY",
                   abilities=[A_INFO_MLRS] + AERIAL_LINK,
                   tags=["CLASS_SIEGE", "CLASS_SIEGE_SETUP", "CLASS_BA_ARTILLERY"],
                   ai=["UNITAI_COMBAT", "UNITTYPE_LAND_COMBAT", "UNITTYPE_RANGED", "UNITTYPE_SIEGE"],
                   upgrade=("UNIT_BA_%s_MLRS_%d" % ("US" if fac == USA else "RU", i + 2)) if i < 2 else None))

    # =============================================================== RECON / DRONES
    for fac, name, icon in ((USA, "Humvee GMV", "US_HUMVEE_GMV"), (RU, "GAZ Tigr", "RU_GAZ_TIGR")):
        add(_u(fac, "RECON_1", name, icon, "recon", 1, tech="TECH_FLIGHT", cost=360, maint=4,
               moves=4, cs=46, sight=4, promo="PROMOTION_CLASS_RECON", art="UNIT_SUPPLY_CONVOY",
               abilities=[A_INFO_RECON], tags=["CLASS_RECON", "CLASS_REVEAL_STEALTH", "CLASS_BA_RECON", "CLASS_BA_DRONE_T1"],
               ai=["UNITAI_EXPLORE", "UNITTYPE_SIEGE_SUPPORT"],
               upgrade="UNIT_BA_%s_DRONE_2" % ("US" if fac == USA else "RU")))
    drones = [(2, "TECH_COMPUTERS", 35, 62, 3, 420, 5, 5, "US_MQ_8", "RU_FORPOST", "MQ-8 Fire Scout", "Forpost-R"),
              (3, "TECH_COMPOSITES", 42, 82, 4, 520, 6, 6, "US_MQ_9", "RU_ORION", "MQ-9 Reaper", "Orion")]
    for tier, tech, cs, rc, rng, cost, maint, sight, ius, iru, nus, nru in drones:
        for fac, nm, ic in ((USA, nus, ius), (RU, nru, iru)):
            add(_u(fac, "DRONE_%d" % tier, nm, ic, "drone", tier, tech=tech, cost=cost, maint=maint,
                   moves=3, cs=cs, rc=rc, range=rng, sight=sight, res="ALUMINUM",
                   promo="PROMOTION_CLASS_RECON", art="UNIT_DRONE", target_air=True,
                   abilities=[A_INFO_DRONE, A_DRONE_WEAK] + GROUND_LINK,
                   tags=["CLASS_RECON", "CLASS_REVEAL_STEALTH", "CLASS_BA_RECON", "CLASS_BA_DRONE",
                         "CLASS_BA_DRONE_T%d" % tier],
                   ai=["UNITAI_EXPLORE", "UNITAI_COMBAT", "UNITTYPE_RANGED", "UNITTYPE_SIEGE_SUPPORT"],
                   upgrade=("UNIT_BA_%s_DRONE_3" % ("US" if fac == USA else "RU")) if tier == 2 else None))

    # =============================================================== HELICOPTERS
    heli = [(82, 92, 560, 7), (94, 106, 660, 8)]
    heli_techs = ["TECH_SYNTHETIC_MATERIALS", "TECH_ROBOTICS"]
    for fac, names, icons in (
        (USA, ["AH-64D Apache", "AH-64E Guardian"], ["US_AH64_APACHE", "US_AH64_LONGBOW"]),
        (RU, ["Mi-24P", "Ka-52 Alligator"], ["RU_MI24_P", "RU_KA52"]),
    ):
        for i, (cs, rc, cost, maint) in enumerate(heli):
            add(_u(fac, "HELI_%d" % (i + 1), names[i], icons[i], "heli", i + 1,
                   tech=heli_techs[i], cost=cost, maint=maint, moves=4, sight=3, cs=cs, rc=rc, range=1,
                   res="ALUMINUM", promo="PROMOTION_CLASS_LIGHT_CAVALRY", art="UNIT_HELICOPTER",
                   abilities=[A_INFO_HELI] + GROUND_LINK,
                   tags=["CLASS_HELICOPTER", "CLASS_LIGHT_CAVALRY", "CLASS_BA_HELI"],
                   ai=["UNITAI_COMBAT", "UNITAI_EXPLORE", "UNITTYPE_CAVALRY", "UNITTYPE_LAND_COMBAT"],
                   upgrade=("UNIT_BA_%s_HELI_2" % ("US" if fac == USA else "RU")) if i == 0 else None))

    # =============================================================== FIGHTERS & BOMBERS
    fig = [(100, 100, 5, 520, 7, 8), (110, 112, 6, 650, 8, 10)]
    air_techs = ["TECH_ADVANCED_FLIGHT", "TECH_LASERS"]
    air_kw = dict(domain="DOMAIN_AIR", form="FORMATION_CLASS_AIR", res="ALUMINUM",
                  promo="PROMOTION_CLASS_AIR_FIGHTER", art="UNIT_JET_FIGHTER",
                  target_air=True, district="DISTRICT_AERODROME", stackable=True)
    for fac, names, icons in (
        (USA, ["F-15C Eagle", "F-22 Raptor"], ["US_F15C", "US_F22"]),
        (RU, ["MiG-29SMT", "Su-57 Felon"], ["RU_MIG29", "RU_SU57"]),
    ):
        for i, (cs, rc, rng, cost, maint, mv) in enumerate(fig):
            if fac == USA:  # Air-Ground Task Force doctrine: +1 range
                rng += 1
            add(_u(fac, "FIGHTER_%d" % (i + 1), names[i], icons[i], "fighter", i + 1,
                   tech=air_techs[i], cost=cost, maint=maint, moves=mv, sight=4 + i, cs=cs, rc=rc, range=rng,
                   promo="PROMOTION_CLASS_AIR_FIGHTER", art="UNIT_JET_FIGHTER", target_air=True,
                   domain="DOMAIN_AIR", form="FORMATION_CLASS_AIR", res="ALUMINUM",
                   abilities=AERIAL_LINK, tags=["CLASS_AIRCRAFT", "CLASS_AIR_FIGHTER"],
                   ai=["UNITAI_COMBAT", "UNITTYPE_AIR"], district="DISTRICT_AERODROME", stackable=True,
                   upgrade=("UNIT_BA_%s_FIGHTER_2" % ("US" if fac == USA else "RU")) if i == 0 else None))

    bmb = [(85, 112, 10, 560, 7, 10), (92, 125, 14, 700, 8, 15)]
    for fac, names, icons in (
        (USA, ["B-52H Stratofortress", "B-2 Spirit"], ["US_B52", "US_B2"]),
        (RU, ["Tu-22M3", "Tu-160 Blackjack"], ["RU_TU22M3", "RU_TU160"]),
    ):
        for i, (cs, bmbd, rng, cost, maint, mv) in enumerate(bmb):
            add(_u(fac, "BOMBER_%d" % (i + 1), names[i], icons[i], "bomber", i + 1,
                   tech="TECH_ADVANCED_FLIGHT" if i == 0 else "TECH_STEALTH_TECHNOLOGY", cost=cost, maint=maint,
                   moves=mv, sight=4, cs=cs, bombard=bmbd, range=rng,
                   promo="PROMOTION_CLASS_AIR_BOMBER", art="UNIT_JET_BOMBER", target_air=True,
                   domain="DOMAIN_AIR", form="FORMATION_CLASS_AIR", res="ALUMINUM",
                   abilities=AERIAL_LINK, tags=["CLASS_AIRCRAFT", "CLASS_AIR_BOMBER"],
                   ai=["UNITAI_COMBAT", "UNITTYPE_AIR_SIEGE"], district="DISTRICT_AERODROME", stackable=True,
                   upgrade=("UNIT_BA_%s_BOMBER_2" % ("US" if fac == USA else "RU")) if i == 0 else None))

    # =============================================================== CONVENTIONAL MISSILES (air-based launchers)
    mis = [(45, 102, 4, 560, 7, 4), (48, 114, 5, 640, 8, 5), (52, 132, 7, 900, 9, 5)]
    mis_techs = ["TECH_RADIO", "TECH_ROCKETRY", "TECH_ROBOTICS"]
    for fac, names, icons in (
        (USA, ["MGM-140 ATACMS Battery", "M142 HIMARS (ATACMS)", "M142 HIMARS (PrSM)"], ["US_M270A2", "US_HIMARS", "US_HIMARS"]),
        (RU, ["9K79 Tochka-U", "9K720 Iskander-M", "9K720 Iskander-K"], ["RU_TOCHKA", "RU_ISKANDER_K", "RU_ISKANDER_K"]),
    ):
        for i, (cs, bmb, rng, cost, maint, mv) in enumerate(mis):
            add(_u(fac, "MISSILE_%d" % (i + 1), names[i], icons[i], "missile", i + 1,
                   tech=mis_techs[i], cost=cost, maint=maint, moves=mv, sight=2 + (1 if i == 2 else 0),
                   cs=cs, bombard=bmb, range=rng,
                   promo="PROMOTION_CLASS_BA_MISSILE", art="UNIT_ROCKET_ARTILLERY", target_air=False,
                   domain="DOMAIN_AIR", form="FORMATION_CLASS_AIR", res="OIL", abilities=[A_INFO_MISSILE] + AERIAL_LINK,
                   tags=["CLASS_BA_MISSILE"], ai=["UNITAI_COMBAT", "UNITTYPE_AIR_SIEGE"],
                   district="DISTRICT_AERODROME", stackable=True,
                   upgrade=("UNIT_BA_%s_MISSILE_%d" % ("US" if fac == USA else "RU", i + 2)) if i < 2 else None))

    for u in U:
        if u.get("district"):
            u.setdefault("district", "DISTRICT_AERODROME")
    return U


UNITS = build_roster()

if __name__ == "__main__":
    us = [u for u in UNITS if u["faction"] == USA]
    ru = [u for u in UNITS if u["faction"] == RU]
    print("total %d (US %d, RU %d)" % (len(UNITS), len(us), len(ru)))
    for u in UNITS[:6]:
        print(u["id"], u["name"], u["role"], u["tier"], u["cs"], u["rc"])
