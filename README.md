# TRIDENT

**When one axe isn't enough.**

![Trident on the wall: yellow box with three running Bitaxe Gamma boards](images/trident.jpg)

Three Bitaxe Gamma 601 boards in one aluminium sheet metal box, with a Mean Well LRS-100-5
power supply, an IEC C14 inlet and a small distribution PCB that switches the three 5 V outputs
on one after another. The box stands on a desk or hangs on a wall, boards facing the viewer.

**Mains voltage:** the box contains 230 V wiring. Build it only if you know how to do that safely,
and connect the box and the back plate to protective earth (see ORDER.md, sections 5 and 6).

## Hardware (REV_A)

- [ORDER.md](hardware/REV_A/ORDER.md) – what to order: PCB, parts with LCSC numbers, box, mounting
  hardware, wiring.
- `hardware/REV_A/main` – distribution PCB (KiCad 10): STM32C011, three relays, PTC fuses, screw
  terminals, connector for the panel button. 62 × 77 mm, 2 layers. `production/` has the Gerbers
  and BOM.
- `hardware/REV_A/mech` – sheet metal box and back plate for JLCCNC (Al 5052, 1.5 mm, powder
  coated), built by a FreeCAD script:
  - `fab/` – STEP files to order (box, back plate)
  - `model/` – FreeCAD model and flat pattern (for checking)
  - `build_plate.py` – the source of both; run it with FreeCAD 1.1's `freecadcmd.exe` on Windows
    (needs the SheetMetal add-on and the Bahnschrift font that comes with Windows)
  - `preview/` – rendered previews (`render_*.py`)
- `hardware/datasheets` – datasheets and drawings of the bought parts.

### Wiring

Seen from behind, back plate off. Dashed: cables between the parts and the front plate. Wire types,
lengths and lugs are in [ORDER.md](hardware/REV_A/ORDER.md), section 6.

![Wiring inside the box, seen from behind](images/trident_wiring.png)

### Distribution PCB

<img src="images/trident_pcb.png" alt="Distribution PCB, rendered with all parts" width="500">

## Errata (REV_A)

- **Annular rings too small:** the pads of the screw terminals J1–J5 and the relays K1–K3 leave only
  a 0.4 mm ring around the hole, too little for parts that carry the full load current. Solder them
  with care, or enlarge the pads before ordering the PCB.
- **Box is front-heavy:** standing on a desk with small feet, it tips forward easily, because the
  Bitaxe boards hang in front of the feet. Use large feet in the front holes, or hang it on a wall.

Details and workarounds: [ERRATA.md](hardware/REV_A/ERRATA.md).

## Firmware

`firmware/` is an STM32CubeIDE project. It ramps the three outputs up and down with the panel
button and logs every action on a serial port. Building, flashing and the log format are described
in [firmware/README.md](firmware/README.md).

## License

This project is licensed under the Creative Commons Attribution-NonCommercial 3.0 Unported
(CC BY-NC 3.0) license, see [`LICENSE`](LICENSE).

Third-party parts keep their own licenses:

| Path | Component | License |
|---|---|---|
| `firmware/trident/Drivers/CMSIS/` | Arm CMSIS and ST device files | Apache-2.0 |
| `firmware/trident/Drivers/STM32C0xx_HAL_Driver/` | ST HAL driver | BSD-3-Clause |
| `firmware/tools/`, `firmware/trident/Core/*/common/` | [STM32-common](https://github.com/kiu/STM32-common) | MIT |
| `hardware/datasheets/` | datasheets | copyright of their manufacturers |
