-- ============================================================================
-- modernCIV gameplay script (PC mod; experimental, best-effort)
-- MLRS rocket barrage:
--   * When a BA MLRS battery attacks, the target tile and its six neighbours
--     are marked as burning (3 turns, stored on the plots / Game properties).
--   * Units in the blast ring (other than the primary defender) take splash
--     damage (20% max HP); armoured BA vehicles/tanks and all air units are
--     immune, matching the design (armour + aircraft ignore the barrage burn).
--   * Burning ground is shown with floating text each turn and damages
--     non-armoured units standing on it (12% max HP per turn).
--   * Stores the reload turn on the MLRS unit (BA_MLRS_RELOAD_TURN).
-- All handlers are wrapped in pcall so a missing API cannot break game load.
-- ============================================================================

local BURN_LIST_PROP = "BA_BURN_PLOT_LIST"
local RELOAD_PROP = "BA_MLRS_RELOAD_TURN"
local BURN_TURNS = 3
local BURN_DAMAGE_PCT = 0.12
local SPLASH_DAMAGE_PCT = 0.20

local function log(msg)
    print("[modernCIV] " .. tostring(msg));
end

local function unitTypeName(unit)
    if unit == nil then return nil end
    local ok, res = pcall(function()
        local info = GameInfo.Units[unit:GetType()];
        if info ~= nil then return info.UnitType end
        return nil;
    end);
    if ok then return res end
    return nil;
end

local function isMLRS(ut)
    if ut == nil then return false end
    return string.find(ut, "_MLRS_", 1, true) ~= nil;
end

local function isArmouredOrAir(unit)
    local ut = unitTypeName(unit);
    if ut == nil then return false end
    if string.find(ut, "_HEAVY_", 1, true) ~= nil then return true end
    if string.find(ut, "_LIGHT_", 1, true) ~= nil then return true end
    if string.find(ut, "_ARMORED_", 1, true) ~= nil then return true end
    local ok, dom = pcall(function()
        local info = GameInfo.Units[unit:GetType()];
        if info ~= nil then return info.Domain end
        return "";
    end);
    if ok and dom == "DOMAIN_AIR" then return true end
    return false;
end

local function snapshotUnits(list)
    local out = {};
    if list ~= nil then
        for i, u in ipairs(list) do
            if u ~= nil then out[#out + 1] = u end
        end
    end
    return out;
end

local function unitsOnPlot(plot)
    local ok, res = pcall(function()
        if Units ~= nil and Units.GetUnitsInPlot ~= nil then
            return Units.GetUnitsInPlot(plot);
        end
        return nil;
    end);
    if ok and res ~= nil then return snapshotUnits(res) end
    return {};
end

local function getBurnTable()
    local t = nil;
    pcall(function() t = Game:GetProperty(BURN_LIST_PROP) end);
    if type(t) ~= "table" then t = {} end
    return t;
end

local function saveBurnTable(t)
    pcall(function() Game:SetProperty(BURN_LIST_PROP, t) end);
end

local function damageUnit(unit, pct)
    if unit == nil then return end
    local ok, err = pcall(function()
        local maxd = unit:GetMaxDamage();
        if maxd == nil or maxd <= 0 then return end
        local dmg = math.max(1, math.floor(maxd * pct));
        unit:ChangeDamage(dmg);
        if unit:GetDamage() ~= nil and unit:GetDamage() >= maxd then
            if UnitManager ~= nil and UnitManager.Kill ~= nil then
                UnitManager.Kill(unit, false);
            end
        end
    end);
    if not ok then log("damageUnit: " .. tostring(err)) end
end

local function floatingText(plot, text)
    pcall(function()
        if plot ~= nil and Game.AddWorldViewText ~= nil then
            Game.AddWorldViewText(0, text, plot:GetX(), plot:GetY());
        end
    end);
end

-- Called after combat: (attackerPlayerID, attackerUnitID, defenderPlayerID, defenderUnitID,
--                        attackerDistrictID, defenderDistrictID)
local function OnCombatOccurred(attackerPlayerID, attackerUnitID, defenderPlayerID, defenderUnitID, attackerDistrictID, defenderDistrictID)
    local ok, err = pcall(function()
        if attackerPlayerID == nil or attackerUnitID == nil then return end
        local attacker = UnitManager.GetUnit(attackerPlayerID, attackerUnitID);
        if attacker == nil then return end
        if not isMLRS(unitTypeName(attacker)) then return end

        local targetPlot = nil;
        if defenderPlayerID ~= nil and defenderPlayerID >= 0 and defenderUnitID ~= nil and defenderUnitID >= 0 then
            local du = UnitManager.GetUnit(defenderPlayerID, defenderUnitID);
            if du ~= nil then targetPlot = Map.GetPlot(du:GetX(), du:GetY()) end
        end
        if targetPlot == nil and defenderPlayerID ~= nil and defenderPlayerID >= 0 and defenderDistrictID ~= nil and defenderDistrictID >= 0 then
            local pPlayer = Players[defenderPlayerID];
            if pPlayer ~= nil then
                local d = nil;
                pcall(function() d = pPlayer:GetDistricts():FindID(defenderDistrictID) end);
                if d ~= nil then targetPlot = Map.GetPlot(d:GetX(), d:GetY()) end
                if targetPlot == nil then
                    pcall(function()
                        local c = pPlayer:GetCities():FindID(defenderDistrictID);
                        if c ~= nil then targetPlot = Map.GetPlot(c:GetX(), c:GetY()) end
                    end);
                end
            end
        end
        if targetPlot == nil then
            targetPlot = Map.GetPlot(attacker:GetX(), attacker:GetY());
        end
        if targetPlot == nil then return end

        local tx, ty, tidx = targetPlot:GetX(), targetPlot:GetY(), targetPlot:GetIndex();
        local burn = getBurnTable();
        for dy = -1, 1 do
            for dx = -1, 1 do
                local p = Map.GetPlot(tx + dx, ty + dy);
                if p ~= nil then
                    local pid = p:GetIndex();
                    if Map.GetPlotDistance(tidx, pid) <= 1 then
                        burn[pid] = BURN_TURNS;
                        local list = unitsOnPlot(p);
                        for _, u in ipairs(list) do
                            if u ~= attacker then
                                local skip = false;
                                if defenderUnitID ~= nil and defenderUnitID >= 0 then
                                    local okid, uid = pcall(function() return u:GetID() end);
                                    if okid and uid == defenderUnitID then skip = true end
                                end
                                if not skip and not isArmouredOrAir(u) then
                                    damageUnit(u, SPLASH_DAMAGE_PCT);
                                end
                            end
                        end
                        floatingText(p, "Rocket barrage - burning ground");
                    end
                end
            end
        end
        saveBurnTable(burn);
        local turn = 0;
        pcall(function() turn = Game.GetCurrentGameTurn() end);
        pcall(function() attacker:SetProperty(RELOAD_PROP, turn + 1) end);
        log("MLRS barrage at " .. tostring(tx) .. "," .. tostring(ty));
    end);
    if not ok then log("OnCombatOccurred: " .. tostring(err)) end
end

local function OnGameTurnStarted()
    local ok, err = pcall(function()
        local burn = getBurnTable();
        local nextBurn = {};
        local affected = {};
        for pid, turns in pairs(burn) do
            affected[#affected + 1] = pid;
        end
        for _, pid in ipairs(affected) do
            local turns = burn[pid];
            local plot = nil;
            pcall(function() plot = Map.GetPlotByIndex(pid) end);
            if plot ~= nil and turns ~= nil and turns > 0 then
                local list = unitsOnPlot(plot);
                for _, u in ipairs(list) do
                    if not isArmouredOrAir(u) then
                        damageUnit(u, BURN_DAMAGE_PCT);
                    end
                end
                floatingText(plot, "Burning ground (" .. tostring(turns) .. " turns left)");
                turns = turns - 1;
                if turns > 0 then nextBurn[pid] = turns end
            end
        end
        saveBurnTable(nextBurn);
    end);
    if not ok then log("OnGameTurnStarted: " .. tostring(err)) end
end

local function Initialize()
    if GameEvents ~= nil then
        if GameEvents.OnCombatOccurred ~= nil then
            pcall(function() GameEvents.OnCombatOccurred.Add(OnCombatOccurred) end);
        end
        if GameEvents.OnGameTurnStarted ~= nil then
            pcall(function() GameEvents.OnGameTurnStarted.Add(OnGameTurnStarted) end);
        end
    end
    log("ModernCIV gameplay script loaded");
end

local ok, err = pcall(Initialize);
if not ok then log("Initialize: " .. tostring(err)) end
