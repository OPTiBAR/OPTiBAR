Detailing Rules
===================================

This page lists the rules OPTiBAR follows when it places the longitudinal rebars of a strip: which bars go in, how many, and how far they run.
Every strip has a top and a bottom level, and each level is detailed on its own.
The values that differ between design codes, such as the minimum steel, the spacing limits and the development length, are given for each code in [Design codes](#design-codes).

```{warning}
The code clauses behind several rules on this page are not documented yet.
Where a rule has no reference, check it against the design code of your project.
```

Thermal and typical rebars
--------------------------

A level of a strip that needs no flexural steel, where SAFE's required steel area is zero along the whole strip, gets **thermal** rebars.
Any other level gets **typical** rebars.
This is why the cross strips of a mat often get thermal rebars: their moments are small.
A cross strip with a large moment gets typical rebars instead.

```{tip}
To use thermal rebars in a strip that carries a large moment, leave the strip out of the SAFE model and add its rebars to the drawing by hand.
```

### Thermal rebars

The thermal rebars have the minimum steel ratio $\rho_{min}$ of the gross section, half in the top and half in the bottom: each level gets at least $\rho_{min}\,b\,h/2$, rounded up to whole bars.
Bars are added until the clear spacing is less than the maximum spacing of the design code.

```{warning}
The 35 cm spacing limit of ACI 318 is a fixed value in OPTiBAR, not derived from the code; its source is not documented.
```

(typical-rebars)=
### Typical rebars

The typical rebars ensure the minimum flexural steel in every level that needs flexural steel.
Their number comes from the **Typical Arrangement** setting:

* **Interval**: the strip width divided by the interval, rounded up. A strip 1.10 m wide with an interval of 20 cm gets 6 bars.
* **Number**, per strip and level on the **Strips** page: the given number of bars.

The number is not raised to the minimum: you may place less than the minimum steel.
In that case, and when the spacing is out of range, OPTiBAR places the bars and adds a warning to the report:

* the typical rebars are less than the minimum steel ratio, $A_s < \rho_{min}\,b\,h$;
* the clear spacing of the bars, typical and additional together, is more than the maximum spacing where the required steel is smallest;
* the clear spacing is less than 2.5 cm, or less than the bar diameter, where the required steel is largest.

```{warning}
The code clauses for the minimum ratio and the spacing limits are not documented yet.
```

(additional-rebars)=
Additional rebars
-----------------

Where the required steel is more than the typical rebars provide, the rest is covered by **additional** rebars.
SAFE only gives the required steel area, so OPTiBAR first places bars to cover the diagram, which gives their **theoretical** lengths, see [Theoretical Length](../explanation/theoretical.md).
Additional rebars with a theoretical length shorter than **Elimination, Additional** are left out.

Then every bar is extended to its **required** length, so that both conditions below hold at each end:

1. The bar runs past the end of its theoretical length by at least the effective depth $d$.
2. The bar runs at least $L_d$ past the point where it is needed at full strength: the peak of the diagram for the shortest bar of a stack, and the theoretical end of the next shorter bar for the others.

$$
  \text{required end} \geq \max\{\, \text{theoretical end} + d,\ \text{theoretical end of the next shorter bar} + L_d \,\}
$$

Extending a bar can let the next bar of the stack be shorter, so OPTiBAR chooses the extensions of a whole stack together, with the least total length; see [Required Length](../explanation/required.md).

```{warning}
OPTiBAR extends bars past the end of their theoretical length by $d$ only.
ACI 318 and IS 456 (26.2.3.1) ask for at least the larger of $d$ and $12 d_b$, which is longer for bars thicker than $d/12$.
Check this for thin foundations with large bars.
```

At last, the required lengths are rounded, unified and reduced to the numbers of length types you allow, which gives the **practical** lengths, see [Practical Length](../explanation/practical.md).
All the steps run without user input; the settings only set the limits.

Bars that reach the side of the foundation, less the side cover, are bent.

(columns)=
Columns
-------

OPTiBAR reads the column sizes from the **Load Size** of the point loads in SAFE; point loads without a load size, or smaller than 5 cm, are not columns.

Between the faces of a column, the required steel diagram is replaced by a straight line between its values at the two faces.
So the steel needed under the column is the steel needed at its faces, and the peak of SAFE's diagram inside the column is not used.
The same is done for the factored moment diagram, see [Resistant Moment](../explanation/moment.md).

```{warning}
The code clause for taking the steel at the column faces is not documented yet.
```

(special-lengths)=
Special lengths
---------------

The development length $L_d$ and the overlap length are calculated from the concrete and steel of the SAFE model with the expressions of the design code, see [Design codes](#design-codes).
$L_d$ is rounded up to 1 cm and the overlap length to 5 cm.
The bend length is $13.7\,d_b$ for 90° hooks and $11\,d_b$ for the 135° hooks of shear rebars, rounded up to 5 cm, for every code.

All of them can be changed on the **Special Lengths** page, for example when closely spaced bars or shear rebars call for longer lengths; see [Adjust the detailing of a project](../how-to/adjust-detailing.md).
The drawing lists the overlap lengths used in its tables.

(design-codes)=
Design codes
------------

SAFE designs the required steel areas with its own design code setting; OPTiBAR reads those areas and applies the detailing rules of the code chosen in the **Design code** setting.
Choose the same code as in SAFE.

| Rule | ACI 318 | IS 456:2000 |
|------|---------|-------------|
| Concrete strength read from SAFE | $f'_c$, cylinder strength | $f_{ck}$, cube strength; at least M20 |
| Development length $L_d$ | see [ACI 318](#aci-318) | see [IS 456](#is-456) |
| Top bars | $L_d$ times $\psi_t = 1.3$ | same $L_d$ as bottom bars |
| Overlap length | $1.3\,L_d$ | $\max(L_d,\ 30\,d_b)$ (26.2.5.1) |
| Minimum steel ratio $\rho_{min}$ | 0.0018 | 0.0012, or 0.0015 for mild steel (26.5.2.1) |
| Maximum clear spacing of the bars | 35 cm | $\min(3d,\ 30\ \text{cm})$ (26.3.3) |
| Maximum spacing of the shear rebars | $h/2$ | $\min(0.75\,d,\ 30\ \text{cm})$ (26.5.1.5) |
| Bar sizes (mm) | 8, 10, 12, 14, 16, 18, 20, 22, 25, 28, 32 | 8, 10, 12, 16, 20, 25, 28, 32, 36, 40 |

Here $h$ is the thinnest foundation thickness and $d$ the effective depth: of the level for the bar spacing, the smallest of the foundation for the shear rebars.

(aci-318)=
### ACI 318

The simplified expressions for deformed bars in tension (25.4.2.3), with $\psi_e = \lambda = 1$:

$$
  L_d = \left\{
  \begin{array}{lr}
  \dfrac{f_y\,\psi_t}{2.1\,\sqrt{f'_c}}\, d_b, & d_b < 20\ \text{mm} \\[2ex]
  \dfrac{f_y\,\psi_t}{1.7\,\sqrt{f'_c}}\, d_b, & d_b \geq 20\ \text{mm}
  \end{array}
  \right.
$$

with $f_y$ and $f'_c$ in MPa, $\psi_t = 1.3$ for top bars and $1.0$ for bottom bars.

```{warning}
ACI 318 limits the spacing of shear rebars to $d/2$; OPTiBAR uses $h/2$, which is slightly larger.
```

(is-456)=
### IS 456

The development length of bars in tension (26.2.1):

$$
  L_d = \frac{0.87\,f_y}{4\,\tau_{bd}}\, d_b
$$

with $f_y$ in MPa and the design bond stress $\tau_{bd}$ of the concrete grade, increased by 60% for deformed bars ($f_y > 300$ MPa):

| Grade | M20 | M25 | M30 | M35 | M40 and above |
|-------|-----|-----|-----|-----|---------------|
| $\tau_{bd}$ (MPa) | 1.2 | 1.4 | 1.5 | 1.7 | 1.9 |

A grade between two columns takes the lower one.
For Fe 415 and M25, $L_d = 40.3\,d_b$.

```{note}
IS 456 gives the length of standard bends as anchorage values, not as the length of the bent leg, so OPTiBAR uses the same bend lengths for both codes.
The thermal rebars get half of the minimum steel in each level, as for ACI 318.
Change the lengths on the **Special Lengths** page if your project needs other values.
```
