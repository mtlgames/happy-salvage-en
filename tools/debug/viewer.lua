-- String Viewer for Happy Salvage (Disc 1, SLPS-02821).
-- From a cold boot, enters prologue (0010.TXT), hooks the quote extractor epilogue (0x800327F0),
-- rewinds the script pointer (0x800DE7BC) so the game's own dialogue box renders every string
-- listed in LIST_FILE, logs "TEXT <id>" for textcover.py, and saves a shot for each string.
--
-- LIST_FILE format (tab-separated, one string per line, '#' comments):
--   id<TAB>ram:80011710          (reads live NUL-terminated bytes from PS1 RAM at 0x80011710)
--   id<TAB>hex:817582A0...       (injects exact bytes into 0x800DD018)
-- Optional third column: x,y,columns,rows,type from a window call to 0x80021c18.
--
-- Usage:
--   python -X utf8 tools/debug/viewer.py --rom build/happy_en.cue --out work/qa/viewer_test --ids 10:0,10:1,exe:80011710,item:1

local function peek8(a) return PCSX.getMemPtr()[a % 0x200000] end
local function poke8(a, v) PCSX.getMemPtr()[a % 0x200000] = v % 256 end
local function peek16(a)
  local m = PCSX.getMemPtr(); local o = a % 0x200000
  return m[o] + m[o + 1] * 256
end
local function peek32(a)
  local m = PCSX.getMemPtr(); local o = a % 0x200000
  return m[o] + m[o + 1] * 256 + m[o + 2] * 65536 + m[o + 3] * 16777216
end
local function poke32(a, v)
  local m = PCSX.getMemPtr(); local o = a % 0x200000
  m[o] = v % 256
  m[o + 1] = math.floor(v / 256) % 256
  m[o + 2] = math.floor(v / 65536) % 256
  m[o + 3] = math.floor(v / 16777216) % 256
end

local MODE_ADDR = 0x800BF012
local TITLE_SUB = 0x800BEFD4
local SCRIPT_PC = 0x800DE7BC
local QUOTE_BUF = 0x800DD018
local MAX_LEN   = 500
local HOLD_FRAMES = HOLD or 45

if not LIST_FILE or LIST_FILE == "" then
  error("viewer.lua: set --var LIST_FILE='path/to/strings.tsv'")
end

local items = {}
do
  local f = io.open(LIST_FILE, "r")
  if not f then error("viewer.lua: cannot open LIST_FILE " .. tostring(LIST_FILE)) end
  for line in f:lines() do
    line = line:gsub("\r$", "")
    if line ~= "" and not line:match("^#") then
      local id, spec, box = line:match("^([^\t]+)\t([^\t]+)\t?(.*)$")
      if id and spec then
        local kind, val = spec:match("^(%w+):(.+)$")
        if kind == "ram" then
          items[#items + 1] = { id = id, kind = "ram", addr = tonumber(val, 16) }
        elseif kind == "hex" then
          local bytes = {}
          for hx in val:gmatch("%x%x") do bytes[#bytes + 1] = tonumber(hx, 16) end
          items[#items + 1] = { id = id, kind = "hex", bytes = bytes }
        else
          error("viewer.lua: bad spec " .. spec)
        end
        if box ~= "" then
          local dims = {}
          for v in box:gmatch("%d+") do dims[#dims+1] = tonumber(v) end
          assert(#dims == 5)
          items[#items].box = dims
        end
      end
    end
  end
  f:close()
end
if #items == 0 then error("viewer.lua: no entries in " .. tostring(LIST_FILE)) end
L.log(string.format("VIEWER loaded %d strings from %s", #items, LIST_FILE))

local idx = 0
local saved_pc = nil
local shot_at = nil
local shot_id = nil
local advance_at = nil
local waiting_shot = false
local done_all = false

if items[1].box then
  -- Start at DISP_DRAW in 0010.TXT so no portrait reserves the first 64 px.
  L.on_exec(0x80030aa0, function()
    if peek32(0x800de7d8) == 10 then poke32(0x800dce0c, 43) end
  end)
end

L.on_exec(0x80021c18, function()
  local it = items[idx]
  local r = PCSX.getRegisters().GPR.n
  if not waiting_shot or not it or not it.box or r.a0 ~= 0 then return end
  local b = it.box
  r.a1, r.a2, r.a3 = b[1], b[2], b[3]
  poke32(r.sp+16, b[4])
  poke8(0x800b963a, b[5])
  L.log("WINDOW " .. it.id .. " " .. table.concat(b, ","))
end)

local function write_item(it)
  local n = 0
  if it.kind == "ram" then
    local a = it.addr
    while n < MAX_LEN do
      local b = peek8(a + n)
      if b == 0 then break end
      poke8(QUOTE_BUF + n, b)
      n = n + 1
    end
  else
    for i = 1, math.min(#it.bytes, MAX_LEN) do
      poke8(QUOTE_BUF + i - 1, it.bytes[i])
      n = i
    end
  end
  poke8(QUOTE_BUF + n, 0)
  return n
end

-- Hook quote extractor epilogue (0x800327F0):
-- Non-quoted script commands return $v0 == 0; real quoted dialogue lines return $v0 == QUOTE_BUF (0x800DD018).
L.on_exec(0x800327F0, function()
  if done_all then return end
  if PCSX.getRegisters().GPR.n.v0 == 0 then return end
  if waiting_shot then
    write_item(items[idx])
    return
  end
  local cur_pc = peek32(SCRIPT_PC)
  if saved_pc == nil then
    saved_pc = cur_pc
  else
    poke32(SCRIPT_PC, saved_pc)
  end
  idx = idx + 1
  if idx > #items then
    done_all = true
    return
  end
  local it = items[idx]
  local nbytes = write_item(it)
  L.log(string.format("TEXT %s", it.id))
  local drawn = {}
  for i = 0, nbytes - 1 do drawn[#drawn + 1] = string.format("%02x", peek8(QUOTE_BUF + i)) end
  L.log(string.format("BYTES %s %s", it.id, table.concat(drawn)))
  L.log(string.format("VIEWER [%d/%d] id=%s bytes=%d frame=%d", idx, #items, it.id, nbytes, L.frame))
  shot_id = it.id
  waiting_shot = true
  shot_at = L.frame + HOLD_FRAMES
  advance_at = nil
end)

local wait_until = 0
L.on_frame(function(n)
  if done_all then
    L.stop()
    return
  end
  local mode = peek16(MODE_ADDR)
  local sub = peek8(TITLE_SUB)
  if idx == 0 then
    if n < wait_until then return end
    if mode == 2 then
      L.press("circle", 6); wait_until = n + 45
    elseif mode == 3 then
      L.press("start", 6); wait_until = n + 45
    elseif mode == 5 then
      if sub == 0 then L.press("start", 6); wait_until = n + 45
      else L.press("circle", 6); wait_until = n + 60 end
    end
    return
  end

  if shot_at and n == shot_at then
    local safe_name = shot_id:gsub("[^%w_%-]", "_")
    L.shot(string.format("v_%04d_%s.png", idx, safe_name))
    shot_at = nil
    waiting_shot = false
    if idx >= #items then
      done_all = true
      L.log("VIEWER_DONE " .. idx)
      L.stop()
      return
    end
    advance_at = n + 6
  end
  if advance_at and n == advance_at and not waiting_shot then
    L.press("circle", 6)
    advance_at = n + 20
  end
end)
