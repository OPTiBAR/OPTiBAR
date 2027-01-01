Settings
========

The settings on the left of the window: the **Basic**, **Special lengths** and **Strips** pages, and the **Type of request** below them.
Hover over the name of a setting in the app for a short description.
**View > Dark theme** switches the app to a dark theme.

## Basic

The **Basic** page has the **General** settings, and those of each type of **Rebars** in a group of its own.

| Setting | Meaning | Unit | Default | Values |
| --- | --- | --- | --- | --- |
| Design code | The code whose detailing rules are applied: development and overlap lengths, minimum steel, spacing limits and bar sizes; see [Design codes](detailing-rules.md#design-codes). Changing it recalculates the **Special lengths**. | | ACI 318 | ACI 318, IS 456:2000, Eurocode 2 |
| Units | The units of the settings and the results: Metric, or Imperial (US); see [Imperial units](#imperial-units). | | Metric | Metric, Imperial (US) |
| Side cover | Distance from the side of the foundation to the ends of the longitudinal rebars. | cm | 5 | up to 20 |
| Length step | The lengths of the longitudinal rebars are rounded up to multiples of this, see [Rounding](../explanation/practical.md#rounding). | cm | 10 | 10, 20, 100 |
| Stock length | Length of the bars the pieces are cut from; longer rebars are spliced from several pieces. | m | 12 | 12 |
| Typical, Diameter | Diameter of the typical rebars. | mm | 18 | the bar sizes of the design code: 8, 10, 12, 14, 16, 18, 20, 22, 25, 28, 32 for ACI 318; 8, 10, 12, 16, 20, 25, 28, 32, 36, 40 for IS 456; 8, 10, 12, 14, 16, 20, 25, 28, 32, 40 for Eurocode 2. A diameter the newly chosen code doesn't have becomes the nearest one. |
| Typical, Interval | Spacing of the typical rebars; a strip gets its width divided by the interval, rounded up. | cm | 20 | up to 100 |
| Additional, Diameter | Diameter of the additional rebars. | mm | 25 | as above |
| Additional, Min. length | Additional rebars with a theoretical length shorter than this are left out. | m | 0.2 | 0 to 2, in steps of 0.1 |
| Shear, Diameter | Diameter of the shear rebars. | mm | 14 | as above |
| Shear, Min. length | Parts of a strip that need shear rebars and are shorter than this get none. | m | 2 | 0 to 5, in steps of 0.5 |
| Shear, Max. types | Maximum number of different shear rebar arrangements in the foundation. | | 4 | 1 to 5 |
| Thermal, Diameter | Diameter of the thermal rebars. | mm | 12 | as above |

The covers of the top and bottom faces are read from the SAFE model.

(imperial-units)=
### Imperial units

With **Units** set to **Imperial (US)**, the foundation is detailed in inches and feet, whatever the units of the SAFE model are.
Switching converts the settings to the nearest value of the other units, and calculates the **Special lengths** again.

| Setting | Unit | Values |
| --- | --- | --- |
| Side cover | in | up to 8 |
| Length step | in | 3, 6, 12; 3 by default |
| Stock length | ft | 40, 60; 40 by default |
| Diameters | | the US bar sizes #3 to #11, for every design code |
| Typical, Interval | in | up to 40 |
| Additional, Min. length | ft | 0 to 6, in steps of 0.5 |
| Shear, Min. length | ft | 0 to 16, in steps of 1 |
| Special lengths | in | |

What the lengths are rounded to is in [Rounding in imperial units](detailing-rules.md#imperial-rounding), and how the results are written in [Results in imperial units](outputs.md#imperial-results).

## Special lengths and Strips

| Setting | Meaning |
| --- | --- |
| Special lengths | The development length (Ld, top and bottom), overlap length (top and bottom) and bend lengths (90° and 135°) of each bar diameter, in cm. Calculated from the materials of the SAFE model when the file is loaded, see [Special lengths](detailing-rules.md#special-lengths). Values left as calculated let the engine apply the design code itself; changed values replace it. |
| Special lengths, Automatic | When checked, the top Ld and the overlaps follow from the bottom Ld. |
| Special lengths, Reset to code values | Restores the calculated values. |
| Strips | The number and diameter of the typical rebars of single strips and levels, instead of the interval. **Set** applies them, **Clear** removes them. |

## Type of request

Below the pages, the same for all of them.

| Value | Meaning |
| --- | --- |
| Computation | Details the foundation once, with the settings above. |
| Analysis | Repeats the detailing for a range of Total and Stack, and compares the rebar mass of each combination. |

The **Number of length types of the additional rebars** depends on the type of request:

| Setting | Meaning | Default | Values |
| --- | --- | --- | --- |
| Total | Maximum number of different lengths of additional rebars in the whole foundation. | 20 | 10 to 40 |
| Stack | Maximum number of different lengths of additional rebars in one stack. | 2 | 1 to 5 |

For an **Analysis**, Total and Stack are ranges: Total from 10 to 20 by default, spanning at most 10; Stack from 2 to 4, spanning at most 2.
