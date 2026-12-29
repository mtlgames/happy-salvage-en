-- Load with warp.lua and --debugger. Record final string and geometry once per draw variant.
local function word(a)
  local m = PCSX.getMemPtr()
  local p = a % 0x200000
  return m[p]+256*m[p+1]+65536*m[p+2]+16777216*m[p+3]
end
local function sample(a)
  local m = PCSX.getMemPtr()
  local s = ""
  for i=0,510 do
    local b = m[(a+i)%0x200000]
    if b == 0 then break end
    s = s .. (b == 10 and "|" or (b >= 32 and b < 127 and string.char(b) or "."))
  end
  return s
end
local seen = {}
local function trace(line)
  if not seen[line] then
    seen[line] = true
    L.log("BOX " .. L.frame .. " " .. line)
  end
end
L.on_exec(0x80021c18, function()
  local r = PCSX.getRegisters().GPR.n
  trace(string.format("window %d (%d,%d) %dx%d %s", r.a0,r.a1,r.a2,r.a3,word(r.sp+16),sample(word(r.sp+20))))
end)
L.on_exec(0x8002c4d8, function()
  local r = PCSX.getRegisters().GPR.n
  trace(string.format("%x (%d,%d) %dx%d %s",r.ra,r.a1,r.a2,r.a3,word(r.sp+16),sample(word(r.sp+20))))
end)
