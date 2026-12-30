# Graphics-Text Survey (Phase 1)

Every tile/texture-drawn Japanese element found by static TIM extraction across **all** standalone TIMs, `.P`/`.TP*` archives, `T/DATA.BIN` (242 CGs), `T/B/*.TIM` (216 BGs), `BGT.NFP` (27 BGs), and `SYS.NFP` `.PAK`s (427 TIMs). Verified by direct decoding and visual inspection of contact sheets.

Per **D5**: translate all graphics text; the original Japanese title logo stays only if it has no official English version.

---

## Disc 1: `happy` (`SLPS-02821`)

### Summary of verified Japanese graphics text (27 unique TIMs; 20 duplicated across 3 archives)

| # | Asset Path(s) | Copies | Size & Format | Japanese Text Visible | Notes / Scope |
|---|---|---:|---|---|---|
| 1 | `T/G/TITLE.TIM` | 1 | 320×240 8bpp | `ハッピィサルベージ` logo + `© 2000 スタジオコミックス・メディアワークス` | Keep JP logo (already has `HAPPY SALVAGE` & `Push START button` below it); translate copyright to `© 2000 Studio Comix / MediaWorks` |
| 2 | `T/I/CURSOR2.TIM` | 1 | 60×100 8bpp | `称号 /`, `所持金 /` (above `PlayTime/`) | Save/status overlay labels (`Rank /`, `Funds /`) |
| 3 | `T/B/800.TIM` | 1 | 320×240 8bpp | `目次` (top), `○・・・決定　×・・・戻る` (bottom) | Encyclopedia table-of-contents page (`Contents`, `○...Confirm  ×...Back`) |
| 4 | `T/B/308.TIM` | 1 | 320×240 8bpp | Vessel spec box (`開発名: 潜水ポッド`, `使用目的`, `潜行領域`, `速力`, `全長`, `全幅`, `重量`, `エンジン`, `定員`) | Clean translucent dark-brown box over blueprint |
| 5 | `T/B/309.TIM` | 1 | 320×240 8bpp | Vessel spec box (`開発名: 新造中型船`, etc.) | Clean translucent dark-brown box over blueprint |
| 6 | `T/B/310.TIM` | 1 | 320×240 8bpp | Vessel spec box (`開発名: 新造大型船`, etc.) | Clean translucent dark-brown box over blueprint |
| 7 | `T/DATA.BIN` CG #39 (sector `39*76=2964`) | 1 | 320×240 16bpp | `ワタルちゃん 大好き` written in sand | Story CG (inpaint sand + redraw English) |
| 8 | `T/DATA.BIN` CG #239 (sector `239*76=18164`) | 1 | 320×240 16bpp | `ワタルちゃん 大好き` written in sand (close-up) | Story CG (inpaint sand + redraw English) |
| 9 | `D/KYOU/{KYOU0,KYOU1,SAKI0}.P` → `UMIJYOU.TP3/IRAI2.TIM` | **3** | 40×16 4bpp | `依頼中` | Salvage HUD badge ("Requested" / "On Request"); **patch all 3 `.P` archives!** |
| 10 | `D/KYOU/{KYOU0,KYOU1,SAKI0}.P` → `UMIJYOU.TP3/KIRIKAE.TIM` | **3** | 92×11 4bpp | `SELECTで切り替え` | Salvage HUD hint (`SELECT: Switch`) |
| 11 | `D/KYOU/{KYOU0,KYOU1,SAKI0}.P` → `UMIJYOU.TP3/SUMOGURI.TIM` | **3** | 100×28 4bpp | `素潜り中` | Salvage HUD warning banner (`FREE DIVING`) |
| 12 | `D/KYOU/{KYOU0,KYOU1,SAKI0}.P` → `UMIJYOU.TP3/ST_00.TIM` | **3** | 28×13 4bpp | `称号` | Salvage status header (`Rank`) |
| 13 | `D/KYOU/{KYOU0,KYOU1,SAKI0}.P` → `UMIJYOU.TP3/ST_01.TIM` | **3** | 40×14 4bpp | `所持金` | Salvage status header (`Funds`) |
| 14 | `D/KYOU/{KYOU0,KYOU1,SAKI0}.P` → `UMIJYOU.TP3/ST_02.TIM` | **3** | 52×15 4bpp | `ボンベ数` | Salvage status header (`Air Tanks`) |
| 15 | `D/KYOU/{KYOU0,KYOU1,SAKI0}.P` → `UMIJYOU.TP3/ST_03.TIM` | **3** | 48×13 4bpp | `七つ道具` | Salvage status header (`7 Tools`) |
| 16 | `D/KYOU/{KYOU0,KYOU1,SAKI0}.P` → `UMIJYOU.TP3/ST_04.TIM` | **3** | 72×13 4bpp | `サルベージ品` | Salvage status header (`Salvaged`) |
| 17 | `D/KYOU/{KYOU0,KYOU1,SAKI0}.P` → `UMIJYOU.TP3/ST_044.TIM` | **3** | 72×12 4bpp | `所持アイテム` | Salvage status header (`Items Held`) |
| 18 | `D/KYOU/{KYOU0,KYOU1,SAKI0}.P` → `UMIJYOU.TP3/ST_13.TIM` | **3** | 56×13 4bpp | `アンティーク` | Category label (`Antiques`) |
| 19 | `D/KYOU/{KYOU0,KYOU1,SAKI0}.P` → `UMIJYOU.TP3/ST_14.TIM` | **3** | 24×14 4bpp | `文化` | Category label (`Culture`) |
| 20 | `D/KYOU/{KYOU0,KYOU1,SAKI0}.P` → `UMIJYOU.TP3/ST_15.TIM` | **3** | 24×13 4bpp | `研究` | Category label (`Research`) |
| 21 | `D/KYOU/{KYOU0,KYOU1,SAKI0}.P` → `UMIJYOU.TP3/ST_16.TIM` | **3** | 24×14 4bpp | `技術` | Category label (`Tech`) |
| 22 | `D/KYOU/{KYOU0,KYOU1,SAKI0}.P` → `UMIJYOU.TP3/ST_17.TIM` | **3** | 24×13 4bpp | `現地` | Category label (`Local`) |
| 23 | `D/KYOU/{KYOU0,KYOU1,SAKI0}.P` → `UMIJYOU.TP3/ST_18.TIM` | **3** | 24×13 4bpp | `財宝` | Category label (`Treasure`) |
| 24 | `D/KYOU/{KYOU0,KYOU1,SAKI0}.P` → `UMIJYOU.TP3/ST_19.TIM` | **3** | 24×14 4bpp | `交易` | Category label (`Trade`) |
| 25 | `D/KYOU/{KYOU0,KYOU1,SAKI0}.P` → `UMIJYOU.TP3/ST_20.TIM` | **3** | 24×14 4bpp | `雑貨` | Category label (`Sundries`) |
| 26 | `D/KYOU/{KYOU0,KYOU1,SAKI0}.P` → `UMIJYOU.TP3/ST_21.TIM` | **3** | 48×13 4bpp | `ガラクタ` | Category label (`Junk`) |
| 27 | `D/P/MAP.P` (map `6100`, Options screen) | 1 | nested TIM(s) | `オプション`, `振動 ON OFF`, `サウンド モノラル ステレオ`, `ヴォイス`, `BGM`, `SE` | Caught in Phase 2 debug-tool proof shot (`options.png`); unpack map `6100` in Phase 6 |
| 28 | `D/P/MAP.P` (map `6500`, Omake menu) | 1 | nested TIM(s) | `おまけメニュー`, `サウンド` (+ unlockable bonus buttons) | Caught in Phase 2 debug-tool proof shot (`omake.png`); unpack map `6500` in Phase 6 |

### Verified English / No-Text Graphics on `happy`
- `T/G/7LOGO.TIM`, `MW.TIM`, `SC.TIM`, `SOUND.TIM`, `FRAME.TIM`, `CURSOR.TIM`, `T/I/BOOK3.TIM`
- `T/B/444.TIM` (`GAME OVER`), `T/B/803.TIM` (English handwritten note), `T/B/999.TIM` (world map with English island names `Halquin`, `Parkland`, `Mallaha`, `Lackport`, `Grandburg`, `Micellia`, `Jaspar`), and all remaining 210 `T/B/*.TIM` scenes.
- `D/KYOU/TANBG.P/NEWBG.TIM` (`MAP VIEW`, `ITEMS`, `CREATURE`, `LV1..5`), `UMIJYOU.TP3/PRETO.TIM` (`Knife..Other`), `LVUP.TIM` (`LEVEL UP`), `BIVE_ON/OFF.TIM` (`振動 ON/OFF`, Japanese but never drawn: HUD packet 9 at `8018CC20` is set up at `80078574` and never linked, like `KIRIKAE` beside it), `FONT671.TIM` (`A-Z 0-9 ?`), `D/NEW/JYOU0.P` (16 item icon strips), `D/P/MAP.P` (sprites/BGs/map data only).

### Disc 1 FMVs (15 fps; checked in Phase 6, English in `gfx/movies/`, drawn by `tools/movies.py`)
- `OP.STR` (104.5 s, 320×240): only text is the title logo, kept as on the title screen. Theme song, no lyrics on screen.
- `HOUKAI.STR` (26.9 s, 320×240): no text, no speech.
- `LAST.STR` (205.0 s, 320×240, 3,075 frames): staff roll burned into the picture, 32 cards on black + `END`. Card *n* fades in at frame 795 + 67.5*n* and stands still for about 44 frames. English: `gfx/movies/last.tsv`. Re-encoding: only the text column changes; mind the `patchaudit.py` carry limit (16 MB). To see it play without finishing the game: `tools/debug/staffroll.lua`. The two Otakara movies are tour scenes (`o_hs_commercial`, `o_hs_making`).

---

## Disc 2: `otakara` (`SLPS-02822`)

### 1. `BGT.NFP` full-screen menus & info cards (13 TIMs, all 640×480 8bpp)

| # | Entry | Japanese Text | Notes |
|---|---|---|---|
| 1 | `TITLEFF.TIM` | `お宝ディスク` header + copyright lines (`スタジオコミックス・メディアワークス`, `テレビ朝日/メディックス・つづく制作エージェンシー`) | Main disc menu (3 franchise logos stay) |
| 2 | `TITLE00.TIM` | `ゲーム画面`, `キャラクター紹介`, `トップへ戻る` | Sister Princess submenu |
| 3 | `TITLE01.TIM` | `今冬発売予定`, `「電撃G'sマガジン」で好評連載中!` | Sister Princess release banner |
| 4 | `TITLE10.TIM` | `ゲーム紹介`, `キャラクター紹介`, `オートキャラクター紹介`, `おまけ1`, `おまけ2`, `トップに戻る` | Yuukyuu Kumikyoku submenu |
| 5 | `TITLE11.TIM` | `8月発売予定` | Yuukyuu Kumikyoku release banner |
| 6 | `TITLE20.TIM` | `メイキングムービー`, `ゲームコマーシャル`, `topに戻る` | Happy Salvage submenu |
| 7 | `TITLE21.TIM` | `僕のお宝モノはまだまだイッパイ!!` + novels/guides/CDs/DVD/TV drama product list | Happy Salvage promo info screen |
| 8 | `BHELP.TIM` | Full Breakout minigame rules, controls & item descriptions | Clean translucent text box |
| 9–12 | `YG01.TIM`..`YG04.TIM` | Yuukyuu Kumikyoku game intro headings (`悠久組曲とは…`, `悠久キャラとの学園生活`, `課外授業（ミッション）`, `豊富なイベント`) + 4–6 lines of body text each | Clean dark/translucent text boxes |

*(Already English / art-only in `BGT.NFP`: `LOGO0000`, `TITLE99`, `BBG01..07`, `MANZAI`, `SG01..05`.)*

### 2. `SYS.NFP` UI PAKs (14 TIMs, RLE-compressed 156×54 4bpp)

- `XATEST00.PAK` and `XATEST01.PAK` (identical button sets — patch both):
  - `VT01A.TIM` + `VT01B.TIM`: `パソコン起動音その①` (left/right halves of one 312×54 button)
  - `VT02A.TIM` + `VT02B.TIM`: `パソコン起動音その②`
  - `VT03A.TIM` + `VT03B.TIM`: `パソコン警告ボイス`
  - `VT04A.TIM` + `VT04B.TIM`: `目覚ましボイス`
  - `VT05A.TIM` + `VT05B.TIM`: `電話メッセージ`
  - `VT06A.TIM` + `VT06B.TIM`: `雄たけび`
  - `VT07A.TIM` + `VT07B.TIM`: `もどる`

*(Already English in `SYS.NFP`: `BLOCK0.PAK`, `BLOCK1.PAK`, `CHRSEL00.PAK`, `CHRSEL01.PAK`, `MAIN00.PAK`, `TITLE.PAK`.)*

### 3. `SYS.NFP` Character Profile PAKs (109 unique TIMs, uncompressed 4bpp)

- **Sister Princess (`S0101.PAK`..`S1203.PAK`, 38 PAKs):**
  - 12 unique nameplates (`SN0101`..`SN1201`, 216×63 4bpp — each shows kanji + English name; keep or clean up to English).
  - 33 unique profile/message cards (`SP*`, 240×214 4bpp — clean light text on flat dark box).
- **Yuukyuu Kumikyoku (`Y0101.PAK`..`Y3201.PAK`, 63 PAKs):**
  - 32 unique nameplates (`YN0101`..`YN3201`, 216×63 4bpp — katakana/kanji character names).
  - 32 unique stat profile cards (`YP0101`..`YP3201`, 240×214 4bpp — 種族/性別/誕生日/血液型/年齢/身長/体重/3サイズ on flat dark box).

### 4. Disc 2 FMVs & Voice Clips
- `VOICE/HAPPY1.STR` (30.2 s, 320×224): game commercial, Japanese narration + a song caption and an end card. English: `gfx/movies/happy1.tsv` (`s*` rows are subtitles, `c*` rows captions; `frame`..`end` is approximate to half a second).
- `VOICE/HAPPY2.STR` (184.5 s, 320×224): promo for the live-action TV drama, name plates, red title cards, some speech. English: `gfx/movies/happy2.tsv`; `(?)` in `jp` = hard to hear. Narration that only reads a card aloud has no subtitle.
- `VOICE/Z3202243.STR` (4.0 s, 320×224): no text, no speech.
- `VOICE/XA0003.STR` (323.8 s audio-only, 140 XA clips): character voice samples played from `XATEST`; sound only, the button names are translated, the clips stay as they are.
