import pytest
from optibar.core.parser.parse import V16Parser, MemorySource, has_access_driver
from optibar.core.tests.parser.sample_tables import DATA_PATH, load_tables


@pytest.fixture(scope='class', params=['access', 'json'])
def open_parser(request):
    """opens a parser on a sample file: on the Access file itself, then on its tables in JSON"""
    if request.param == 'access' and not has_access_driver():
        pytest.skip('Microsoft Access ODBC driver is not installed')
    parsers = []
    def open(*parts) -> V16Parser:
        path = DATA_PATH.joinpath(*parts)
        parsers.append(V16Parser(str(path) if request.param == 'access' else MemorySource(load_tables(path))))
        return parsers[-1]
    yield open
    for parser in parsers:
        parser.close()

@pytest.fixture(scope='class')
def tonf_m_parser(open_parser):
    return open_parser('tonf_m.accdb')

@pytest.fixture(scope='class')
def error_fc_parser(open_parser):
    return open_parser('Error_fc.accdb')

@pytest.fixture(scope='class')
def error_fy_parser(open_parser):
    return open_parser('Error_fy.accdb')
