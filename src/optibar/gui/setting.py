import pathlib
from importlib.metadata import version, PackageNotFoundError

from optibar.core.codes import CODES
from optibar.core.units import UNITS

# every bar size of any design code and unit system; the widgets show those of the chosen ones
REBAR_LIST = tuple(sorted({size for code in CODES.values() for size in code.bar_sizes}
    | {size for units in UNITS.values() for size in units.bar_sizes or ()}))

IMAGES_PATH = pathlib.Path(__file__).parent.joinpath('data', 'images')

DOCS_URL = 'https://optibar.github.io/OPTiBAR/'
REPO_URL = 'https://github.com/OPTiBAR/OPTiBAR'
DISCUSSIONS_URL = REPO_URL + '/discussions'
RELEASES_URL = REPO_URL + '/releases'
# the newest release that is neither a draft nor a prerelease
LATEST_RELEASE_API = 'https://api.github.com/repos/OPTiBAR/OPTiBAR/releases/latest'

try:
    VERSION = version('optibar')
except PackageNotFoundError: # running from a source tree that isn't installed
    VERSION = 'dev'
