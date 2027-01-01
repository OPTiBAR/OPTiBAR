# OPTiBAR

[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](./LICENSE)
[![Commercial license available](https://img.shields.io/badge/Commercial_license-available-green.svg)](#-license)


<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg"/>
    <img src="assets/logo.svg" alt="OPTiBAR Logo" width="150"/>
  </picture>
</p>

[📚 Read the full documentation](https://optibar.github.io/OPTiBAR/)  

OPTiBAR turns the design results of a concrete mat foundation in **CSI SAFE** into a rebar detailing map. It places the typical, additional and shear rebars, then reduces the number of different bar lengths with an optimization that keeps the extra steel as small as possible, so the drawing stays practical to cut, place and check.

## ✅ What It Does

- **Reads the SAFE model and design results** from the Access database (`.accdb` / `.mdb`) that SAFE exports.
- **Computes the rebar detailing** of every design strip: theoretical lengths from the required steel, required lengths from the code (development length and effective depth), and practical lengths rounded and reduced to the number of length types you allow.
- **Analyses scenarios**: compares the rebar mass for a range of allowed length types, so you can pick a good trade-off.
- **Produces drawings and reports**: a DXF detailing map (opens in AutoCAD, AutoCAD LT, BricsCAD and free viewers), a PDF sketch, the results as JSON with a readable summary, and the tables of the results as an Excel workbook, CSV files or JSON.
- **Metric or imperial**: details in meters with metric bars, or in feet and inches with US bar sizes.
- **Works offline** through a desktop app, or from Python.

## ❌ What It Doesn't Do

- Does not perform **structural analysis** or modeling; it only processes the design results of SAFE.
- Does not handle **3D visualization** of rebar placement; only 2D detailing maps.

## 🛠️ Installation

### Prerequisites

- Windows (reading SAFE's Access files needs a Windows ODBC driver)
- Python 3.13 or higher, or [uv](https://docs.astral.sh/uv/)
- The **Microsoft Access ODBC driver**, from the [Microsoft Access Database Engine 2016 Redistributable](https://www.microsoft.com/en-us/download/details.aspx?id=54920). Install the 64-bit version for 64-bit Python. OPTiBAR tells you when it is missing.

Clone the repository and run the app with uv:

```bash
git clone https://github.com/OPTiBAR/OPTiBAR.git
cd OPTiBAR
uv run main.py
```

Or install it with pip and start it with the `optibar` command:

```bash
pip install git+https://github.com/OPTiBAR/OPTiBAR
optibar
```

### Building the Windows installer

You can build a Windows installer that doesn't need Python: it installs OPTiBAR with a Start-menu entry and an uninstaller. It needs uv and [Inno Setup 6](https://jrsoftware.org/isinfo.php) (`winget install JRSoftware.InnoSetup`):

```powershell
powershell -ExecutionPolicy Bypass -File packaging\windows\build.ps1
```

The script freezes the app with PyInstaller into `dist\OPTiBAR`, then packs it into `dist\installer\OPTiBAR-<version>-Setup.exe`, using the version in `pyproject.toml`. The installer doesn't include the Access ODBC driver, because Microsoft doesn't allow redistributing it. If the driver is missing, the installer offers a link to download it.

### Desktop entry on Linux

Reading SAFE's Access files needs Windows, but the app itself also opens on Linux, for development. To give it its icon and an entry among the apps there:

```bash
uv run python packaging/linux/install.py
```

`--remove` takes them away again.

## How to use

### 🖱️ Desktop app

1. In SAFE, export the model to an Access database, including the **Model Definition** and **Design Results** tables.
2. Press **Open…** (or **File > Open**, Ctrl+O) and choose the `.accdb` / `.mdb` file. The status bar at the bottom says whether it loaded.
3. In the settings on the left, choose **Computation** for one detailing, or **Analysis** to compare a range of length types. Adjust diameters, spacing, cover and the number of length types, and optionally the **Special lengths** and the typical rebars of single **Strips**. Press **Calculate**.
4. The **Results** on the right show the mass summary and warnings. Save the results (JSON and summary), use **Export tables…** for the tables (Excel, CSV or JSON), or save the **DXF drawing** or the **PDF drawing**. For an analysis, **Mass diagram** plots the mass against the number of length types. When you change a setting, a warning says the results are out of date until you calculate again.

See the [tutorial](https://optibar.github.io/OPTiBAR/tutorials/first-map.html) and the [how-to guides](https://optibar.github.io/OPTiBAR/how-to/index.html) for details.

### 🐍 Python

```python
from optibar.core.parser.parse import V16Parser
from optibar.core.run import run_calculation
from optibar.core.sketch.dxf import DxfDrawing

parser = V16Parser("foundation.accdb")
foundation = parser.get_foundation()
parser.close()

config = {
    "diameter": {"typical": 18, "additional": 25, "thermal": 12, "shear": 14},  # mm
    "typical_arrangement": {"method": "INTERVAL", "value": 0.2},               # m
    "side_cover": 0.05,                                                          # m
    "elimination": {"additional": 0.2, "shear": 2.0},                           # m
    "type_number": {"total": 20, "stack": 2, "shear": 4},
}
output = run_calculation(foundation, config)
DxfDrawing(output["data"]).save("foundation.dxf")
```

There is no command line interface yet.

## 💬 Community and support

- **Questions and ideas**: write in the [discussions](https://github.com/OPTiBAR/OPTiBAR/discussions).
- **Problems**: open an [issue](https://github.com/OPTiBAR/OPTiBAR/issues).
- **What comes next**: see the [roadmap](https://github.com/OPTiBAR/OPTiBAR/issues/31).
- **New versions**: choose **Watch > Custom > Releases** at the top of this page.
- **Your project**: show what you detailed with OPTiBAR in [Show and tell](https://github.com/OPTiBAR/OPTiBAR/discussions/categories/show-and-tell). It is public, so leave out what your customer doesn't want to share.

Did OPTiBAR save you time? Give it a ⭐ and tell a colleague: that is how other engineers find it.

## 👥 Contributors

- [**Sina Hajikazemi**](https://sinahkazemi.github.io)
- [**Amir Salar**](https://github.com/AmirSLRM)

## 🤝 How to Contribute

The most valuable contribution is what you learn by using OPTiBAR on real projects:

- **Report bugs.** Open an [issue](https://github.com/OPTiBAR/OPTiBAR/issues/new) with the version of OPTiBAR, what you did, what you expected and what happened instead. A small model that shows the problem helps most, if you are allowed to share it.
- **Suggest features.** Tell us in the [Ideas](https://github.com/OPTiBAR/OPTiBAR/discussions/categories/ideas) what you need and how it would help in your work.
- **Share your solution, if you have one.** Describe it in the issue or the idea: the approach, a formula, a clause of the code or a sketch.

**We don't accept pull requests.** With AI tools, writing the code is no longer the hard part; knowing what is wrong or missing, and how it should work, is. So please describe the problem and your solution in words, and we will write the code. You are still free to change your own copy under the [license](#-license).

## 🧪 Running the tests

Run the tests as the CI does:

```bash
uv run pytest src/optibar/core/tests -W error
uv run pytest src/optibar/gui/tests
```

Without the Microsoft Access ODBC driver, the tests take the tables of the sample Access files from the JSON files next to them,
and only the tests of reading Access files are skipped. After changing a sample file, write its JSON again with
`uv run python -m optibar.core.tests.parser.sample_tables`.

SAFE models that must not be published, such as those of customers, stay out of the repository. To test with them,
set `OPTIBAR_MODELS` to their folder: every `.accdb` and `.mdb` file in it must load and detail with each design code,
or be refused with the message the app shows.

```bash
OPTIBAR_MODELS="/path/to/models" uv run pytest src/optibar/core/tests/models -W error
```

`src/optibar/core/tests/models/data_files` has such models as JSON, without the names of the customers and projects.
They need no Access ODBC driver, and only run when you ask for them:

```bash
OPTIBAR_MODELS=src/optibar/core/tests/models/data_files uv run pytest src/optibar/core/tests/models
```

To add the models of a folder, run `uv run python -m optibar.core.tests.models.anonymize "C:/path/to/models"`, and check
the names it prints before you commit.

## 📄 License

OPTiBAR is dual-licensed. You can use it under either of these:

- **GNU Affero General Public License v3.0 (AGPL-3.0)**: free to use, study, modify and share. If you distribute OPTiBAR, a modified version, or software that includes it, or if you let people use a modified version over a network (for example as a web service), you must make the complete source code available to them under the AGPL. See the [LICENSE](LICENSE) file for the full terms.
- **Commercial license**: for companies that want to build OPTiBAR into a closed-source product or service, or offer it as a hosted service without releasing their source code. Contact [sina.hkazemi@gmail.com](mailto:sina.hkazemi@gmail.com) for terms.

Using the unmodified desktop app to produce detailing drawings for your own projects is allowed under the AGPL; you don't need a commercial license for that.
