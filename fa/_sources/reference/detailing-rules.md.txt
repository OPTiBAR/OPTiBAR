Detailing Rules
===================================

This page lists the rules OPTiBAR follows when it places the longitudinal rebars of a strip: which bars go in, how many, and how far they run.
Every strip has a top and a bottom level, and each level is detailed on its own.
The values that differ between design codes, such as the minimum steel, the spacing limits and the development length, are given for each code in [Design codes](#design-codes).
To see the rules of one code only, choose it in the **Design code** menu of the sidebar.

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

(thermal-rebars)=
### Thermal rebars

The thermal rebars have the minimum steel ratio $\rho_{min}$ of the gross section, half in the top and half in the bottom: each level gets at least $\rho_{min}\,b\,h/2$, rounded up to whole bars.
Bars are added until their spacing is not more than the maximum spacing of the design code.
There are at least two bars, one at each side, unless the strip is too narrow for two.

The spacing is measured from centre to centre.

```{design-code} aci318
ACI 318 designs mat foundations as two-way slabs (13.3.4.1), whose bars may be spaced up to $\min(2h,\ 45\ \text{cm})$ at critical sections and $\min(3h,\ 45\ \text{cm})$ elsewhere (8.7.2.2).
OPTiBAR uses the first limit everywhere.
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
* the spacing of the bars, typical and additional together and from centre to centre, is more than the maximum spacing where the required steel is smallest;
* the clear spacing is less than 2.5 cm, or less than the bar diameter, where the required steel is largest;
* ```{design-code} aci318
  for ACI 318, the clear spacing is less than $2\,d_b$ or the clear cover less than $d_b$, so the level uses a longer $L_d$, see [ACI 318](#aci-318).
  ```

The values and clauses of the minimum ratio and the spacing limits of each code are given in [Design codes](#design-codes).

```{warning}
Known bug: the strip width that sets the number of typical rebars is the median of the widths SAFE gives at the stations of the strip. Where a strip runs outside the foundation, SAFE gives a width of zero there, so a strip that lies outside the foundation for more than half of its stations gets no typical rebars, without a warning, and its piece lists have rows of zero pieces.
Check the typical rebars of such strips, or set their number on the **Strips** page.
```

(additional-rebars)=
Additional rebars
-----------------

Where the required steel is more than the typical rebars provide, the rest is covered by **additional** rebars.
SAFE only gives the required steel area, so OPTiBAR first places bars to cover the diagram, which gives their **theoretical** lengths, see [Theoretical Length](../explanation/theoretical.md).
Additional rebars with a theoretical length shorter than **Additional, Min. length** are left out.

Then every bar is extended to its **required** length, so that both conditions below hold at each end:

1. The bar runs past the end of its theoretical length by at least the extension $e$ of the design code.
2. The bar runs at least $L_d$ past the point where it is needed at full strength: the peak of the diagram for the shortest bar of a stack, and the theoretical end of the next shorter bar for the others.

$$
  \text{required end} \geq \max \left\{
  \begin{array}{l}
  \text{theoretical end} + e \\
  \text{theoretical end of the next shorter bar} + a_l + L_d
  \end{array}
  \right.
$$

with the extension $e$ and the shift $a_l$ of the design code, where $d$ is the effective depth:

| | ACI 318 | IS 456:2000 | Eurocode 2 |
|---|---------|-------------|------------|
| Extension $e$ | $\max(d,\ 12\,d_b)$ | $\max(d,\ 12\,d_b)$ | $d$ |
| Shift $a_l$ | 0 | 0 | $d$ |

```{design-code} ec2
Eurocode 2 measures $L_d$ from the moment diagram shifted outwards by $a_l$, and the bars run further where the diagram is curved, see [Eurocode 2](#eurocode-2).
```

Extending a bar can let the next bar of the stack be shorter, so OPTiBAR chooses the extensions of a whole stack together, with the least total length; see [Required Length](../explanation/required.md).

````{design-code} aci318
```{warning}
For ACI 318, the extension $e$ is an assumption of OPTiBAR: it is the rule of **one-way** slabs (7.7.3.3), while mat foundations are designed as **two-way** slabs (13.3.4.1).
It is used as the safe choice, as it is never shorter than $d$.
For two-way slabs, ACI 318 gives minimum bar extensions from the face of the support instead (8.7.4.1.3, figure 8.7.4.1.3): fractions of the clear span and, for at least half of the top bars of a column strip, not less than $5\,d$.
The $5\,d$ is meant for thick slabs such as mats, where the bars have to cross possible punching shear cracks (R8.7.4.1.3).
OPTiBAR does not check these minimums, and they can be longer than its bars: check them yourself.
```
````

At last, the required lengths are rounded, unified and reduced to the numbers of length types you allow, which gives the **practical** lengths, see [Practical Length](../explanation/practical.md).
All the steps run without user input; the settings only set the limits.

(bars-at-the-side)=
### Bars at the side of the foundation

Bars that reach the side of the foundation, less the side cover, are bent if $L_d$ doesn't fit before the side.
If only their extension $e$ passes the side, they are cut there without a bend.

A bend shortens the length a bar needs before the side, but doesn't replace it. Measured from the point where the bar is needed at full strength to the outside of the bend, this length is:

| | ACI 318 | IS 456:2000 | Eurocode 2 |
|---|---------|-------------|------------|
| Length needed with a 90° bend | $L_{dh}$ of a standard hook (25.4.3.1) | $L_d - 8\,d_b$ (26.2.2.1) | $0.7\,L_d$ if the clear spacing is more than $6\,d_b$, otherwise $L_d$ (8.4.4, table 8.2) |

```{design-code} aci318-19
For ACI 318-19, $L_{dh}$ is 1.6 times longer for bars closer than $6\,d_b$, as OPTiBAR assumes no ties around the hooks.
```

```{design-code} aci318-25
For ACI 318-25, $L_{dh}$ doesn't depend on the spacing of the bars.
```

```{design-code} aci318
For the expressions of $L_{dh}$, see [ACI 318](#aci-318).
```

```{design-code} ec2
For Eurocode 2, the length is measured in the shifted diagram.
```

OPTiBAR bends the bars and adds two warnings to the report, for each strip and level:

* **Bars too short at the side, even with a bend**: the number of bar ends, the shortest length before the bend and the needed one. Smaller bars need less length.

  ```{design-code} aci318-19 ec2
  For ACI 318-19 and Eurocode 2, so do bars further apart.
  ```
* **Bars needed at full strength at the end of the strip**, within 5 cm of the side: no bend can anchor them. Check in SAFE whether the strip ends inside the foundation, where the bars could run on, or whether a wall or a load brings a moment to the edge.

The typical rebars are bent at both sides, and their anchorage there is not checked.

(columns)=
Columns
-------

OPTiBAR reads the column sizes from the **Load Size** of the point loads in SAFE; point loads without a load size, or smaller than 5 cm, are not columns.

Between the faces of a column, the required steel diagram is replaced by a straight line between its values at the two faces.
So the steel needed under the column is the steel needed at its faces, and the peak of SAFE's diagram inside the column is not used.
The same is done for the factored moment diagram, see [Resistant Moment](../explanation/moment.md).

```{design-code} aci318
ACI 318 permits the factored moment of a shallow foundation to be taken at the face of a column or pedestal (13.2.7.1, table 13.2.7.1); bars are developed from the same sections (13.2.8.3).
For a column on a steel base plate, the critical section is halfway between the column face and the edge of the plate, which OPTiBAR does not model.
```

(special-lengths)=
Special lengths
---------------

The development length $L_d$ and the overlap length are calculated from the concrete and steel of the SAFE model with the expressions of the design code, see [Design codes](#design-codes).
$L_d$ is rounded up to 1 cm and the overlap length to 5 cm.
The bend length is $13.7\,d_b$ for 90° hooks and $11\,d_b$ for the 135° hooks of shear rebars, rounded up to 5 cm, for every code.
$13.7\,d_b$ is about the developed length of the 90° standard hook of ACI 318 (25.3.1): a $12\,d_b$ straight extension after a bend with an inside diameter of $6\,d_b$.

All of them can be changed on the **Special lengths** page, for example when shear rebars call for longer lengths; see [Adjust the detailing of a project](../how-to/adjust-detailing.md).
As long as the page holds the calculated values, OPTiBAR applies the design code itself; once a value is changed, the whole table is used as it is.
The drawing lists the overlap lengths used in its tables.

(imperial-rounding)=
Rounding in imperial units
--------------------------

With **Units** set to **Imperial (US)**, see [Settings](settings.md#imperial-units), the lengths are rounded to inches instead of centimeters:

| Length | Metric | Imperial |
|--------|--------|----------|
| Additional rebars, smallest length step | 10 cm | 3 in |
| $L_d$, rounded up | 1 cm | 1 in |
| Overlap and bend lengths, rounded up | 5 cm | 1 in |
| Shear rebars, length rounded up and spacing rounded down | 1 cm | 1/2 in |
| Smallest spacing of the shear rebars | 15 cm | 6 in |
| Clear spacing below which there is a warning | 2.5 cm | 1 in |
| Stock length | 12 m | 40 or 60 ft |

The bars are the US sizes #3 to #11, with the nominal diameters of ASTM A615.

```{design-code} aci318
ACI 318 has its limits in round inches: at least 12 in instead of 30 cm for $L_d$ and laps, and at most 18 in instead of 45 cm between the bars.
```

```{design-code} is456 ec2
IS 456 and Eurocode 2 have no imperial edition, so their limits are the metric ones.
```

(design-codes)=
Design codes
------------

SAFE designs the required steel areas with its own design code setting; OPTiBAR reads those areas and applies the detailing rules of the code chosen in the **Design code** setting.
Choose the same code as in SAFE.

| Rule | ACI 318 | IS 456:2000 | Eurocode 2 |
|------|---------|-------------|------------|
| Concrete strength read from SAFE | $f'_c$, cylinder strength | $f_{ck}$, cube strength; at least M20 | $f_{ck}$, cylinder strength; C12/15 to C90/105 |
| Development length $L_d$ | see [ACI 318](#aci-318) | see [IS 456](#is-456) | see [Eurocode 2](#eurocode-2) |
| Top bars | $L_d$ times $\psi_t = 1.3$ | same $L_d$ as bottom bars | $L_d$ divided by $\eta_1 = 0.7$ |
| Overlap length | $\max(1.3\,L_d,\ 30\ \text{cm})$, Class B splice (25.5.2.1) | $\max(L_d,\ 30\,d_b)$, times 1.4 or 2.0 in some cases (26.2.5.1), see [IS 456](#is-456) | $\max(1.5\,L_d,\ 15\,d_b,\ 20\ \text{cm})$ (8.7.3) |
| Extension past the theoretical end | $\max(d,\ 12\,d_b)$ (7.7.3.3, for one-way slabs) | $\max(d,\ 12\,d_b)$ (26.2.3.1) | $d$ (9.3.1.1, 6.2.2) |
| Shift $a_l$ of the moment diagram before $L_d$ is measured | – | – | $d$ (9.2.1.3, 9.3.1.1) |
| Minimum steel ratio $\rho_{min}$ | 0.0018 of $b\,h$ (13.3.4.4, 8.6.1.1) | 0.0012, or 0.0015 for mild steel (26.5.2.1) | $\max(0.26\,f_{ctm}/f_{yk},\ 0.0013)$ of $b\,d$ (9.2.1.1) |
| Maximum spacing of the bars, centre to centre | $\min(2h,\ 45\ \text{cm})$ (8.7.2.2) | $\min(3d,\ 30\ \text{cm})$ (26.3.3) | $\min(2h,\ 25\ \text{cm})$ (9.3.1.1) |
| Maximum spacing of the shear rebars | $d/2$ (table 8.7.6.3) | $\min(0.75\,d,\ 30\ \text{cm})$ (26.5.1.5) | $0.75\,d$ (9.3.2) |
| Bar sizes (mm) | 8, 10, 12, 14, 16, 18, 20, 22, 25, 28, 32 | 8, 10, 12, 16, 20, 25, 28, 32, 36, 40 | 8, 10, 12, 14, 16, 20, 25, 28, 32, 40 |

Here $h$ is the thinnest foundation thickness and $d$ the effective depth: of the level for the bar extension and spacing, the smallest of the foundation for the shear rebars.

(aci-318)=
### ACI 318

```{design-code} aci318
```

OPTiBAR has two editions, **ACI 318-19** and **ACI 318-25**.
The clause numbers here are the same in both, and so are the rules, except for the development length $L_{dh}$ of hooked bars, see [below](#aci-318-hooks).
A mat foundation is designed and detailed as a two-way slab (13.3.4.1), with the development and splices of chapter 25 (13.2.8.1).
An exception is how far the additional rebars extend past their theoretical end: OPTiBAR uses the rule of one-way slabs (7.7.3.3), see the warning in [Additional rebars](#additional-rebars).

The development length of deformed bars in tension (25.4.2.1, 25.4.2.3), with $\psi_e = \lambda = 1$:

$$
  L_d = \max\left\{\, \frac{f_y\,\psi_t\,\psi_g}{C\,\sqrt{f'_c}}\, d_b,\ 300\ \text{mm} \,\right\}
$$

| $C$ | $d_b < 20$ mm | $d_b \geq 20$ mm |
|-----|---------------|------------------|
| Clear spacing at least $2\,d_b$ and clear cover at least $d_b$ | 2.1 | 1.7 |
| Other cases | 1.4 | 1.1 |

with $f_y$ and $f'_c$ in MPa and the factors of table 25.4.2.5 below.

In imperial units, $C$ is that of the inch-pound edition, for $f_y$ and $f'_c$ in psi: 25 and 20, and in other cases 50/3 and 40/3, for bars up to #6 and larger ones.
These are not rounded like the values above, so $L_d$ is about 2% longer.

* $\psi_t = 1.3$ for top bars, which have more than 300 mm of fresh concrete below them, and $1.0$ for bottom bars;
* $\psi_g = 1.0$ up to Grade 420, $1.15$ for Grade 550 and $1.3$ for Grade 690. A yield strength between two grades takes the higher grade, so $f_y = 500$ MPa gets $1.15$.

OPTiBAR takes the clear spacing of each strip and level where the required steel is largest, with the typical rebars and the additional rebars there, and the clear cover from the cover of SAFE, which is to the centre of the bars.
A mat has no stirrups throughout $L_d$, so the shorter case of table 25.4.2.3 for a clear spacing of $d_b$ with minimum stirrups is not used.
The longer $L_d$ applies to all the rebars of that level, and their overlaps, and the report lists those levels under **Longer Ld**.
The drawing table of special lengths gives the $L_d$ of the first case.

The overlap length is $\max(1.3\,L_d,\ 300\ \text{mm})$, a Class B splice (table 25.5.2.1).
ACI 318 computes it from $L_d$ without its 300 mm minimum; OPTiBAR uses $L_d$ with the minimum, which makes the overlap a few centimetres longer for small bars in strong concrete.

(aci-318-hooks)=
The development length $L_{dh}$ of bars with a standard 90° hook (25.4.3.1) is used for the bars at the sides of the foundation, see [Bars at the side of the foundation](#bars-at-the-side).
It is at least $8\,d_b$ and 150 mm, and OPTiBAR doesn't use more than $L_d$. With $f_y$ and $f'_c$ in MPa and $d_b$ in mm:

```{design-code} aci318-19
For ACI 318-19,

$$
  L_{dh} = \frac{f_y\,\psi_r\,\psi_c}{23\,\sqrt{f'_c}}\, d_b^{1.5}
$$

where $\psi_r = 1.6$ for bars closer than $6\,d_b$, otherwise $1.0$, and $\psi_c = f'_c/105 + 0.6$, at most $1.0$.
```

````{design-code} aci318-25
For ACI 318-25,

$$
  L_{dh} = \frac{f_y\,\psi_s}{4.15\,\sqrt{f'_c}}\, d_b
$$

where $\psi_s = 1.0$ for bars up to 29 mm, and $1.15$ for larger ones.
The factors $\psi_{cc}$ for the cover and $\psi_r$ for ties are taken as $1.0$, which is always allowed (25.4.3.2). With a large cover, $\psi_{cc}$ may be 0.7, which OPTiBAR doesn't use.

```{warning}
The number 4.15 isn't printed in the code: it is converted from the inch-pound edition, which has 50 for $f_y$ and $f'_c$ in psi.
The SI edition (ACI 318M-25) prints 21, which seems wrong: it would make $L_{dh}$ five times shorter than in the inch-pound edition, and the SI edition itself converts the similar 65 of clause 18.8.5.1 to 5.4.
This has not been checked against ACI's errata for the SI edition yet. Check clause 25.4.3.1 there before you rely on these lengths.
```
````

Once a value on the **Special lengths** page is changed, OPTiBAR uses the lengths of the page as they are, whatever the spacing.

The shear rebars are spaced at most $d/2$ (table 8.7.6.3).

(is-456)=
### IS 456

```{design-code} is456
```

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

The overlap length is $\max(L_d,\ 30\,d_b)$, multiplied by a factor in these cases (26.2.5.1 (c)):

| Case | Factor |
|------|--------|
| Top bars with a clear cover of less than $2\,d_b$ | 1.4 |
| Clear distance between the laps of less than 75 mm or $6\,d_b$, whichever is greater | 1.4 |
| Both | 2.0 |

OPTiBAR takes all bars as lapped side by side in one section, so the clear distance between the laps is one bar diameter less than the clear spacing of the bars.
It takes this spacing for each strip and level where the required steel is largest, and the clear cover from the cover of SAFE, which is to the centre of the bars.
The longer laps apply to all the rebars of that level, and the report lists the levels with such laps under **Longer laps**.
The overlap table of the drawing gives the lengths without the factor.

```{warning}
OPTiBAR doesn't check the corner bars of a section, for which the code asks for the factor 1.4 when their cover is less than $2\,d_b$.
```

IS 456 doesn't allow laps of bars larger than 36 mm, except with extra spirals around them where welding isn't practicable (26.2.5.1 (a)).
OPTiBAR is stricter: it laps the bars, but lists the levels where bars larger than 32 mm are lapped under **Bars too large to be lapped**.
Weld or couple these bars, or choose a smaller size.

Once a value on the **Special lengths** page is changed, OPTiBAR uses the lengths of the page as they are, whatever the spacing and the cover.

```{note}
IS 456 gives the length of standard bends as anchorage values, not as the length of the bent leg, so OPTiBAR uses the same bend lengths for every code.
The thermal rebars get half of the minimum steel in each level, as for ACI 318.
Change the lengths on the **Special lengths** page if your project needs other values.
```

(eurocode-2)=
### Eurocode 2

```{design-code} ec2
```

EN 1992-1-1:2004 with the recommended values, without a National Annex: $\gamma_c = 1.5$, $\gamma_s = 1.15$, $\alpha_{ct} = 1.0$.
The design anchorage length of a straight bar in tension, with $\alpha_1 \ldots \alpha_5 = 1$ (8.4.3, 8.4.4):

$$
  L_d = \max\left\{\, \frac{d_b}{4}\,\frac{f_{yd}}{f_{bd}},\ 10\,d_b,\ 100\ \text{mm} \,\right\},
  \qquad f_{yd} = \frac{f_{yk}}{\gamma_s}
$$

with the bond strength of ribbed bars (8.4.2)

$$
  f_{bd} = 2.25\,\eta_1\,\eta_2\,\frac{\alpha_{ct}\,0.7\,f_{ctm}}{\gamma_c},
  \qquad f_{ctm} = 0.30\,f_{ck}^{2/3} \ \ (f_{ck} \leq 50\ \text{MPa})
$$

where $f_{ctm}$ follows table 3.1, limited to that of C60/75, and $\eta_2 = 1$ for bars up to 32 mm, $(132 - d_b)/100$ above.
$\eta_1 = 1$ for the bottom bars and $0.7$ for the top bars: the top bars of a foundation thicker than 250 mm are in poor bond conditions (figure 8.2).
For C30/37 and $f_{yk} = 500$ MPa, $L_d = 35.7\,d_b$ for bottom bars and $51.1\,d_b$ for top bars.

The overlap length takes $\alpha_6 = 1.5$, all bars lapped in one section (table 8.3).
The spacing limits are those of slabs: $\min(2h,\ 25\ \text{cm})$ for the bars, and $0.75\,d$ between successive series of shear rebars.
The limit for the bars is that of areas of maximum moment or with concentrated loads; OPTiBAR uses it everywhere, although $\min(3h,\ 40\ \text{cm})$ is allowed elsewhere (9.3.1.1 (3)).

The force of the bars has to cover the moment diagram, shifted outwards by $a_l = d$, at every section (9.2.1.3, 9.3.1.1 (4), figure 9.2).
Within $L_d$ of its end, a bar has only a part of its force, which grows linearly from zero at the end; the code allows to count this part (9.2.1.3 (3)).
OPTiBAR counts it, and makes the additional bars longer where the diagram needs more, which happens where the diagram is curved.
At the sides of the foundation this may not be possible, see [Bars at the side of the foundation](#bars-at-the-side).

```{warning}
OPTiBAR uses $\alpha_1 \ldots \alpha_5 = 1$, $\eta_1 = 0.7$ for all top bars and $\alpha_6 = 1.5$, which is on the safe side.
For a thin foundation, staggered laps or a National Annex with other values, change the lengths on the **Special lengths** page.
```
