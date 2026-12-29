"""Writes SAFE models as JSON files that don't show whose they are, so they can be tested in the repository.

The files get numbers instead of names, and only the columns the parser reads are kept. The strips, grid lines,
materials and slabs keep their names: check the printed list for one that shows the project before you commit.
A model that is already there is not written again.

    uv run python -m optibar.core.tests.models.anonymize "C:/path/to/models"
"""
import hashlib
import json
import pathlib
import sys
from typing import Dict, List, Set

from optibar.core.parser.errors import TableMissingError
from optibar.core.parser.source import AccessSource, Row

DATA_PATH = pathlib.Path(__file__).parent.joinpath('data_files')

COLUMNS = {
    'Program Control': ['CurrUnits'],
    'Grid Lines': ['AxisDir', 'GridID', 'Ordinate'],
    'Object Geometry - Design Strips': ['Strip', 'GlobalX', 'GlobalY', 'WBLeft', 'WBRight', 'WALeft', 'WARight'],
    'Material Properties 03 - Concrete': ['Material', 'Fc'],
    'Material Properties 04 - Rebar': ['Material', 'Fy'],
    'Slab Design Overwrites 01 - Strip Based': ['Strip', 'RebarMat', 'CoverType', 'CoverTop', 'CoverBot'],
    'Design Preferences 02 - Rebar Cover - Slabs': ['CoverTop', 'CoverBot'],
    'Slab Properties 02 - Solid Slabs': ['Slab', 'Thickness', 'MatProp'],
    'Slab Property Assignments': ['Area', 'SlabProp'],
    'Object Geometry - Point Coordinates': ['Point', 'GlobalX', 'GlobalY'],
    'Load Assignments - Point Loads': ['Point', 'XDim', 'YDim'],
    'Object Geometry - Areas 01 - General': ['Area', 'NumPoints', 'Point1', 'Point2', 'Point3', 'Point4', 'AreaType'],
    'Concrete Slab Design 01 - Flexural And Shear Data': ['Strip', 'Station', 'ConcWidth', 'FTopArea', 'FBotArea',
        'FTopMoment', 'FBotMoment', 'VArea'],
}
Table = Dict[str, List]


def read(source) -> Dict[str, Table]:
    """the tables the parser reads, each as its columns and its rows"""
    tables = {}
    for table, columns in COLUMNS.items():
        try:
            rows = source.read(table)
        except TableMissingError:
            continue
        if rows: # a column that is missing stays missing
            columns = [column for column in columns if column in rows[0]]
        tables[table] = {'columns': columns, 'rows': [[row[column] for column in columns] for row in rows]}
    return tables


def names(text: str) -> Set[str]:
    """the texts in a written model that aren't only a number"""
    values = (value for table in json.loads(text).values() for row in table['rows'] for value in row)
    return {value for value in values if isinstance(value, str) and not value.strip('~').isdigit()}


def dumps(tables: Dict[str, Table]) -> str:
    """JSON with a line per row"""
    parts = []
    for name, table in tables.items():
        rows = ',\n'.join(json.dumps(row, separators=(',', ':')) for row in table['rows'])
        parts.append(f'{json.dumps(name)}: {{"columns": {json.dumps(table["columns"])}, "rows": [\n{rows}\n]}}')
    return '{\n' + ',\n'.join(parts) + '\n}\n'


def load(path: pathlib.Path) -> Dict[str, List[Row]]:
    """the tables of a written model, for MemorySource"""
    tables = json.loads(path.read_text(encoding='utf-8'))
    return {name: [dict(zip(table['columns'], row)) for row in table['rows']] for name, table in tables.items()}


def main(folder: pathlib.Path) -> None:
    texts = set()
    for path in folder.rglob('*'):
        if path.suffix.lower() in ('.accdb', '.mdb'):
            source = AccessSource(str(path))
            try:
                texts.add(dumps(read(source)))
            finally:
                source.close()
    DATA_PATH.mkdir(exist_ok=True)
    written = sorted(DATA_PATH.glob('model_*.json'))
    texts -= {path.read_text(encoding='utf-8') for path in written}
    number = max((int(path.stem.split('_')[1]) for path in written), default=0)
    # in an order that says nothing about where the models come from
    for text in sorted(texts, key=lambda text: hashlib.sha256(text.encode()).hexdigest()):
        number += 1
        DATA_PATH.joinpath(f'model_{number:02}.json').write_text(text, encoding='utf-8', newline='\n')
    print(f'{len(texts)} new models, with these names:')
    print(', '.join(sorted(set().union(*map(names, texts)))))


if __name__ == '__main__':
    main(pathlib.Path(sys.argv[1]))
