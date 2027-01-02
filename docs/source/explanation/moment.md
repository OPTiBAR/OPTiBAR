Resistant Moment
===================================

The design of a strip for flexure is checked by SAFE, but the detailing changes the steel along the strip: the theoretical lengths are extended to required lengths, and these are rounded and unified to practical lengths.
To show that the detailed strip still carries its loads, OPTiBAR draws the resisting moment of every strip, top and bottom, next to the factored moment from SAFE.
The resisting moment should be above the factored moment everywhere, except in the cases [below](#where-the-resisting-moment-is-lower).

| | ACI 318 | IS 456:2000 | Eurocode 2 |
|---|---|---|---|
| Resisting moment | $\phi M_n$ | $M_{uR}$ | $M_{Rd}$ |
| Factored moment | $M_u$ | $M_u$ | $M_{Ed}$ |

![The resisting moment of a cantilever follows its bars; within $L_d$ of a cut bar end it rises linearly](../_static/images/resisting_moment.svg)

Effective steel area
--------------------

A bar only counts fully in a section where it is developed, that is, where it runs at least $L_d$ into the concrete on that side.
If a section is at a distance $x < L_d$ from the end of a bar, only the part $\dfrac{x}{L_d} A_b$ of its area is counted.

So the effective steel area along a level of a strip is:

* the typical rebars, fully along the strip,
* plus every additional rebar, rising linearly from zero at each straight end to its full area at $L_d$ from that end.

Bent (hooked) ends count fully, as the hook anchors the bar.
Since the area changes linearly near the bar ends, and the moment depends almost linearly on the area, the resisting moment changes almost linearly there too.

```{note}
Only the tension steel is counted, so the drawn moment is a little less than the real resisting moment of the section.
```

Between the faces of a column, the factored moment is taken as a straight line between its values at the faces, as the required steel is, see [Columns](../reference/detailing-rules.md#columns).

Where the resisting moment is lower
-----------------------------------

The resisting moment can be below the factored moment:

* Inside a column. SAFE can ask for much less steel there than the depth of the strip alone would need, and OPTiBAR places the bars for the steel at the faces.
* At a narrow peak of the required steel, if the additional rebars for it are shorter than **Additional, Min. length** and are left out.
* Along the whole strip, if the design code in SAFE isn't the one chosen in OPTiBAR, since the required steel comes from SAFE.

Anywhere else, check the strip.

Resisting moment of a section
-----------------------------

Each section is a rectangle of width $b$, the width of the strip there, and effective depth $d$, with a steel area $A_s$.
Its resisting moment follows the chosen design code, with the same assumptions in all of them: plane sections remain plane, the concrete carries no tension, and the steel is elastic up to its yield stress, with $E_s = 200$ GPa.
The safety of the codes is in different places: ACI 318 reduces the moment by $\phi$, IS 456 and Eurocode 2 reduce the strengths of the materials.

### ACI 318

```{design-code} aci318
```

The concrete carries $0.85 f'_c$ over the depth $a = \beta_1 c$, where $c$ is the depth of the neutral axis, and crushes at a strain of 0.003 (22.2.2). From table 22.2.2.4.3:

$$
  \beta_1 = \left\{
  \begin{array}{lr}
  0.85, & 17 \leq f'_c \leq 28 \\
  0.85 - \frac{0.05(f'_c-28)}{7}, & 28 < f'_c < 55 \\
  0.65, & f'_c \geq 55
  \end{array}
  \right.
$$

When the steel yields:

$$
  \begin{aligned}
  a &= \frac{A_s f_y}{0.85 f'_c b} \\
  M_n &= A_s f_y \left( d - \frac{a}{2} \right)
  \end{aligned}
$$

If the strain of the steel, $\epsilon_t = 0.003 \dfrac{d-c}{c}$, is less than $f_y / E_s$, the steel doesn't yield. Then $c$ is found from the equilibrium of the section with the steel stress $E_s \epsilon_t$, which also replaces $f_y$ in $M_n$.

The strength reduction factor follows table 21.2.2. The yield strain $\epsilon_{ty}$ is $f_y / E_s$, or 0.002 for Grade 420 (21.2.2.1):

$$
  \phi = \left\{
  \begin{array}{lr}
  0.65, & \epsilon_t \leq \epsilon_{ty} \\
  0.65 + 0.25 \frac{\epsilon_t - \epsilon_{ty}}{0.003}, & \epsilon_{ty} < \epsilon_{t} < \epsilon_{ty} + 0.003 \\
  0.9, & \epsilon_{t} \geq \epsilon_{ty} + 0.003
  \end{array}
  \right.
$$

For imperial input, the limits and coefficients are those of the inch-pound edition.

### IS 456

```{design-code} is456
```

The stress block of clause 38.1 has a force of $0.36 f_{ck} b x_u$, at $0.42 x_u$ from the compressed face, where $x_u$ is the depth of the neutral axis. The steel stress is $0.87 f_y$:

$$
  \begin{aligned}
  x_u &= \frac{0.87 f_y A_s}{0.36 f_{ck} b} \leq x_{u,max} = \frac{0.0035}{0.0055 + 0.87 f_y / E_s} d \\
  M_{uR} &= 0.36 f_{ck} b x_u \left( d - 0.42 x_u \right)
  \end{aligned}
$$

The limit $x_{u,max}$ is $0.53 d$, $0.48 d$ and $0.46 d$ for Fe 250, Fe 415 and Fe 500. Steel above that of a balanced section adds no moment.

IS 456 calls both moments $M_u$; OPTiBAR writes the resisting one as $M_{uR}$.

### Eurocode 2

```{design-code} ec2
```

The concrete carries $\eta f_{cd}$ over the depth $\lambda x$, where $x$ is the depth of the neutral axis, and crushes at the strain $\epsilon_{cu3}$ (3.1.7 (3) and table 3.1). The steel has a horizontal top branch, without a strain limit (3.2.7 (2) b). With the recommended values,

$$
  f_{cd} = \frac{f_{ck}}{1.5}, \qquad f_{yd} = \frac{f_{yk}}{1.15}
$$

and for $f_{ck} \leq 50$ MPa, $\lambda = 0.8$, $\eta = 1$ and $\epsilon_{cu3} = 0.0035$. For stronger concrete:

$$
  \begin{aligned}
  \lambda &= 0.8 - \frac{f_{ck} - 50}{400} \\
  \eta &= 1 - \frac{f_{ck} - 50}{200} \\
  \epsilon_{cu3} &= 0.0026 + 0.035 \left( \frac{90 - f_{ck}}{100} \right)^4
  \end{aligned}
$$

When the steel yields:

$$
  \begin{aligned}
  x &= \frac{A_s f_{yd}}{\lambda \eta f_{cd} b} \\
  M_{Rd} &= A_s f_{yd} \left( d - \frac{\lambda x}{2} \right)
  \end{aligned}
$$

If the strain of the steel, $\epsilon_{cu3} \dfrac{d-x}{x}$, is less than $f_{yd} / E_s$, the steel doesn't yield, and $x$ and the steel stress are found from equilibrium.

```{note}
The value of $\alpha_{cc}$ is 1.0, as recommended. Some National Annexes use 0.85, which gives a slightly smaller moment.
```
