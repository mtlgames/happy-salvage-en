-- Debug warp for Happy Salvage - Otakara Disc (Disc 2, SLPS-02822).
-- From a cold boot, waits for the main menu task (0x8002633C, TITLEFF) to become ready,
-- then navigates cleanly into any franchise submenu, gallery, character profile, minigame, or voice player.
--
--   emu.py build/otakara_en.cue --out work/qa/warp_otakara --script tools/debug/warp_otakara.lua --var "SCENE='yk_voice'" --frames 3000 --debugger --smoke
--   scene_states.py regen passes SCENE_FLAG=<task_fn_addr> SCENE_VAL=<expected_bg_id or 1>:
--     checks the live 32-slot task array at *(u32*)0x80085404 (and last BG passed to 0x8001CC30).

local function peek16(a)
  local m = PCSX.getMemPtr(); local o = a % 0x200000
  return m[o] + m[o + 1] * 256
end
local function peek32(a)
  local m = PCSX.getMemPtr(); local o = a % 0x200000
  return m[o] + m[o + 1] * 256 + m[o + 2] * 65536 + m[o + 3] * 16777216
end
local function read_cstr(a)
  local m = PCSX.getMemPtr(); local o = a % 0x200000
  local t = {}
  for i = 0, 31 do
    local b = m[o + i]
    if b == 0 then break end
    t[#t + 1] = string.char(b)
  end
  return table.concat(t)
end

-- Check whether task function `fn` is currently active in SLPS_028.22's 32-slot task array.
local function task_state(fn)
  local base = peek32(0x80085404)
  if base < 0x80010000 or base >= 0x80200000 then return nil end
  for i = 0, 31 do
    local slot = base + i * 0x94
    if peek16(slot) == 0xFFFF and peek32(slot + 4) == fn then
      return peek16(slot + 0x10)
    end
  end
  return nil
end

local BG_CODES = {
  TITLEFF = 0x01, TITLE00 = 0x10, TITLE01 = 0x11, SG01 = 0x12, SG02 = 0x12,
  TITLE10 = 0x20, TITLE11 = 0x21, YG01 = 0x22, YG02 = 0x22, BHELP = 0x23, BBG01 = 0x24, MANZAI = 0x25,
  TITLE20 = 0x30, TITLE21 = 0x31,
}
local last_bg = ""
local last_bg_code = 0

if DEBUGGER then
  L.on_exec(0x8001CC30, function()
    local name = read_cstr(PCSX.getRegisters().GPR.n.a0)
    last_bg = name
    last_bg_code = BG_CODES[name] or last_bg_code
    L.log(string.format("LOAD_BG frame=%d name=%s code=%02X", L.frame, name, last_bg_code))
  end)
end

-- PROJECT 2: Scenes table
-- Each step is {wait_frames_or_task_fn, key}:
--   if wait is a number: wait that many frames since previous step
--   if wait is a table {fn, delay}: wait until task `fn` is active, then wait `delay` frames
local T_MAIN   = 0x8002633C -- TITLEFF main disc menu
local T_SUB    = 0x80026E6C -- Franchise submenu (TITLE00 / TITLE10 / TITLE20)
local T_CHRSEL = 0x80028404 -- Character select (Sister Princess / Yuukyuu)
local T_PROF   = 0x8002B600 -- Character profile card
local T_INTRO  = 0x80034704 -- Game gallery / intro (SG01..05, YG01..04)
local T_BHELP  = 0x8002FA28 -- Breakout minigame rules (BHELP.TIM)
local T_VOICE  = 0x80037F7C -- Voice player (XATEST00/01.PAK)

local SCENES = {
  main_menu = { steps = {} },

  -- Sister Princess (cursor 0 on TITLEFF; submenu: 0=ゲーム画面, 1=キャラクター紹介)
  sp_menu    = { steps = { {30, "circle"} } },
  sp_gallery = { steps = { {30, "circle"}, {{T_SUB, 45}, "circle"} } },
  sp_chrsel  = { steps = { {30, "circle"}, {{T_SUB, 45}, "down"}, {30, "circle"} } },
  sp_profile = { steps = { {30, "circle"}, {{T_SUB, 45}, "down"}, {30, "circle"}, {{T_CHRSEL, 150}, "circle"} } },

  -- Yuukyuu Kumikyoku (cursor 1 on TITLEFF; submenu: 0=ゲーム紹介, 1=キャラ紹介, 2=オート, 3=おまけ1(voice), 4=おまけ2(breakout))
  yk_menu          = { steps = { {30, "down"}, {45, "circle"} } },
  yk_intro         = { steps = { {30, "down"}, {45, "circle"}, {{T_SUB, 45}, "circle"} } },
  yk_profile       = { steps = { {30, "down"}, {45, "circle"}, {{T_SUB, 45}, "down"}, {30, "circle"}, {{T_CHRSEL, 150}, "circle"} } },
  yk_auto          = { steps = { {30, "down"}, {45, "circle"}, {{T_SUB, 45}, "down"}, {30, "down"}, {30, "circle"} } },
  yk_voice         = { steps = { {30, "down"}, {45, "circle"}, {{T_SUB, 45}, "down"}, {30, "down"}, {30, "down"}, {30, "circle"} } },
  yk_breakout_help = { steps = { {30, "down"}, {45, "circle"}, {{T_SUB, 45}, "down"}, {30, "down"}, {30, "down"}, {30, "down"}, {30, "circle"} } },

  -- Happy Salvage (cursor 2 on TITLEFF: down x2)
  hs_menu = { steps = { {30, "down"}, {45, "down"}, {45, "circle"} } },
}

local warped = SCENE == nil or SCENE == ""
local spec = not warped and SCENES[SCENE] or nil
if not warped and not spec then error("warp_otakara.lua: no scene " .. tostring(SCENE)) end

-- tools/tour.py: STEPS={{wait,"button",hold},..} follow the scene's own steps, with STEP_SHOTS=1 a shot before each
-- press ("-" only shoots) and a stop after the last.
local extra = spec and #spec.steps + 1
if spec and STEPS then
  for _, st in ipairs(STEPS) do spec.steps[#spec.steps + 1] = st end
end

local ready_frame = nil
local step_idx = 1
local step_wait_start = nil
local last_ok = nil

L.on_frame(function(n)
  if not warped then
    if task_state(T_MAIN) == 0x20 then
      warped = true
      ready_frame = n
      step_wait_start = n
      L.log("WARP " .. SCENE .. " frame " .. n)
    end
  elseif spec and step_idx <= #spec.steps then
    local st = spec.steps[step_idx]
    local cond, key = st[1], st[2]
    if type(cond) == "table" then
      local fn, delay = cond[1], cond[2]
      if task_state(fn) == nil then
        step_wait_start = n
      elseif n >= step_wait_start + delay then
        L.press(key, 6)
        step_wait_start = n
        step_idx = step_idx + 1
      end
    else
      local shoot = STEP_SHOTS and step_idx >= extra
      if shoot and n == step_wait_start + cond - 1 then L.shot(string.format("s%03d.png", step_idx - extra + 1)) end
      if n >= step_wait_start + cond then
        if key ~= "-" then L.press(key, st[3] or 6) end
        step_wait_start = n
        step_idx = step_idx + 1
        if shoot and step_idx > #spec.steps then L.log("STEPS_DONE"); L.stop() end
      end
    end
  end

  if SCENE_FLAG then
    -- SCENE_FLAG is the target task function address (or 0 to check BG only);
    -- SCENE_VAL is 1 (any BG) or expected BG_CODES value.
    local active = (SCENE_FLAG == 0) or (task_state(SCENE_FLAG) ~= nil)
    local bg_ok = (SCENE_VAL == 1) or (last_bg_code == SCENE_VAL)
    local ok = warped and active and bg_ok
    if ok ~= last_ok then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last_ok = ok
    end
  end
end)
