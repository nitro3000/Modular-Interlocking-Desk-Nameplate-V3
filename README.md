# Modular Interlocking Desktop Nameplate V3 Eco (Stand & Drawer Only)

Time- and filament-optimized **Stand & Drawer** for the symmetric `49° / 49°` double-sided desk nameplate system — **100% compatible** with every snap-on logo, letter, subtitle bar, pen holder, wide cup, cable catcher, card cradle, L-shaped phone clip, and flag/status gadget in the [V2 repository](https://github.com/nitro3000/Modular-Interlocking-Desk-Nameplate-V2) (not duplicated here since they are unchanged).

---

## Verified OrcaSlicer Savings (V2 vs. V3 Eco)

*(Anycubic Kobra X `0.4 mm` nozzle, Supports OFF, Brim OFF — both V3 `.3mf` plates verified headless in OrcaSlicer `v2.5.4` with `rc = 0`, **`0` warnings**)*

| Part | V3 Eco Files | V3 Layers / Time / PLA | V2 Time / PLA | Savings |
| :--- | :--- | :--- | :--- | :--- |
| **V3.1 Eco Stand** (`200.00 × 103.49 × 60.00 mm`) | [`v3_1_stand_eco_single_color.3mf`](v3_1_stand_eco_single_color.3mf) · [`.stl`](v3_1_stand_eco_single_color.stl) | `250` layers · **`3h 16m 06s`** · **`100.67 g`** (`0` warnings) | `4h 29m 09s` · `144.73 g` | **`-1h 13m` · `-44.1 g`** |
| **V3.2 Eco Drawer** (`195.40 × 87.32 × 49.59 mm`) | [`v3_2_drawer_eco_single_color.3mf`](v3_2_drawer_eco_single_color.3mf) · [`.stl`](v3_2_drawer_eco_single_color.stl) | `207` layers · **`1h 36m 11s`** · **`61.05 g`** (`0` warnings) | `2h 00m 56s` · `69.06 g` | **`-25m` · `-8.0 g`** |
| **Combined Total** | — | **`4h 52m 17s`** · **`161.72 g`** | `6h 30m 05s` · `213.79 g` | **`-1h 38m (-25%)` · `-52.1 g (-24%)`** |

---

## What Changed in V3
- **Open bottom cutout window** under the drawer tunnel (hidden on the desk, eliminates infill & retractions).
- **4 standout circular anti-slip corner pads (`Ø 16.0 mm` each, flat on `Z = 0`)** — plenty of room for standard `12 mm` adhesive rubber feet.
- **Thinner eco walls & floor:** stand `FLOOR_MM = 2.4 mm` (was `3.2`), `FRONT_WALL = 3.2 mm` (was `4.5`); drawer `DRAWER_WALL = 1.6 mm` (exact `4` perimeters @ `0.4 mm`, was `2.0`), `DRAWER_TRAY_H = 18.0 mm` (was `22.0`).
- **Keeps all V2 upgrades:** 14 `Standard (0.00 mm)` grooves on both front & back, **9 right-side horizontal grooves** (opposite drawer opening), flat-bottom drawer + **click-in detent latch**.
- **Pre-configured Kobra X `.3mf` profile:** `0.24 mm` layer height + `adaptive_layer_height`, `10%` `gyroid` infill, `3` top / `3` bottom shell layers, `2` walls.

---

## Regenerating V3
Requires the helper modules (`generate_modular_nameplate.py`, `generate_nameplate.py`, `kobra_x_profiles.py`, `orca_3mf.py`) from the V2 repository's `3_cad_scripts/`:
```bash
python3 generate_modular_v3.py
```
