"""The design codes whose detailing rules OPTiBAR can apply."""
from typing import Dict

from .base import DesignCode
from .aci318 import ACI318, ACI318_25
from .is456 import IS456
from .ec2 import EC2

CODES: Dict[str, DesignCode] = {code.name: code for code in (ACI318(), ACI318_25(), IS456(), EC2())}
DEFAULT_CODE = "ACI318"


def get_code(name: str = DEFAULT_CODE) -> DesignCode:
    try:
        return CODES[name]
    except KeyError:
        raise ValueError(f"unknown design code {name!r}, should be one of {', '.join(CODES)}") from None


def code_of_output(technical_spec: Dict) -> DesignCode:
    """the design code of an output; outputs saved before the codes existed are ACI 318-19"""
    return get_code(technical_spec.get("code", {}).get("name", DEFAULT_CODE))


__all__ = ["DesignCode", "ACI318", "ACI318_25", "IS456", "EC2", "CODES", "DEFAULT_CODE", "get_code", "code_of_output"]
