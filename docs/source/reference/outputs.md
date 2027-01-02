Outputs
=======

## DXF drawing

**DXF drawing** saves the detailing map as a DXF file in meters. It opens in AutoCAD, AutoCAD LT, BricsCAD and free DXF viewers, and can be saved as DWG from any of them.

The drawing is laid out in model space as a row of sheets, each with the foundation plan, grids, grid dimensions and columns:

1. Name and width of the strips
2. Top typical rebars, X and Y direction
3. Top additional rebars, X and Y direction
4. Bottom typical rebars, X and Y direction
5. Bottom additional rebars, X and Y direction
6. Shear zones, hatched by shear type

Every bar is labelled with its number, diameter and length, for example `4Ø25-L=4.8`, and follows the mid line of its strip.

![A plan sheet: top additional rebars of the X direction](../_static/images/dxf_plan.svg)

Additional rebars are drawn in two colors, so the drawing is easier to check:

- **Blue** (layers `Additional Rebar Top` and `Additional Rebar Bottom`): each bar is a stack of its own.
  Neighbouring bars can overlap, because their practical lengths are longer than their required lengths, but they don't need an overlap length there.
- **Magenta** (layer `continuous Rebar`): one bar longer than the 12 m stock length, made of several pieces.
  Where these pieces overlap, the overlap is the overlap length of the bar, from its development length with the rule of the design code, see [Design codes](detailing-rules.md#design-codes).

![Blue bars are separate stacks; the magenta bar is longer than 12 m and spliced](../_static/images/dxf_splice_colors.svg)

After the sheets come a section of every shear type, with its stirrups and label,

![Shear type sections](../_static/images/dxf_sections.svg)

followed by the tables: overlap lengths, number of length types, the piece list of every rebar type with its bar shape and weight, the mass summary and the concrete volume. Last are the moment diagrams of every strip, with the resisting moment φMn and the ultimate moment Mu along the strip, top and bottom.

![The tables](../_static/images/dxf_tables.svg)

A piece list has one row per cut length, so it can have more rows than the number of length types you allowed: a bar longer than 12 m is cut into several pieces, and its last piece has a length of its own.
The table of a rebar type is left out when the foundation has none of them, for example the thermal rebars.

The moment diagrams only count the tension steel, so the drawn resisting moment is a little lower than the real one. It follows the chosen design code; see [Resistant Moment](../explanation/moment.md).

Each kind of object is on its own layer, for example `Typical Rebar Top`, `Additional Rebar Bottom`, `Rebar Text`, `Dimension`, `Table` or `Moment Resistance`, so parts of the drawing can be hidden or restyled. Every object takes its color and lineweight from its layer, so the drawing prints with its line weights either way: with the lineweights of the layers, or with a color dependent plot style (CTB) that gives each color a pen weight.

Below the sheets are the **cutting plans**: one or more portrait sheets per bar diameter, saying how to cut the pieces from 12 m stock bars.
Each row is a cutting pattern with the number of bars to cut that way, the pieces drawn to scale with their lengths, the waste (`w`), and the position of each piece in the piece lists, for example `A5` for the fifth row of the additional rebars.

![A cutting plan](../_static/images/dxf_cutting.svg)

The plans use as few stock bars as possible, and every piece is cut exactly as many times as needed. They are solved exactly with an arc-flow integer program, which proves that no plan uses fewer bars. Its linear relaxation is solved first, and the number of bars it gives, rounded up, is a lower bound that is nearly always the optimum, so the integer program can stop as soon as it reaches it.

The line under each sheet gives the number of bars, whether the plan is proven optimal, and the waste. If the time limit stopped the solver before the proof, it says "not proven optimal" with the fewest bars any plan could use. The PDF drawing and the report show the same.

## PDF drawing

**PDF drawing** saves an A4 sketch: one page per strip with its top and bottom additional rebars, followed by the mass summary, the technical specifications, the piece lists and the cutting plans. It is meant for a quick check, the DXF is the detailing map.

(imperial-results)=
## Results in imperial units

With **Units** set to **Imperial (US)**, see [Settings](settings.md#imperial-units):

- The **DXF drawing** is in inches instead of meters, with architectural units. Bars are labelled like `4-#8 x 15'-9"`, shear rebars like `2-#4 @ 6"`. Weights are in lb, the concrete in yd³, strengths in psi and moments in kip-ft.
- The **PDF drawing** and the report write bar lengths in feet and inches, and masses in US tons (2000 lb).
- The **exported tables** have numbers, so they can be summed: lengths in decimal feet, covers, spacings, bends and overlaps in inches, weights in lb and masses in US tons. The bar size is a text, for example `#8`.
- The **results file** stays in meters, tons and mm, so programs that read it don't need to convert. `technical_spec` says which units were chosen (`units`: `metric` or `imperial`) and the stock length (`stock_length`, in m).

(results-file)=
## Results file and summary

**Save** writes two files, for example `foundation_calculation.json` and `foundation_calculation_summary.txt`.

The **summary** is the text of the Report box, headed by the input file and the main settings, and ends with every pattern of the cutting plans. It is meant for reading and for attaching to a report.

The **JSON file** holds everything needed to reproduce or post-process the result:

| Key | Content |
| --- | --- |
| `optibar_version` | The OPTiBAR version that produced the result. |
| `created` | Date and time of saving. |
| `input_file` | The SAFE database the project was loaded from. |
| `calc_type` | `calculation` for a computation, `analysis` for an analysis. |
| `config` | The settings of the calculation. |
| `result` | The engine output, see below. |

For a computation, `result` has a `data` key with the detailed foundation, and `warnings` when there are any.
When the number of length types is too small to be feasible, `result` has an `errors` key with `min_feasible_num`, the smallest total number of length types that works.

The main parts of `result["data"]` are:

| Key | Content |
| --- | --- |
| `summary` | Rebar mass in tons by type and level, and the concrete volume in m³. |
| `pieces` | The piece list of the typical, thermal, additional and shear rebars: diameter, length, number and bends. |
| `strips` | Per strip: geometry, the bars of every row with their practical stations and bends, shear zones, and the moment diagrams. |
| `technical_spec` | Materials, covers, the special lengths per diameter, and the numbers of length types used. |
| `shear_types` | The shear arrangements: diameter, number of legs and spacing. |
| `areas`, `columns`, `grid` | The foundation outline, openings, columns and grid lines. |
| `cut` | The cutting plan of every diameter: stock length, number of bars, waste, whether the plan is proven optimal (`optimal`) and the fewest bars any plan could use (`lower_bound`), and the patterns with their pieces. |

For an analysis, `result` is a list with the `data` part of every combination, or `{}` where a combination isn't feasible.

(exported-tables)=
## Exported tables

**Export tables…** saves the results as tables, for a spreadsheet or another program. The file type sets the format:

- **Excel workbook** (`.xlsx`): a sheet per table, with the headers frozen and filters on. It also opens in Google Sheets and LibreOffice Calc.
- **CSV files** (`.zip`): a zip with a CSV file per table, numbered in the order below, for example `02_mass_summary.csv`. The files are UTF-8, so Excel shows Ø and ³ correctly.
- **JSON tables** (`.json`): `meta`, and `tables` with the columns of every table, each with its name and unit, and the rows as objects keyed by column name. Unlike the results file, it holds the tables, not the engine output.

The values are numbers, not text, so they can be summed and sorted; the units are in the column headers, for example `Length (m)`. An empty cell means the value doesn't apply, for example the top mass of the shear rebars.
The first sheet, or `00_about.csv`, says which OPTiBAR version made the file, when, from which input file, and whether it is a computation or an analysis.

For a computation, the tables are:

| Table | Content |
| --- | --- |
| Settings | Every setting of the calculation, by its name in the window, with its unit. |
| Mass Summary | Rebar mass in t by type, top and bottom, and the total. |
| Typical Rebars, Thermal Rebars, Additional Rebars | The piece lists: position (`T1`, `A3`, ...), diameter, shape (straight, or bent at one or both ends), number, length and weight in kg. The positions are those of the drawing and the cutting plans. |
| Shear Rebars | The piece list of the stirrups: position (`S1`, ...), diameter, number, length and weight. |
| Shear Types | The shear arrangements: diameter, number of legs and spacing. |
| Cutting Plans | Per diameter: stock length, number of bars, whether the plan is proven optimal, the fewest bars any plan could use, waste and number of patterns. |
| Cutting Patterns | Every pattern: the number of bars to cut that way, its pieces with their positions, the used length and the waste. |
| Bars | Every bar along every strip: strip, level, typical or additional, row, number, diameter, start and end along the strip, length, bends, and whether it is spliced from several pieces (one row each). |
| Shear Zones | Every shear zone: strip, shear type, start, end and length. |
| Specifications | Concrete and steel strength, covers, the numbers of length types and the concrete volume. |
| Rebar Specifications | Per diameter: bend lengths, development lengths and overlap lengths, top and bottom. |
| Warnings | The warnings of the report: warning, strip, level, the value and its limit. |

When the number of length types is too small to be feasible, the file has **Settings** and **Errors**, with the smallest total number of length types that works.

For an analysis, the file has **Settings** and **Analysis**: a row per combination of Stack and Total with the mass of the typical, thermal and additional rebars, their total, and the shear rebars. A combination that isn't feasible has no masses.
