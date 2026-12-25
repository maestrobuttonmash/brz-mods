# Garrett G30-725 (G-Series II), V-band / V-band, with V-band clamps

**Envelope model for packaging and fitment checks, built from Garrett's published
flange diagram and photos. It is not Garrett factory CAD.**

| | |
|---|---|
| Turbo | Garrett G-Series II G30-725, 54 mm inducer / 67 mm exducer, 350–725 hp |
| Turbine housing kit | 740902-0088: standard rotation, 1.01 A/R, V-band inlet, V-band outlet, external wastegate |
| Turbine wheel | 60 mm inducer / 55 mm exducer |
| Supercore (std rotation) | 934117-5001S |
| Compressor housing | 0.70 A/R |

## Files
- `g30_725.step`: the solid model for import into other CAD tools.
- `g30_725.stl`: a mesh of the same model.
- `g30_725.sc`: the SolidCraft design.
- `build_g30_725.py` generates `g30_725.json`, the SolidCraft build script. To rebuild:
  `python build_g30_725.py && solidcraft-cli run g30_725.json --save g30_725.sc --out g30_725.step --out g30_725.stl`
- `g30_725_iso.png`, `g30_725_side.png` (same view as Garrett's drawing) and `g30_725_section.png` are preview renders.

## Reverse-rotation version
`g30_725_reverse.step`, `.stl`, `.sc` and `_iso.png` are the reverse-rotation turbo: supercore
934121-5001S with turbine housing kit 740902-0098 (1.01 A/R, V-band in and out, external wastegate).
`python build_g30_725.py --reverse` writes `g30_725_reverse.json`; build it the same way.

- The housings, wheels and V-band parts are an exact mirror image of the standard model: compressor
  outlet −X, turbine inlet toward +X. The center housing and its fittings are not mirrored.
- Garrett publishes no separate drawing for it, so the mirroring is an assumption. Bolt lobe and speed
  sensor positions may differ on the real housing.
- A reverse compressor housing does not work on the standard turbo. It needs the reverse supercore and
  a reverse turbine housing.

The sections below describe the standard version. For the reverse one, swap +X and −X.

## Axes
The shaft runs along Z, and Z = 0 is the oil drain axis. The compressor inlet faces +Z,
the compressor outlet +X, the turbine inlet −Y (down), the turbine outlet −Z.
The oil feed is on top (+Y) and the drain on the bottom (−Y).

The two mating flanges with pipe stubs (manifold, downpipe) and the clamps are generic
parts, not Garrett's. Hide them to get the bare turbo.

## Dimensions printed on Garrett's drawing
Garrett publishes no G30-725 drawing. Its G-Series II installer guide says the series
"utilizes Gen I compressor and turbine housings", so this uses the G30 flange diagram:
the G30-660 compressor column (same 54/67 mm wheel size) and the 1.01 V-band turbine column.

| Letter | Feature | Value (mm) |
|---|---|---|
| A | Compressor housing height, outlet collar to lowest bolt lobe | 169.0 |
| B | Compressor inlet face to oil drain axis | 94.5 |
| C | Compressor inlet face to compressor outlet axis | 46.0 |
| D | Compressor inlet face to oil inlet axis | 97.8 |
| E | Turbine inlet face to top of turbine housing | 156.3 |
| G | Oil drain axis to turbine outlet face | 100.5 |
| H | Shaft axis to turbine inlet face | 70.0 |
| | Overall length, inlet face to turbine outlet face (B + G) | 195.0 |
| | Compressor inlet hose | Ø76.2 (3.0") × 26.6 |
| | Compressor outlet hose | Ø51.15 (2.0") × 29.05 |
| | Turbine inlet V-band | Ø76.2 flange, Ø67.2 neck, Ø60 × 1.45 recess, 3.75 thick, 20° |
| | Turbine outlet V-band | Ø90.16 flange, Ø82 × 2.5 recess, 4.23 thick, 20° |
| | Oil drain | Ø13.5, 2× M8 at 38.0, 51 × 24 flange |
| | Oil inlet / water ports | −4AN / M14×1.5 with −6AN, water 4.1 from the oil inlet |

## Not on the drawing: measure before cutting metal
| Feature | Value (mm) | Basis |
|---|---|---|
| **Turbine inlet axis, sideways from the shaft** | 56 (−X) | estimated from a photo, roughly ±6 |
| **Compressor outlet face, sideways from the shaft** | 98 (+X) | estimated from a photo, roughly ±5 |
| Turbine inlet axis along the shaft | 55.5 behind the oil drain | scaled from the side view |
| Compressor outlet axis above the shaft | 58.0 | scaled from the side view |
| CHRA / turbine V-band | Ø94.5, 21.3 behind the oil drain | scaled from the side view |
| Scroll cross-sections, bolt spacing, port depth in X | | estimated from photos |
| Wheels | | correct diameters, simplified straight blades |

The model shows the housings clocked as in Garrett's drawing. The turbine housing can be
rotated on its V-band.

Sources:
- G30 flange diagram: https://www.garrettmotion.com/wp-content/uploads/2019/08/GAM-Glange-Diagram-G30-660-G30-770-G30-900.pdf
- G-Series II installer guide: https://www.garrettmotion.com/wp-content/uploads/2025/03/Garrett-G-Series-II-Product_Guide_For_Installers.pdf
- Product page and photos: https://www.garrettmotion.com/racing-and-performance/performance-catalog/turbo/g-series-ii-g30-725-54mm
