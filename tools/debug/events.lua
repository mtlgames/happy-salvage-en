-- Plays event scripts line by line through the game's own interpreter, every branch included. Run by tools/tour.py
-- with drawlog.lua. After the game loads a script it keeps a table of line pointers (0x800DDD78); this drops the lines
-- that jump, wait on sound or leave the scene, so what draws runs top to bottom: portraits, backgrounds, choices.
-- The table then ends on an EVENT_CALL to the next event, written over the script's EVENT_START line.
--
-- EVENTS: Lua table of event numbers. SETTLE: frames between the last text draw and the shot (default 24).
-- Logs "EVENT n", "LINE n <line>" (one-based source line) and shoots e<event>_<line>.png for every line with text.
local M = function() return PCSX.getMemPtr() end
local function u32(a)
  local m = M(); a = a % 0x200000
  return m[a] + m[a + 1] * 256 + m[a + 2] * 65536 + m[a + 3] * 16777216
end
local function w32(a, v)
  local m = M(); a = a % 0x200000
  for i = 0, 3 do m[a + i] = math.floor(v / 256 ^ i) % 256 end
end
local MODE, TITLE, EV_ID, TABLE, CHUNK = 0x800BF012, 0x800BEFD4, 0x800DE7D8, 0x800DDD78, 0x800DE7C4
local KEEP = { BG_DRAW = 1, CG_DRAW = 1, RAWMSG_DRAW = 1, RAWCHARA_DRAW = 1, MSG_DRAW = 1, CHARA_DRAW = 1, DISP_DRAW = 1,
               SELECT_WINDOW = 1, SET_CHARA = 1, UNSET_CHARA = 1, CHARA_SET = 1, CLOSE_WINDOW = 1 }
local settle = SETTLE or 24
local cur, lines, quoted, started, finished = 0, {}, {}, false, false
local shot, line_at, press_at, last = nil, 0, nil, nil

L.on_exec(0x800309AC, function()
  local r = PCSX.getRegisters().GPR.n
  if not started and r.a0 == 10 then
    started, cur = true, 1
    r.a0 = EVENTS[1]
  end
end)

L.on_exec(0x80030aa0, function()
  if not started or finished or u32(EV_ID) ~= EVENTS[cur] then return end
  local m, start = M(), u32(CHUNK)
  last = nil
  local at, number, i, kept = start, 1, 0, 1  -- entry 0 stays free: an EVENT_CALL resumes on the second line
  lines, quoted = { 0 }, { false }
  while i < 640 do
    local p = u32(TABLE + 4 * i)
    if p == 0 then break end
    while at < p do
      if m[at % 0x200000] == 10 then number = number + 1 end
      at = at + 1
    end
    local text, q = {}, p % 0x200000
    while m[q] ~= 0 and m[q] ~= 10 and #text < 511 do text[#text + 1] = string.char(m[q]); q = q + 1 end
    text = table.concat(text):gsub("^[%s]+", "")
    local word = text:match("^[%w_]+") or ""
    if text:sub(1, 2) ~= "//" and (KEEP[word] or text:find('"', 1, true)) then
      w32(TABLE + 4 * kept, p)
      kept = kept + 1
      lines[kept] = number
      quoted[kept] = text:find('"', 1, true) and not text:match('^SET_CHARA "%d%dTN')  -- a picture's name
    end
    i = i + 1
  end
  L.log(string.format("EVENT %d %d", EVENTS[cur], kept))
  local call = string.format("EVENT_CALL %d\r\n", EVENTS[cur + 1] or EVENTS[cur])  -- the last one is only read
  for k = 1, #call do m[(start + k - 1) % 0x200000] = call:byte(k) end
  w32(TABLE, start + #call - 2)  -- a blank line
  w32(TABLE + 4 * kept, start)
  w32(TABLE + 4 * (kept + 1), 0)
end)

L.on_exec(0x800329FC, function()
  if not started or finished then return end
  local i = PCSX.getRegisters().GPR.n.a0 + 1
  if u32(EV_ID) ~= EVENTS[cur] or i == last then return end  -- a waiting line is read again every frame
  last = i
  if i > #lines then
    if EVENTS[cur + 1] then
      cur = cur + 1
    else
      finished = true
    end
    shot = nil
  else
    L.log(string.format("LINE %d %d", EVENTS[cur], lines[i]))
    line_at, DRAWN = L.frame, {}
    shot = quoted[i] and string.format("e%05d_%03d.png", EVENTS[cur], lines[i]) or nil
    press_at = nil
  end
end)

local wait = 0
L.on_frame(function(n)
  if finished then L.log("EVENTS_DONE"); L.stop(); return end
  if not started then
    local mode = M()[MODE % 0x200000] + M()[(MODE + 1) % 0x200000] * 256
    if n < wait then return end
    if mode == 2 then L.press("circle", 6); wait = n + 45
    elseif mode == 3 then L.press("start", 6); wait = n + 45
    elseif mode == 5 then
      if M()[TITLE % 0x200000] == 0 then L.press("start", 6); wait = n + 45
      else L.press("circle", 6); wait = n + 60 end
    end
    return
  end
  if shot and LAST_DRAW >= line_at and n >= LAST_DRAW + settle then
    L.shot(shot)
    shot, press_at = nil, n + 2
  elseif press_at and n >= press_at then
    L.press("circle", 4); press_at = n + 24
  end
end)
