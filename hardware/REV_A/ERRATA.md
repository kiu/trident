# Trident REV_A – errata

Known faults of the REV_A distribution PCB and box (as ordered), their workaround, and the fix for
the next revision.

| # | Area | Status |
|---|---|---|
| E1 | Annular rings of the screw terminals J1–J5 and relays K1–K3 too small | solder with care on REV_A; library footprints fixed, board file unchanged |
| E2 | Box is front-heavy and tips forward on a desk | large feet in the front holes, or wall mounting; box unchanged |

## E1 – Screw terminals J1–J5 and relays K1–K3: annular rings too small

**Fault** (found 2026-12-11 on the first board, SMD parts fitted). The pads are 2.4 mm around a
1.6 mm hole, so the ring is only 0.4 mm wide. That leaves little solder and little hold for
terminals that carry about 6 A per pin (J1, J2) or 4 A (J3–J5) and take the force of the screws
and wires. The copper around the pads is not the limit: each pin connects to its zones with
4 spokes of 1.0 mm on both layers.

The relay contacts K1–K3 have the same weakness (2.0 mm pad, 1.3 mm hole, 0.35 mm ring), without
the screw forces.

**Workaround (REV_A).** Solder J1–J5 and K1–K3 with a large tip and enough heat for the solder to fill the
hole up to the top side, and leave a full fillet on the bottom. Support the terminal body when
tightening its screws. Avoid desoldering: a ring this small lifts easily.

**Fix.** Larger pads in the library footprints (done 2026-12-11):

- `claude_TerminalBlock_DORABO_DB910-6.35-2P_1x02_P6.35mm`: 4.0 mm (ring 1.2 mm)
- `claude_Relay_DPDT_Omron_G2RL-2`: 3.0 mm on all 8 pins (ring 0.85 mm)

The REV_A board file stays as ordered. Before a reorder, enlarge the pads of J1–J5 and K1–K3 to
these sizes, refill the zones and run DRC.

## E2 – Box is front-heavy and tips forward

**Fault** (found 2026-12-11 on the first box). The Bitaxe boards with their heatsinks and fans hang
in front of the front plate, but the feet sit under the bottom flange behind it: the front foot
holes are about 11 mm behind the front face. With small feet the centre of gravity is only a few
millimetres behind the front feet (estimated, about 7 mm), so a light touch or a pull on a cable
tips the box forward.

**Workaround (REV_A).** One of these:

- Large feet (Ø25–30 mm, at least 8 mm high) in the two front holes, so they reach past the front
  face. Feet in the rear holes must not be taller than the front ones.
- A flat bar under each side, screwed to both foot holes and reaching about 50 mm to the front,
  with feet at its ends.
- Hang the box on a wall with the keyholes in the back plate.

**Fix.** Feet or a bottom flange that reach further to the front.
