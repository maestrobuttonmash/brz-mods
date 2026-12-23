# HKS GTIII-RS, as supplied in the HKS kit for the Subaru BRZ / Toyota 86

**Envelope model for packaging and fitment checks. HKS publishes no outline drawing, so most
positions were measured from HKS's own pictures. It is not HKS factory CAD.**

| | FA20 (ZC6 / ZN6) | FA24 (ZD8 / ZN8) |
|---|---|---|
| HKS kit | 11001-KT001 | 11001-KT007 |
| Kit boost | 85 kPa | 65 kPa |
| Turbine A/R | not found | 0.80 (some resellers list 0.60) |
| Wastegate port | standard | enlarged |

Both kit manuals show the same turbo photos, brackets, studs and gaskets, so this one model is
used for both cars. The A/R and wastegate port differences are not modelled.

The universal GTIII-RS (14001-AK032) has different housings: a 100 mm inlet and a 4-bolt
outlet. Do not use this model for it.

## Files
- `hks_gtiii_rs.step`: the solid model for import into other CAD tools.
- `hks_gtiii_rs.stl`: a mesh of the same model.
- `hks_gtiii_rs.sc`: the SolidCraft design.
- `build_hks_gtiii_rs.py` generates `hks_gtiii_rs.json`, the SolidCraft build script. To rebuild:
  `python build_hks_gtiii_rs.py && solidcraft-cli run hks_gtiii_rs.json --save hks_gtiii_rs.sc --out hks_gtiii_rs.step --out hks_gtiii_rs.stl --chord 0.05 --flat-faces compact --curved-faces chord`
- `hks_gtiii_rs_iso.png`, `hks_gtiii_rs_side.png` and `hks_gtiii_rs_section.png` are preview renders.

## Axes
Same convention as the Garrett G30-725 model. The shaft runs along Z, and Z = 0 is the oil
drain axis. The compressor inlet faces +Z, the turbine inlet −Y (down), the turbine outlet −Z.
The compressor outlet leaves toward **−X** (on the Garrett model it is +X).

## Published dimensions
| Feature | Value (mm) | Source |
|---|---|---|
| Compressor wheel, inducer / exducer | 55.3 / 65 | HKS |
| Turbine wheel, inducer / exducer | 56 / 49.1 | HKS |
| Compressor inlet / outlet hose bore | Ø80 / Ø60 | HKS kit manual |
| Turbine inlet | T25: 91.4 × 62 flange, 73 × 40 holes, 49.3 × 38 port | HKS states T25; sizes from Garrett's T25 flange drawing |
| Turbine outlet studs | 5× M8 | HKS kit manual |

## Measured from pictures: check on the real turbo before cutting metal
Allow about ±5 mm on positions, and about ±10 mm at the compressor outlet mouth and actuator.

| Feature | Value (mm) |
|---|---|
| Compressor inlet face | Z = +96 |
| Turbine outlet face | Z = −111 (207 overall) |
| Turbine inlet flange centre | X −42, Y −84 (face), Z −52, 12 thick, long side along the shaft |
| **Compressor outlet mouth centre** | X −164, Y +113, Z +112 |
| Turbine outlet studs (X, Y) | (34.7, 22.2), (−19.6, 26.3), (−55.9, 11.1), (25.8, −32.9), (−39.1, −53.3) |
| Wastegate port centre (X, Y) | −38.3, −16.8 |
| Actuator axis (X, Y) | −48, −80 |

The stud pattern came from the gasket photo (fit within 2 mm). Trace a real gasket
before making a downpipe flange.

## Simplified or left out
- Wheels have the correct diameters but simple straight blades.
- Scroll sections, wall thickness and internal passages are estimates.
- The kit's oil feed and water lines are not modelled, only their fittings and the oil drain pipe. Allow room for them.

## Sources
- FA20 kit: https://www.hks-power.co.jp/en/product_db/turbo/db/20198
- FA20 manual: https://www.hks-power.co.jp/product_search/product/download/3846/en/11001-KT001.pdf
- FA24 kit: https://www.hks-power.co.jp/en/product_db/turbo/db/33551
- FA24 manual: https://www.hks-power.co.jp/product_search/product/download/5379/en/11001-KT007_e.pdf
- CAD renders and wheel sizes: https://www.hks-power.co.jp/en/product/turbo/bot/86-brz.html
- Universal GTIII-RS: https://www.hks-power.co.jp/product_db/turbo/db/19384
