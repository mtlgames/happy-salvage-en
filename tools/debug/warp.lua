-- Debug warp for Happy Salvage (Disc 1, SLPS-02821).
-- From a cold boot, clears boot MC prompts and OP movie, reaches the safe Title Screen (Mode 5),
-- then warps into any scene, menu, shop, encyclopedia entry, salvage dive, or ending.
--
--   emu.py build/happy_en.cue --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='prologue'" --frames 3600 --debugger --sheet
--   options: --var GOD=1 (pin salvage oxygen=1000), --var FAST=1 (max money, tools, encyclopedia)
--   --var SIGNS=1 shows every sprite of the current map, also the name plates that wait for the player to stand near
--   (SIGNS=2: one sprite for each of STEPS, for the world map, whose plates share one place; SIGNS=3: also on the maps whose
--   records are not numbered in order, backgrounds included)
--   --var FLAGS=1 sets every FLAG_ON flag (bonus pages open); --var MAP=6002 opens that map where the event opens another
--   --var POKE={{address,value},..} writes 32-bit words once the game has started (FLAG_ON <word> <bit>: 0x800ED3B8 + 4 * word)
--   --var PARTNER=1..6 is who the salvage results are for
--   tools/tour.py sets STEPS={{wait,"button"},..} and STEP_SHOTS=1: a shot before each press ("-" only shoots), then stop
--   scene_states.py regen passes SCENE_FLAG / SCENE_VAL (RAM byte proving the scene is reached).

local function peek(a) return PCSX.getMemPtr()[a % 0x200000] end
local function poke(a, v) PCSX.getMemPtr()[a % 0x200000] = v % 256 end
local function peek16(a)
  local m = PCSX.getMemPtr(); local o = a % 0x200000
  return m[o] + m[o + 1] * 256
end
local function peek32(a)
  local m = PCSX.getMemPtr(); local o = a % 0x200000
  return m[o] + m[o + 1] * 256 + m[o + 2] * 65536 + m[o + 3] * 16777216
end
local function poke16(a, v)
  local m = PCSX.getMemPtr(); local o = a % 0x200000
  m[o] = v % 256
  m[o + 1] = math.floor(v / 256) % 256
end
local function poke32(a, v)
  local m = PCSX.getMemPtr(); local o = a % 0x200000
  m[o] = v % 256
  m[o + 1] = math.floor(v / 256) % 256
  m[o + 2] = math.floor(v / 65536) % 256
  m[o + 3] = math.floor(v / 16777216) % 256
end

local function unlock_all_items()
  -- Inventory 0 (player held, 0x800DCBC8: byte +2 = encyclopedia discovered, +3 = qty)
  -- Inventory 3 (0x800DC9C8: byte +3 = qty)
  for i = 1, 126 do
    poke(0x800DCBC8 + i * 4 + 2, 1)
    poke(0x800DCBC8 + i * 4 + 3, 5)
    poke(0x800DC9C8 + i * 4 + 3, 1)
  end
  -- Creature encyclopedia unlock bitfield (word 50 of 0x800ED3B8 = 0x800ED480) & gallery bits (0x800DEDF8)
  poke32(0x800ED480, 0xFFFFFFFF)
  for i = 0, 31 do poke(0x800DEDF8 + i, 0xFF) end
  -- All 9 salvage tool upgrades (0x800F2CF0)
  for i = 0, 18 do poke(0x800F2CF0 + i, 5) end
  -- Air tank count/level
  poke16(0x800DCDF4, 3)
end

-- PROJECT 1: Safe screen = Title Screen (Mode 5 at 0x800BF012)
local MODE_ADDR = 0x800BF012
local TITLE_SUB = 0x800BEFD4
local EV_STATUS = 0x800DE7D0
local EV_ID     = 0x800DE7D8

-- PROJECT 2: Scenes table
-- Each entry:
--   kind: "title" | "title_menu" | "load_menu" | "event"
--   event: numeric EVENT.OUT / special event ID passed to 0x800309AC
--   status3: true for special non-file events (shops 10001..10004, save 10023) so Mode 4000 dispatches them
--   setup: optional function() called inside 0x800309AC hook right after New Game init (0x80026480)
--   steps: optional list of {wait_frames, button} executed after warp completes
local SCENES = {
  -- Title & boot menus
  title_screen = { kind = "title" },
  title_menu   = { kind = "title_menu" },
  load_menu    = { kind = "load_menu" },
  options      = { kind = "event", event = 8 },
  omake        = { kind = "event", event = 9, setup = unlock_all_items },

  -- In-game menu, encyclopedia (both books with entries opened!), save screen
  ingame_menu        = { kind = "event", event = 10020 },
  encyclopedia_toc   = { kind = "event", event = 10020, setup = unlock_all_items,
                         steps = { {240, "circle"} } },
  encyclopedia_entry = { kind = "event", event = 10020, setup = unlock_all_items,
                         steps = { {240, "circle"}, {140, "circle"} } },
  creature_entry     = { kind = "event", event = 10020, setup = unlock_all_items,
                         steps = { {240, "down"}, {35, "circle"}, {140, "circle"} } },
  save_screen        = { kind = "event", event = 10020,
                         steps = { {240, "down"}, {35, "down"}, {35, "circle"}, {150, "circle"} } },

  -- All 3 shops (Mode 2000)
  shop_thomas = { kind = "event", event = 10001, status3 = true,
                  setup = function() poke32(0x800DCDC8, 500000); unlock_all_items() end },
  shop_muller = { kind = "event", event = 10002, status3 = true,
                  setup = function() poke32(0x800DCDC8, 500000); unlock_all_items() end },
  shop_alma   = { kind = "event", event = 10003, status3 = true,
                  setup = function() poke32(0x800DCDC8, 500000); unlock_all_items() end },

  -- Adventure dialogue, choices, narration, blueprints, CGs, endings, Game Over
  prologue        = { kind = "event", event = 10 },
  choice_prompt   = { kind = "event", event = 15331 },
  town_hub        = { kind = "event", event = 12000 },
  blueprint_pod   = { kind = "event", event = 880 },
  blueprint_med   = { kind = "event", event = 1340 },
  blueprint_large = { kind = "event", event = 4072,
                      steps = { {120, "circle"}, {35, "circle"}, {35, "circle"}, {35, "circle"}, {35, "circle"},
                                {35, "circle"}, {35, "circle"}, {35, "circle"}, {35, "circle"}, {35, "circle"},
                                {35, "circle"}, {35, "circle"}, {35, "circle"}, {35, "circle"}, {35, "circle"},
                                {35, "circle"}, {35, "circle"}, {35, "circle"}, {35, "circle"}, {35, "circle"} } },
  cg_sand_closeup = { kind = "event", event = 7100,
                      steps = { {100, "circle"}, {30, "circle"}, {30, "circle"}, {30, "circle"}, {30, "circle"},
                                {30, "circle"}, {30, "circle"}, {30, "circle"}, {30, "circle"}, {30, "circle"},
                                {30, "circle"}, {30, "circle"}, {30, "circle"}, {30, "circle"}, {30, "circle"},
                                {30, "circle"}, {30, "circle"}, {30, "circle"}, {30, "circle"}, {30, "circle"},
                                {30, "circle"}, {30, "circle"}, {30, "circle"}, {30, "circle"}, {30, "circle"},
                                {30, "circle"}, {30, "circle"}, {30, "circle"}, {30, "circle"}, {30, "circle"},
                                {30, "circle"}, {30, "circle"}, {30, "circle"}, {30, "circle"}, {30, "circle"},
                                {30, "circle"}, {30, "circle"}, {30, "circle"}, {30, "circle"}, {30, "circle"},
                                {30, "circle"}, {30, "circle"}, {30, "circle"}, {30, "circle"}, {30, "circle"},
                                {30, "circle"}, {30, "circle"}, {30, "circle"}, {30, "circle"}, {30, "circle"} } },
  ending_marina   = { kind = "event", event = 7200 },
  epilogue_happy  = { kind = "event", event = 7300 },
  gameover        = { kind = "event", event = 10035 },

  -- Underwater salvage, tool ring, and status screen (wait_stage=110 waits until seabed is reached)
  salvage_dive      = { kind = "event", event = 14120,
                        setup = function() poke32(0x800DCDC8, 50000); unlock_all_items() end },
  salvage_tool_ring = { kind = "event", event = 14120, wait_stage = 110,
                        setup = function() poke32(0x800DCDC8, 50000); unlock_all_items() end,
                        steps = { {220, "triangle"} } },
  salvage_status    = { kind = "event", event = 14120, wait_stage = 110,
                        setup = function() poke32(0x800DCDC8, 50000); unlock_all_items() end,
                        steps = { {220, "select"} } },
}

-- PROJECT 4: Opt-in cheats, applied every frame
local function cheats()
  if GOD then
    poke16(0x800F150E, 1000) -- pin salvage oxygen to 1000
  end
  if FAST then
    poke32(0x800DCDC8, 9999999)
  end
  if MAP and MAP > 6400 and MAP < 6410 then
    poke16(0x800F2D12, 1)  -- a voice page has no air to breathe: keeps the drowning routine 0x8006E060 off
  end
  if PARTNER and peek16(0x800DFB5E) == 7000 then  -- the dive's area decides whose name the results show
    poke16(0x800DFB60, 0x4F + PARTNER)  -- 1..6
  end
  if POKE and L.frame > 60 and L.frame < 500 then
    for _, p in ipairs(POKE) do poke32(p[1], p[2]) end
  end
  if FLAGS and L.frame > 200 and L.frame < 500 then  -- then stop: some of them lock the menus
    for i = 0, FLAGS > 1 and FLAGS or 45 do poke32(0x800ED3B8 + 4 * i, 0xFFFFFFFF) end -- FLAG_ON <word> <bit>, read by 0x80041BE4
  end
end

local warped = SCENE == nil or SCENE == ""
local spec = not warped and SCENES[SCENE] or nil
if spec and EVENT_ID then spec.event = EVENT_ID end
if spec and STEPS then spec.steps = STEPS end
if not warped and not spec then error("warp.lua: no scene " .. tostring(SCENE)) end

-- Register exec hook at script load (required by PCSX-Redux)
local ev_hooked = false
if DEBUGGER and spec and spec.kind == "event" then
  if COMMAND_LINE then
    L.on_exec(0x80030aa0, function()
      if peek32(EV_ID) == spec.event then
        poke32(0x800DCE0C, COMMAND_LINE - 1)
        L.log("WARP command " .. COMMAND_LINE)
      end
    end)
  end
  L.on_exec(0x800309AC, function()
    local r = PCSX.getRegisters()
    if not ev_hooked and r.GPR.n.a0 == 10 then
      if spec.setup then spec.setup() end
      if RICH then
        unlock_all_items()
        poke32(0x800DCDC8, 9999999)
        poke(0x800DFD3B, 9)
        poke32(0x800DFD6C, 310) -- dives, also the divisor in the rank-9 evaluation
        poke(0x800F3B00, 1)
        poke(0x800F3AA4, 1)
        poke(0x800F4238, 99)
        for i = 0, 5 do poke32(0x800DFD98 + 4*i, 1) end
      end
      if RICH == 2 then  -- the widest numbers: 99 of every item, 9999 in every count of the status pages, top rank
        for i = 0, 127 do
          local at = 0x800DCBC8 + 4 * i + 3
          if peek(at) > 0 then poke(at, 99) end
        end
        for at = 0x800DFD6C, 0x800DFDC8, 4 do poke32(at, 9999) end
        poke32(0x800DCDCC, 14)
      end
      r.GPR.n.a0 = spec.event
      ev_hooked = true
      L.log(string.format("WARP_HOOK %s event=%d frame=%d", SCENE, spec.event, L.frame))
    end
  end)
end

local last_ok = nil
local wait_until = 0
local title_step = 0
local post_idx = 1
local post_ready_frame = nil
local status3_done = false

if SIGNS then
  L.on_exec(0x8008D7BC, function()  -- the routine that queues them; the game hides far plates again every frame
    local record = peek32(0x800F38AC)  -- the map's sprites, 66 bytes each up to number 9999; +0x16 hides one
    if record < 0x80010000 or record > 0x801F0000 then return end
    for i = 0, 150 do
      local number = peek16(record + 66 * i)
      if number == 9999 or number ~= i and SIGNS ~= 3 then break end
      local flag = record + 66 * i + 0x16
      if SIGNS >= 2 then  -- the sprite of this step, so the shots of both discs hold the same one
        poke16(flag, i == post_idx - 1 and 0 or 1)
      elseif peek16(flag) == 1 then
        poke16(flag, 0)
      end
    end
  end)
end

if MAP then  -- the event's SET_MAP lines (four digits) open this map instead
  L.on_exec(0x80030aa0, function()
    local m, at = PCSX.getMemPtr(), peek32(0x800DE7C4) % 0x200000
    local text = ffi.string(m + at, 0x8000)
    local from = 1
    while true do
      local a, b = text:find("SET_MAP %d%d%d%d", from)
      if not a then break end
      for i = 1, 4 do m[at + b - 5 + i] = tostring(MAP):byte(i) end
      from = b
    end
  end)
end

L.on_frame(function(n)
  cheats()
  local mode = peek16(MODE_ADDR)
  local sub = peek(TITLE_SUB)

  if not warped then
    if n >= wait_until then
      if mode == 2 then
        -- Boot memory card check prompts
        L.press("circle", 6); wait_until = n + 45
      elseif mode == 3 then
        -- Opening movie
        L.press("start", 6); wait_until = n + 45
      elseif mode == 5 then
        if spec.kind == "title" then
          warped = true
          L.log("WARP " .. SCENE .. " frame " .. n)
        elseif spec.kind == "title_menu" then
          if sub == 0 then
            L.press("start", 6); wait_until = n + 45
          else
            warped = true
            L.log("WARP " .. SCENE .. " frame " .. n)
          end
        elseif spec.kind == "load_menu" then
          if sub == 0 then
            L.press("start", 6); wait_until = n + 45
          elseif title_step == 0 then
            L.press("down", 6); title_step = 1; wait_until = n + 35
          else
            L.press("circle", 6); wait_until = n + 60
          end
        elseif spec.kind == "event" then
          if sub == 0 then
            L.press("start", 6); wait_until = n + 45
          else
            L.press("circle", 6); wait_until = n + 60
          end
        end
      elseif spec.kind == "load_menu" and mode == 6 then
        warped = true
        L.log("WARP " .. SCENE .. " frame " .. n)
      elseif spec.kind == "event" and ev_hooked then
        if spec.status3 and not status3_done and mode == 4000 then
          poke(EV_STATUS, 3)
          status3_done = true
          L.log("SET_STATUS3 " .. SCENE .. " frame " .. n)
        end
        warped = true
        post_ready_frame = n
        L.log("WARP " .. SCENE .. " frame " .. n)
      end
    end
  elseif spec and spec.steps and post_idx <= #spec.steps then
    post_ready_frame = post_ready_frame or n
    if spec.wait_stage and peek16(0x800DFB5E) ~= spec.wait_stage then
      post_ready_frame = n
    else
      local st = spec.steps[post_idx]
      if STEP_SHOTS and n == post_ready_frame + st[1] - 1 then L.shot(string.format("s%03d.png", post_idx)) end
      if n >= (post_ready_frame or n) + st[1] then
        if st[2] ~= "-" then L.press(st[2], st[3] or 6) end
        post_ready_frame = n
        post_idx = post_idx + 1
        if STEP_SHOTS and post_idx > #spec.steps then L.log("STEPS_DONE"); L.stop() end
      end
    end
  end

  if SCENE_FLAG then
    local ok = warped and peek(SCENE_FLAG) == SCENE_VAL
    if ok ~= last_ok then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last_ok = ok
    end
  end
end)
