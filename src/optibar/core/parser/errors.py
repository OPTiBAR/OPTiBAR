TABLE_GROUPS = {
    'model': [
        'Program Control',
        'Grid Lines',
        'Object Geometry - Design Strips',
        'Material Properties 03 - Concrete',
        'Material Properties 04 - Rebar',
        'Slab Design Overwrites 01 - Strip Based',
        'Design Preferences 02 - Rebar Cover - Slabs',
        'Slab Properties 02 - Solid Slabs',
        'Slab Property Assignments',
        'Object Geometry - Point Coordinates',
        'Load Assignments - Point Loads',
        'Object Geometry - Areas 01 - General',
    ],
    'design': [
        'Concrete Slab Design 01 - Flexural And Shear Data',
    ]
}

ERROR_MESSAGES = {
    'model': 'Please select "MODEL DEFINITION" tables when exporting access file from CSI SAFE.',
    'design': 'Please select "DESIGN RESULTS" tables when exporting access file from CSI SAFE.',    
}


class TableMissingError(Exception):
    """Exception raised when a table is missing.

    Attributes:
        table_name -- name of the missing table, as SAFE writes it
        message -- explanation of the error
    """

    def __init__(self, table_name, message=""):
        self.table_name = table_name
        if table_name in TABLE_GROUPS['model']:
            message = ERROR_MESSAGES['model']
        elif table_name in TABLE_GROUPS['design']:
            message = ERROR_MESSAGES['design']
        else:
            message = ''
        self.message = message
        super().__init__(self.message)

class NoStripsError(Exception):
    """Exception raised when the model has no design strips, or its strips have no design results.

    Attributes:
        strips -- the strips without design results; empty when the model has no strips
        message -- explanation of the error
    """
    def __init__(self, strips=()):
        self.strips = list(strips)
        if self.strips:
            names = ', '.join(self.strips[:5]) + (', ...' if len(self.strips) > 5 else '')
            message = (f"The design strips {names} have no design results. "
                       "Run the design in CSI SAFE and export the access file again.")
        else:
            message = ("The model has no design strips. "
                       "Draw the design strips in CSI SAFE, run the design and export the access file again.")
        self.message = message
        super().__init__(self.message)


class MultipleMaterialError(Exception):
    """Exception raised when using two different material

    Args:
        material_name -- name of the material
        message -- explanation of the error
    """
    def __init__(self, material_name):
        self.material_name = material_name
        self.message = f"You have used more than one {material_name} material. Please Just use one type."
        super().__init__(self.message)

ACCESS_DRIVER_URL = 'https://www.microsoft.com/en-us/download/details.aspx?id=54920'

class DriverMissingError(Exception):
    """Exception raised when the Microsoft Access ODBC driver is not installed.

    Attributes:
        url -- where to download the driver
        message -- explanation of the error
    """
    def __init__(self):
        self.url = ACCESS_DRIVER_URL
        self.message = (
            "The Microsoft Access ODBC driver is not installed, so access files can't be read. "
            "Install the Microsoft Access Database Engine 2016 Redistributable "
            "(the 64-bit version for 64-bit Python) and restart OPTiBAR."
        )
        super().__init__(self.message)
