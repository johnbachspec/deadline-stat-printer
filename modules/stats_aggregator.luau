-- modules/stats_aggregator.luau
-- Turns raw profile statistics into one combined per-weapon table:
-- merges legacy aliases, attaches use time, and adds a row for kills the
-- game never attributed to a weapon.
--
-- Profile weapon entries have: kills, deaths_with, deaths_from, experience,
-- rounds_fired (plus attachment/camo tables). There is no hit count.
-- deaths_with is incremented for EVERY weapon carried at death (all slots),
-- not just the equipped one.

local Aggregator = {}

local FIELDS = { "kills", "deaths_with", "deaths_from", "experience", "rounds_fired" }

local function empty()
    return { kills = 0, deaths_with = 0, deaths_from = 0, experience = 0, rounds_fired = 0, use_time = 0 }
end

local function add_into(target, data, use_time)
    for _, field in ipairs(FIELDS) do
        local val = type(data) == "table" and data[field] or 0
        local cur = target[field] or 0
        target[field] = cur + (tonumber(val) or 0)
    end
    target.use_time = target.use_time + (tonumber(use_time) or 0)
end

function Aggregator.combine_weapon_stats(profile_stats, weapon_data)
    local raw_stats = (profile_stats and profile_stats.weapon) or {}
    local player_stats = (profile_stats and profile_stats.player) or {}
    local use_times = player_stats.weapon_use_time or {}

    local combined = {}
    local function row(id)
        local existing = combined[id]
        if not existing then
            existing = empty()
            combined[id] = existing
        end
        return existing
    end

    for id, data in pairs(raw_stats) do
        local canonical_id = weapon_data.ALIASES[id] or id
        add_into(row(canonical_id), data, use_times[id])
    end

    -- Items with use time but no stats entry (e.g. a smoke never carried at death).
    for id, seconds in pairs(use_times) do
        if not raw_stats[id] then
            local canonical_id = weapon_data.ALIASES[id] or id
            add_into(row(canonical_id), nil, seconds)
        end
    end

    local attributed = 0
    for _, data in pairs(combined) do
        attributed = attributed + data.kills
    end

    local missing = (tonumber(player_stats.total_kills) or 0) - attributed
    if missing > 0 then
        row(weapon_data.UNATTRIBUTED_ID).kills = row(weapon_data.UNATTRIBUTED_ID).kills + missing
    end

    return combined
end

-- Totals across ALL weapons, independent of any table filter.
function Aggregator.account_totals(combined)
    local totals = { use_time = 0, rounds_fired = 0 }
    for _, data in pairs(combined) do
        totals.use_time = totals.use_time + data.use_time
        totals.rounds_fired = totals.rounds_fired + data.rounds_fired
    end
    return totals
end

-- Counts dense arrays with # and dictionary sets ({ id = true }) by truthy values.
local function count_entries(items)
    if type(items) ~= "table" then return 0 end
    local n = #items
    if n > 0 then return n end
    for _, owned in pairs(items) do
        if owned then n = n + 1 end
    end
    return n
end

-- Counts of owned weapons, attachments, camos and tape items.
-- owned_camo is weapon -> camo -> true (older profiles: weapon -> list of camos).
function Aggregator.collection(profile_stats)
    local player_stats = (profile_stats and profile_stats.player) or {}
    local counts = {
        weapons = count_entries(player_stats.owned_weapons),
        attachments = 0,
        camos = 0,
        tape_designs = 0,
        tape_generators = 0,
        tape_slots = 0,
    }
    for _, data in pairs((profile_stats and profile_stats.weapon) or {}) do
        counts.attachments = counts.attachments + count_entries(data.owned_attachments)
        for _, camos in pairs(data.owned_camo or {}) do
            counts.camos = counts.camos + count_entries(camos)
        end
        counts.tape_designs = counts.tape_designs + count_entries(data.owned_tape_designs)
        counts.tape_generators = counts.tape_generators + count_entries(data.owned_tape_generators)
        counts.tape_slots = counts.tape_slots + (tonumber(data.tape_slots) or 0)
    end
    return counts
end

return Aggregator
