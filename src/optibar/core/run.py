from __future__ import annotations
import copy
from typing import Callable, Dict, List

from optibar.core.io.input import InputInterpreter
from optibar.core.io.output import Output
from optibar.core.components.foundation import Foundation
from optibar.core.components.config import Config
from optibar.core.components.rebar import Rebar
from optibar.core.codes import DEFAULT_CODE, get_code
from optibar.core.units import set_current
from optibar.core.optimization.cut import cutting_plans


def run_calculation(parsed_data: Dict, config_data: Dict, cutting: bool = True) -> Dict:
    """runs the engine once.

    Args:
        cutting: also compute the cutting plans of the pieces (data["cut"]); off, the list stays empty

    Returns:
        Dict: the output with a "data" key on success (plus "warnings" if any),
            or an "errors" key when the configuration is infeasible.
    """
    foundation = Foundation(InputInterpreter(copy.deepcopy(parsed_data)))
    try:
        foundation.run(Config(config_data))
        output = Output(foundation).get_output()
    finally:
        # the code, the special lengths and the units of the run are global state; don't leave them behind
        Rebar.code = get_code(DEFAULT_CODE)
        Rebar.special_lengths = None
        set_current()
    if cutting and 'data' in output:
        output['data']['cut'] = cutting_plans(output['data'])
    return output


def run_analysis(parsed_data: Dict, config_data: Dict, progress: Callable[[int, int], None] = None) -> List[Dict]:
    """runs the engine for every (stack, total) pair in the configured ranges.

    config_data["type_number"] has "stack" and "total" as {"from": int, "to": int}.

    Returns:
        List[Dict]: the "data" part of each run's output, or {} for infeasible pairs.
    """
    type_number = config_data["type_number"]
    pairs = [
        (stack, total)
        for stack in range(type_number["stack"]["from"], type_number["stack"]["to"] + 1)
        for total in range(type_number["total"]["from"], type_number["total"]["to"] + 1)
    ]
    results = []
    for i, (stack, total) in enumerate(pairs):
        config = copy.deepcopy(config_data)
        config["type_number"] = {"stack": stack, "total": total, "shear": type_number["shear"]}
        output = run_calculation(parsed_data, config, cutting=False) # only the masses are compared
        results.append(output.get("data", {}))
        if progress is not None:
            progress(i + 1, len(pairs))
    return results
