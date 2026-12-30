-- Logs every string the game renders: "DRAW <frame> <x>,<y> <hex bytes>" from the single text entry point 0x8002C4D8
-- (x, y: VRAM destination; the string pointer is the sixth argument, on the stack). Load beside any other --script.
-- The game renders an open window again every frame: only a string that differs from the last one at its place logs.
-- LAST_DRAW holds the frame of the latest such change; DRAWN = {} makes the next render of any string count again.
LAST_DRAW, DRAWN = 0, {}
L.on_exec(0x8002C4D8, function()
  local m, r = PCSX.getMemPtr(), PCSX.getRegisters().GPR.n
  local function u32(a)
    a = a % 0x200000
    return m[a] + m[a + 1] * 256 + m[a + 2] * 65536 + m[a + 3] * 16777216
  end
  local at, n = u32(r.sp + 0x14) % 0x200000, 0
  while m[at + n] ~= 0 and n < 600 do n = n + 1 end
  local text, place = ffi.string(m + at, n), (r.a1 % 65536) .. "," .. (r.a2 % 65536)
  if DRAWN[place] == text then return end
  DRAWN[place] = text
  LAST_DRAW = L.frame
  if n > 0 then
    L.log("DRAW " .. L.frame .. " " .. place .. " " ..
          text:gsub(".", function(c) return string.format("%02x", c:byte()) end))
  end
end)
