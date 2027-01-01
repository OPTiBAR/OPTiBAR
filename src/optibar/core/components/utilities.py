import math

def _inexact(coeff):
    """whether the steps aren't a whole part of a meter, like inches: multiples of them have noise"""
    return abs(coeff - round(coeff)) > 1e-9

def round_up(length, round_unit):
    coeff = 1/round_unit
    if _inexact(coeff):
        return round(math.ceil(length * coeff - 1e-6) * round_unit, 6)
    return math.ceil(length * coeff)/coeff

def round_down(length, round_unit):
    coeff = 1/round_unit
    if _inexact(coeff):
        return round(math.floor(length * coeff + 1e-6) * round_unit, 6)
    return math.floor(length * coeff)/coeff
