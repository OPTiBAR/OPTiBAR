"""The tables of the sample Access files as JSON, so the tests also run without the Microsoft Access ODBC driver.

<name>_tables.json, next to <name>.accdb, has every table the parser reads. After changing an Access file, write them
again on a computer with the driver:

    uv run python -m optibar.core.tests.parser.sample_tables
"""
import json
import pathlib
from typing import Dict, List, Union

from optibar.core.parser import source
from optibar.core.parser.errors import TABLE_GROUPS, DriverMissingError, TableMissingError

DATA_PATH = pathlib.Path(__file__).parent.joinpath('data_files')
ACCESS_FILES = sorted(DATA_PATH.rglob('*.accdb'))


def tables_path(access_file: Union[str, pathlib.Path]) -> pathlib.Path:
    access_file = pathlib.Path(access_file)
    return access_file.with_name(f'{access_file.stem}_tables.json')


def load_tables(access_file: Union[str, pathlib.Path]) -> Dict[str, List[source.Row]]:
    """the tables of the Access file, from its JSON file"""
    return json.loads(tables_path(access_file).read_text(encoding='utf-8'))


def read_tables(access_file: Union[str, pathlib.Path]) -> Dict[str, List[source.Row]]:
    """the tables of the Access file, through the driver; without those the file doesn't have"""
    access = source.AccessSource(str(access_file))
    tables = {}
    try:
        for table in TABLE_GROUPS['model'] + TABLE_GROUPS['design']:
            try:
                tables[table] = access.read(table)
            except TableMissingError:
                pass
    finally:
        access.close()
    return tables


def json_source(access_file: str) -> source.MemorySource:
    """in place of AccessSource: fails like it, but takes the tables from the JSON file"""
    if not source.has_access_driver():
        raise DriverMissingError()
    if not pathlib.Path(access_file).is_file():
        raise IOError('database file is not available')
    return source.MemorySource(load_tables(access_file))


if __name__ == '__main__':
    for path in ACCESS_FILES:
        text = json.dumps(read_tables(path), indent=1)
        tables_path(path).write_text(text, encoding='utf-8', newline='\n')
        print(tables_path(path).relative_to(DATA_PATH))
