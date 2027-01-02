# configuration for each run of the algorithm
from .rebar import RebarType
from optibar.core.codes import DEFAULT_CODE, get_code
from optibar.core.units import DEFAULT_UNITS, get_units
class Config():
    """[summary]
    """
    def __init__(self, data_dict):
        # what the detailing is rounded to, and the bar sizes: "metric" (the default) or "imperial"
        self.units = get_units(data_dict.get("units", DEFAULT_UNITS))
        # diameter
        self.typical_rebar_type = RebarType(data_dict["diameter"]["typical"])
        self.additional_rebar_type = RebarType(data_dict["diameter"]["additional"])
        self.shear_rebar_type = RebarType(data_dict["diameter"]["shear"])
        self.thermal_rebar_type = RebarType(data_dict["diameter"]["thermal"])
        # type number
        self.total_type_number = data_dict["type_number"]["total"]
        self.stack_type_number = data_dict["type_number"]["stack"]
        self.shear_type_number = data_dict["type_number"]["shear"]
        # elimination
        self.reinfordement_elimination = data_dict["elimination"]["additional"]
        self.shear_elimination = data_dict["elimination"]["shear"]
        # typical arrangement
        exceptions = {}
        if "exceptions" in data_dict["typical_arrangement"]:
            for data in data_dict["typical_arrangement"]["exceptions"]:
                if data['strip_name'] not in exceptions:
                    exceptions[data['strip_name']] = {}
                exceptions[data['strip_name']][data['level']] = {
                    "method": data["method"],
                    "value": data["value"],
                    "diameter": RebarType(data["diameter"]),
                }
        self.typical_arrangement = {
            "method": data_dict["typical_arrangement"]["method"],
            "value": data_dict["typical_arrangement"]["value"],
            "exceptions": exceptions
        }
        self.side_cover = data_dict["side_cover"]
        # the lengths of the pieces are multiples of this
        self.length_step = data_dict.get("length_step", self.units.default_length_step)
        steps = self.units.length_steps
        if not min(steps) - 1e-6 <= self.length_step <= max(steps) + 1e-6:
            raise ValueError(f"the length step has to be from {min(steps)} to {max(steps)} m, not {self.length_step}")
        self.stock_length = self._get_stock_length(data_dict.get("stock_length"))
        # the detailing rules: "ACI318" (the 2019 edition, the default), "ACI318-25", "IS456" or "EC2"
        self.code = get_code(data_dict.get("code", DEFAULT_CODE))
        self.bar_sizes = self.units.bar_sizes or self.code.bar_sizes
        if 'special_lengths' in data_dict:
            self.special_lengths = data_dict['special_lengths']
        else:
            self.special_lengths = None
        self._check_bar_sizes()

    def _get_stock_length(self, length: float | None) -> float:
        """the length in m of the bars the pieces are cut from, one of those of the units"""
        choices = self.units.stock_lengths
        if length is None:
            return choices[0]
        for choice in choices:
            if abs(length - choice) < 1e-3:
                return choice
        raise ValueError(f"the stock length has to be {' or '.join(map(str, choices))} m in {self.units.name} units, not {length}")

    def _check_bar_sizes(self) -> None:
        """every chosen diameter must be a bar size of the design code, or of the units"""
        chosen = {
            'typical': self.typical_rebar_type,
            'additional': self.additional_rebar_type,
            'shear': self.shear_rebar_type,
            'thermal': self.thermal_rebar_type,
        }
        for strip_name, levels in self.typical_arrangement['exceptions'].items():
            for level, exception in levels.items():
                chosen[f'typical of {strip_name} {level}'] = exception['diameter']
        for name, rebar_type in chosen.items():
            if rebar_type.value not in self.bar_sizes:
                if self.units.bar_sizes:
                    raise ValueError(
                        f"the {name} diameter {rebar_type.value} mm is not a US bar size "
                        f"({', '.join(f'{self.units.bar(size)}: {size}' for size in self.bar_sizes)} mm)")
                raise ValueError(
                    f"the {name} diameter {rebar_type.value} mm is not a bar size of {self.code.title} "
                    f"({', '.join(map(str, self.code.bar_sizes))} mm)")
