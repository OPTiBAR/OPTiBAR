# configuration for each run of the algorithm
from .rebar import RebarType
from optibar.core.codes import DEFAULT_CODE, get_code
from optibar.core.setting import LENGTH_STEP, LENGTH_STEPS
class Config():
    """[summary]
    """
    def __init__(self, data_dict):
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
        self.length_step = data_dict.get("length_step", LENGTH_STEP)
        if not min(LENGTH_STEPS) <= self.length_step <= max(LENGTH_STEPS):
            raise ValueError(f"the length step has to be from {min(LENGTH_STEPS)} to {max(LENGTH_STEPS)} m, not {self.length_step}")
        # the detailing rules: "ACI318" (the default) or "IS456"
        self.code = get_code(data_dict.get("code", DEFAULT_CODE))
        if 'special_lengths' in data_dict:
            self.special_lengths = data_dict['special_lengths']
        else:
            self.special_lengths = None
        self._check_bar_sizes()

    def _check_bar_sizes(self) -> None:
        """every chosen diameter must be a bar size of the design code"""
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
            if rebar_type.value not in self.code.bar_sizes:
                raise ValueError(
                    f"the {name} diameter {rebar_type.value} mm is not a bar size of {self.code.title} "
                    f"({', '.join(map(str, self.code.bar_sizes))} mm)")
