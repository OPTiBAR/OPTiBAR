"""SAFE models kept outside the repository, for example the models of customers, which must not be published.

Set OPTIBAR_MODELS to a folder; every .accdb and .mdb file in it and its subfolders is loaded and detailed
with the default settings, with each design code. So is every .json file written by anonymize.py; the ones in
data_files don't need the Access ODBC driver. A model either details without errors and warnings, with an
output that follows the output schema, or is refused with a message the app shows (a missing table, no design
strips, a material the code can't use). Without OPTIBAR_MODELS, the tests are skipped.

    OPTIBAR_MODELS="C:/path/to/models" uv run pytest src/optibar/core/tests/models -q -p no:cacheprovider
    OPTIBAR_MODELS=src/optibar/core/tests/models/data_files uv run pytest src/optibar/core/tests/models -q
"""
import copy
import functools
import json
import os
import pathlib

import pytest
from jsonschema import Draft7Validator

from optibar.core.codes import CODES
from optibar.core.parser.errors import NoStripsError, TableMissingError
from optibar.core.parser.parse import MemorySource, V16Parser, has_access_driver
from optibar.core.run import run_calculation
from optibar.core.tests.conftest import SCHEMA_PATH
from optibar.core.tests.models.anonymize import load
from optibar.core.tests.parser.test_parse import validate_foundation

ENV = 'OPTIBAR_MODELS'
FOLDER = pathlib.Path(os.environ[ENV]) if os.environ.get(ENV) else None
CONFIG = {
    "diameter": {"additional": 25, "shear": 14, "thermal": 12, "typical": 18},
    "elimination": {"additional": 0.2, "shear": 2.0},
    "type_number": {"shear": 4, "stack": 2, "total": 20},
    "side_cover": 0.05,
    "typical_arrangement": {"method": "INTERVAL", "value": 0.2, "exceptions": []},
}


def model_files():
    if FOLDER is None:
        return []
    return sorted(p for p in FOLDER.rglob('*') if p.suffix.lower() in ('.accdb', '.mdb', '.json'))


MODELS = model_files()
pytestmark = [
    pytest.mark.skipif(FOLDER is None, reason=f'{ENV} is not set'),
    pytest.mark.filterwarnings('error'),
]


@functools.lru_cache(maxsize=None)
def foundation(path: pathlib.Path):
    """the parsed model, or the message it is refused with"""
    if path.suffix.lower() == '.json':
        source = MemorySource(load(path))
    elif has_access_driver():
        source = str(path)
    else:
        pytest.skip('Microsoft Access ODBC driver is not installed')
    parser = V16Parser(source)
    try:
        return parser.get_foundation(), None
    except (TableMissingError, NoStripsError) as error:
        assert error.message # the app shows it
        return None, error.message
    finally:
        parser.close()


def model_id(path: pathlib.Path) -> str:
    return path.relative_to(FOLDER).as_posix()


@pytest.fixture(scope='module')
def output_schema():
    with open(SCHEMA_PATH.joinpath('output.json'), 'r') as file:
        return json.load(file)


def test_folder_has_models():
    assert MODELS, f'no .accdb, .mdb or .json files in {FOLDER}'


@pytest.mark.parametrize('path', MODELS, ids=model_id)
def test_parse(path):
    data, refused = foundation(path)
    if refused:
        pytest.skip(f'refused: {refused}')
    assert data['strips']
    validate_foundation(data)


@pytest.mark.parametrize('code', list(CODES))
@pytest.mark.parametrize('path', MODELS, ids=model_id)
def test_calculation(path, code, output_schema):
    data, refused = foundation(path)
    if refused:
        pytest.skip(f'refused: {refused}')
    # the default diameters, or the nearest bar size of the code, as the app chooses them
    sizes = CODES[code].bar_sizes
    diameter = {kind: min(sizes, key=lambda size: (abs(size - d), -size)) for kind, d in CONFIG['diameter'].items()}
    config = dict(CONFIG, code=code, diameter=diameter)
    try:
        output = run_calculation(copy.deepcopy(data), config)
    except ValueError as error:
        # a concrete the code doesn't cover (codes/is456.py, codes/ec2.py); the app shows the message
        if str(error).startswith(('IS 456 needs at least', 'EN 1992-1-1 covers')):
            pytest.skip(f'{code}: {error}')
        raise
    out = json.loads(json.dumps(output))
    assert 'data' in out, out.get('errors')
    assert len({piece['length'] for piece in out['data']['pieces']['additional']}) <= CONFIG['type_number']['total']
    errors = [f'{list(error.path)}: {error.message}' for error in Draft7Validator(output_schema).iter_errors(out)]
    assert errors == []
