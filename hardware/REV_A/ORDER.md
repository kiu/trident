# Trident REV_A – order list

Everything needed to build one Trident: distribution PCB, sheet metal box, mounting hardware and
wiring. Quantities are for one unit; "+ spare" where small parts get lost or a second try is
likely. Lengths and positions come from `mech/build_plate.py` and `main/trident.kicad_pcb`
(2026-11-21).

## 1. Distribution PCB – JLCPCB

- [ ] **PCB:** `main/production/trident.zip` – 2 layers, 62 × 77 mm, 1.6 mm, 1 oz copper,
  lead-free HASL (or ENIG), qty 5 (minimum)
- [ ] **Stencil** for the hotplate: top side only (all SMD parts are on top), frameless
- No JLC assembly: SMD parts on the hotplate, then the THT parts (relays, terminals) by hand

## 2. PCB parts – LCSC

| Qty | Ref | Part | LCSC | Note |
|---|---|---|---|---|
| 1 | U2 | STM32C011F4P6 (TSSOP-20) | C7373263 | LCSC stock was low (~40): buy 2–3 spares |
| 1 | U3 | ULN2003ADR (SOIC-16) | C7512 | |
| 1 | U1 | XC6206P332MR LDO 3.3 V (SOT-23) | C5446 | |
| 3 | K1–K3 | Omron G2RL-24 DC5 relay, DPDT, 5 V coil | C6866153 | THT |
| 3 | F1–F3 | KUU LSML500/16TC PTC 2920, 5 A hold | C42459879 | |
| 3 | (F1–F3) | 2920L600/24GR PTC 2920, 6 A hold – **backup** | C20627125 | same footprint; fit if the 5 A ones trip warm |
| 5 | J1–J5 | DORABO DB910-6.35-2P screw terminal | C395872 | THT |
| 1 | J6 | IDC box header 2 × 3, 1.27 mm, SMD (SWD) | C42372553 | |
| 1 | J7 | JST PH B4B-PH-SM4-TB, 4 pin, SMD (button) | C160354 | |
| 3 | D1–D3 | LED red 0805 | C5356080 | |
| 2 | C1, C3 | 4.7 µF 0805 | C98192 | |
| 1 | C2 | 1 µF 0805 | C28323 | |
| 2 | C4, C5 | 100 nF 0805 | C49678 | |
| 1 | R1 | 20k 0805 | C4328 | button LED; value chosen on the real board |
| 3 | R2–R4 | 1k 0805 | C17513 | load LEDs D1–D3; value chosen on the real board |
| – | | solder paste (hotplate) | | |

## 3. Box – JLCCNC sheet metal

Both parts Al 5052, 1.5 mm, powder coated **Yellow glossy** (JLCCNC palette), same finish. No drawing, no
threads, no hardware (rivet nuts and earth spots are done after delivery).

- [ ] **Box:** `mech/fab/trident_plate.step` (300 × 125 × 50 mm, four flanges, lips)
- [ ] **Back plate:** `mech/fab/trident_backplate.step` (flat 300 × 125 mm)

## 4. Bought assemblies

| Qty | Part | Note |
|---|---|---|
| 1 | Mean Well **LRS-100-5** (5 V, 18 A) | [datasheet](https://www.meanwell.com/Upload/PDF/LRS-100/LRS-100-SPEC.PDF) |
| 1 | IEC C14 inlet **HCTL DB-14-13P** (LCSC C2885801), screw mount | |
| 1 | IEC power cord C13 (Kaltgerätekabel) | |
| 1 | Square push button **KD2-21 / K2-22** (Yueqing Daier), with LED, panel cut-out 17.2 mm | get the **momentary** version (the drawing also shows a latching one); the firmware expects normally open, momentary |
| 3 | Bitaxe Gamma 601 | |
| 3 | DC pigtail, angled 5.5 × 2.5 mm plug, **18 AWG** (2 × 0.75–0.82 mm²), ~30 cm, round cable ~6 mm | Bitaxe power |

## 5. Mounting hardware

| Qty | Part | Where |
|---|---|---|
| 12 | M3 standoff female-female, **10 mm**, hex ~5.5 mm, **metal** (carries GND to the box) | Bitaxe boards, 4 each, on the plate's front |
| 12 | M3 × 6 screw | from behind through the plate into the Bitaxe standoffs |
| 12 | M3 × 6 screw + washer | Bitaxe boards onto their standoffs |
| 2 | M3 standoff female-female, **20 mm**, metal | distribution PCB, behind the plate |
| 2 | M3 × 5 or × 6 **button head ISO 7380** (head ≤ 1.7 mm) | from the front into the PCB standoffs; heads sit under Bitaxe 3 (~3 mm to its parts) |
| 2 | M3 × 6 screw + washer | distribution PCB onto its standoffs |
| 3 | M3 × 6 screw | from below through the bottom flange into the PSU (max 5 mm into the PSU) |
| 4 | M3 blind rivet nut, flat head, body Ø4.8 × 9, grip ~1.5 mm (Nietmutter) + spares | lips, for the back plate |
| 4 | M3 × 6 screw + washer (back plate holes are Ø4.0) | back plate into the rivet nuts |
| 2 | M3 × 8 screw + nut + washer | IEC inlet |
| 2 | M4 × 10 bolt + nut + 2 toothed washers (Zahnscheibe) each | earth bolts: box left flange, back plate |
| 2 + 2 | M4 rubber feet, **≥ 8 mm high**: front Ø25–30 mm, rear Ø12–14 mm (not taller than the front ones) | bottom flange; large front feet because the box is front-heavy (ERRATA E2); height clears the PSU screw heads and lets air into the bottom vents |
| 3 | rubber grommet: inside 6, hole 7.5–8, outer 10.5–11, slot 2 mm | Bitaxe cable holes (Ø8) |

## 6. Wiring

**Mains (230 V)** – H05V-K or H07V-K stranded, **1.0 mm²**:

| Wire | Colour | From → to | Ends |
|---|---|---|---|
| L | brown | IEC inlet → PSU AC/L | 4.8 mm fully insulated female spade → fork M3.5 |
| N | blue | IEC inlet → PSU AC/N | 4.8 mm fully insulated female spade → fork M3.5 |
| PE | green-yellow | IEC inlet → box earth bolt (M4) | 4.8 mm fully insulated female spade → ring M4 |
| PE | green-yellow | box earth bolt → PSU FG | ring M4 → fork M3.5 |
| PE | green-yellow, ~30 cm (back plate must come off) | box earth bolt → back plate earth bolt | ring M4 → ring M4 |

Lengths from `mech/preview/trident_wiring_sketch.png`: L, N and PE earth bolt → PSU FG about
**40 cm** each (they leave the PSU at its terminal end and run over the PSU to the inlet, away from
the 5 V side); PE inlet → earth bolt 10 cm; PE jumper to the back plate 30 cm. Buy 1.5 m of each
colour.

**5 V (PSU → PCB)** – H07V-K stranded, **1.5 mm²**, 10–15 cm each (cut to fit). The PSU has two +V and two
−V screws, J1 is +5 V on both pins, J2 is GND on both: one wire per screw splits the ~12 A.

| Wire | Colour | From → to | Ends |
|---|---|---|---|
| 2 × | red | PSU +V (pins 6, 7) → J1 pins 1, 2 | fork M3.5 → ferrule 1.5 mm² |
| 2 × | black | PSU −V (pins 4, 5) → J2 pins 1, 2 | fork M3.5 → ferrule 1.5 mm² |

**Bitaxe outputs:** the 3 pigtails through the grommets into J3–J5 (+ pin 1, GND pin 2), bare
ends with **ferrules 1.0 mm²** (fits 18 AWG = 0.82 mm²).

**Button (J7):** JST PH 4-pin cable, ~15 cm (J7 sits next to the button): housing PHR-4 + 4 × SPH-002T-P0.5S crimp contacts
(or a pre-crimped JST PH 4-pin lead), soldered to the button's tabs, heat shrink on each tab.
Pin 1 button, pin 2 LED (via R1), pins 3/4 GND.

**Crimp parts to have** (insulated, red = 0.5–1.5 mm²):

| Qty (+ spare) | Part |
|---|---|
| 3 | female spade 4.8 × 0.8 mm, **fully insulated** (Flachsteckhülse vollisoliert), red |
| 7 | fork terminal M3.5 (Gabelkabelschuh), red – PSU terminals: L, N, FG, 2 × +V, 2 × −V |
| 4 | ring terminal M4 (Ringkabelschuh), red – earth bolts |
| 4 | ferrule 1.5 mm² (Aderendhülse), insulated |
| 6 | ferrule 1.0 mm², insulated |
| – | heat shrink tubing, cable ties |

## 7. Programming and tools

- SWD cable for J6 (2 × 3, 1.27 mm IDC) to the ST-Link
- Crimp pliers for insulated lugs and for ferrules; JST PH crimp tool (or pre-crimped leads)
- Hand rivet nut tool (M3)
- Hotplate + solder paste
- Something to scrape/grind the powder coat off at the two earth spots (inside, ~Ø12)
