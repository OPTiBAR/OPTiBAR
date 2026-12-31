The window
==========

OPTiBAR has one window: the menus in the title bar, the input file below it, the settings on the left, the results on the right and a status bar at the bottom.
The border between the settings and the results can be dragged. On a screen too low for all the settings, the **Basic** page scrolls.

![The OPTiBAR window with the results of the sample foundation](../_static/images/gui_results.png)

## Input file

| Part | Meaning |
| --- | --- |
| File name and folder | The Access file that is loaded; hover over the name for the full path. |
| **Reload** | Loads the same file again, for example after exporting it from SAFE again. |
| **Open…** | Chooses an Access file (`.accdb` or `.mdb`) and loads it. |

The state of the input file is on the left of the status bar. Click it to scroll the report to the input file.

| Status | Meaning |
| --- | --- |
| No file loaded | No file was opened yet. |
| Loading… | The file is being read. |
| ✓ Loaded | The file is loaded; the calculation can start. |
| ⚠ Loaded with … warnings | The file is loaded, with warnings in the report, for example more than one concrete material. |
| ✗ Not loaded: a table is missing | The export doesn't have a table OPTiBAR needs; the report names it, see [SAFE input](safe-input.md). |
| ✗ Not loaded: no designed strips | The model has no design strips, or they have no design results; draw the strips in SAFE, run the design and export again. |
| ✗ Not loaded: the file could not be read | The file is not a SAFE export OPTiBAR can read. |
| ✗ Access ODBC driver missing | The Microsoft Access ODBC driver is not installed; the report links to its download page, see [Install OPTiBAR](../how-to/install.md). |

Loading a file, or failing to load one, clears the results. **Calculate** is available only while a file is loaded.

## Settings

The left side holds the settings in three pages, **Basic**, **Special lengths** and **Strips**, then the **Type of request** with the number of length types, see [Settings](settings.md), and **Calculate**.
Hover over the name of a setting for a short description.
While a calculation runs, **Calculate** turns into **Stop**, and the right of the status bar shows its progress: **Running**, then **Finished**, **Stopped** or **Failed**.

## Results

The buttons below the title save the results, see [Outputs](outputs.md): **Save** and **Export tables…** after any calculation, **PDF drawing** and **DXF drawing** after a computation, and **Mass diagram** after an analysis. The mass diagram opens in its own window, with a choice of **Total** or **Additional** mass.

After a computation, a row of cards gives the main numbers: the total steel with the shear rebars in it, the typical and the additional rebars, and the waste of the cutting plans.
The report below them shows the input file at the top, and the results of the last calculation below it: the mass summary, the cutting plans and the warnings.

When a setting changes after a calculation, a warning below the buttons says the results are out of date.
The results stay readable; press **Calculate** to update them. The warning goes away when the settings are the same as those of the results again.

![The warning that the results are out of date](../_static/images/gui_stale.png)

## Menus and keys

| Menu | Command | Key |
| --- | --- | --- |
| File | Open… | Ctrl+O |
| File | Reload | F5 |
| File | Exit | |
| View | Dark theme | |
| Help | Documentation, Questions and feedback…, Star OPTiBAR on GitHub, Check for updates…, About | |

**Alt** and the first letter of a menu, for example **Alt+F**, open it. In an open menu or dropdown list, the arrow keys move, **Enter** chooses and **Esc** closes.
