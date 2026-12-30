-- Plays the staff roll (LAST.STR) from a cold boot of disc 1, in place of the opening movie: swaps the disc name the game
-- looks up at boot. The opening is half as long, so it stops near card 11 of 32.
--   emu.py build/happy_en.cue --out work/qa/movies/last --script tools/debug/staffroll.lua --frames 12000 --debugger
--   options: --var FROM=4190 (first shot, frames after the movie starts) --var EVERY=270 --var COUNT=9
local OP, NAME = 0x800115AC % 0x200000, "\\LAST.STR;1\0"
local swapped, next_at, shots, wait = false, nil, 0, 0
L.on_frame(function(n)
  local m = PCSX.getMemPtr()
  if not swapped and m[OP] == 0x5C and m[OP + 1] == 0x4F then
    for i = 1, #NAME do m[OP + i - 1] = NAME:byte(i) end
    swapped = true
  end
  local mode = m[0xBF012] + m[0xBF013] * 256
  if mode == 2 and n > wait then L.press("circle", 6); wait = n + 45 end  -- "no save data"
  if mode == 3 and not next_at then next_at = n + (FROM or 4190); L.log("MOVIE " .. n) end
  if next_at and n >= next_at then
    shots = shots + 1
    L.shot(string.format("s%03d.png", shots))
    next_at = n + (EVERY or 270)
    if shots == (COUNT or 9) then L.stop() end
  end
end)
