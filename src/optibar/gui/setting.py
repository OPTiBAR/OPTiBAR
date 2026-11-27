import pathlib
from importlib.metadata import version, PackageNotFoundError

REBAR_LIST = (8,10,12,14,16,18,20,22,25,28,32)

IMAGES_PATH = pathlib.Path(__file__).parent.joinpath('data', 'images')

DOCS_URL = 'https://optibar.github.io/OPTiBAR/'
REPO_URL = 'https://github.com/OPTiBAR/OPTiBAR'
RELEASES_URL = REPO_URL + '/releases'
# the newest release that is neither a draft nor a prerelease
LATEST_RELEASE_API = 'https://api.github.com/repos/OPTiBAR/OPTiBAR/releases/latest'

try:
    VERSION = version('optibar')
except PackageNotFoundError: # running from a source tree that isn't installed
    VERSION = 'dev'
