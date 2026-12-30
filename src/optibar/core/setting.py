# constants of detailing practice, shared by all design codes;
# the rules that differ between codes are in optibar.core.codes

MIN_COLUMN_DIM = .1

LENGTH_STEP = .1 # m, the default step the piece lengths are rounded to
LENGTH_STEPS = (.1, .2, 1) # m, the steps to choose from; the smaller ones are tried where the chosen one does not fit
SIDE_COVER = .08
STANDARD_LENGTH = 12
MIN_REBAR_GAP = .025


MIN_SHEAR_INTERVAL = .15

# REBAR
REBAR_90_BEND_COEFFICIENT = 13.7
REBAR_135_BEND_COEFFICIENT = 11
REBAR_BEND_ROUND_UNIT = 0.05
REBAR_LD_ROUND_UNIT = 0.01
REBAR_OVERLAP_ROUND_UNIT = 0.05
STEEL_DENSITY = 7.850 # ton/m^3