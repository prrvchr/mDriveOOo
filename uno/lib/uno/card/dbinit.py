#!
# -*- coding: utf-8 -*-

"""
╔════════════════════════════════════════════════════════════════════════════════════╗
║                                                                                    ║
║   Copyright (c) 2020-25 https://prrvchr.github.io                                  ║
║                                                                                    ║
║   Permission is hereby granted, free of charge, to any person obtaining            ║
║   a copy of this software and associated documentation files (the "Software"),     ║
║   to deal in the Software without restriction, including without limitation        ║
║   the rights to use, copy, modify, merge, publish, distribute, sublicense,         ║
║   and/or sell copies of the Software, and to permit persons to whom the Software   ║
║   is furnished to do so, subject to the following conditions:                      ║
║                                                                                    ║
║   The above copyright notice and this permission notice shall be included in       ║
║   all copies or substantial portions of the Software.                              ║
║                                                                                    ║
║   THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,                  ║
║   EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES                  ║
║   OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.        ║
║   IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY             ║
║   CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT,             ║
║   TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE       ║
║   OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.                                    ║
║                                                                                    ║
╚════════════════════════════════════════════════════════════════════════════════════╝
"""

from com.sun.star.sdbc.ColumnValue import NO_NULLS
from com.sun.star.sdbc.ColumnValue import NULLABLE

from com.sun.star.sdbc.DataType import INTEGER
from com.sun.star.sdbc.DataType import SMALLINT
from com.sun.star.sdbc.DataType import VARCHAR

from com.sun.star.sdbc import KeyRule

from com.sun.star.sdbcx import CheckOption

from .dbtool.helper import getConnectionUrl
from .dbtool.helper import getDataSourceCall

from .config.configuration import g_sep

from .dbtool.configuration import g_folder

from .dbtool.configuration import g_catalog
from .dbtool.configuration import g_schema

from .configuration import g_host

from collections import OrderedDict


def getDataBaseName():
    return g_host


def getDataBasePath(ctx):
    return getConnectionUrl(ctx, g_folder + g_sep)


def getDataBaseUrl(ctx):
    return getDataBasePath(ctx) + g_host


def getDataSourceUrl(ctx):
    return getDataBaseUrl(ctx) + '.odb'


def getViews(ctx, connection):
    yield from _getViewQueries(ctx, connection, g_catalog, g_schema, 'CardView', _getViews(), CheckOption.CASCADE)


def getProcedures():
    for name in ('SelectUser', 'SelectBooks', 'InsertUser', 'InsertBook', 'UpdateBookName',
                 'MergeCard', 'MergeGroup', 'MergeGroupMembers', 'DeleteCard',
                 'UpdateCardSync', 'GetLastCardSync', 'GetLastBookSync',
                 'GetLastGroupSync', 'SelectChangedCards', 'SelectColumns', 'SelectColumnIds',
                 'SelectPaths', 'SelectLists', 'SelectTypes', 'SelectMaps',
                 'SelectTmps', 'SelectFields', 'SelectGroups', 'SelectCardGroup',
                 'InitGroups', 'InsertGroup', 'MergeCardValue', 'MergeCardData', 'MergeCardGroup',
                 'MergeCardGroups', 'SelectChangedBooks', 'SelectChangedGroups',
                 'UpdateBookSync', 'UpdateGroupSync', 'SelectCardProperties'):
        yield name


def getStaticTables():
    yield 'Resources',      {'CatalogName': g_catalog,                   # noqa
                             'SchemaName':  g_schema,                    # noqa
                             'Type':        'TEXT TABLE',                # noqa
                             'Columns': ({'Name': 'Resource',
                                          'TypeName': 'INTEGER',
                                          'Type': INTEGER,
                                          'IsNullable': NO_NULLS},
                                         {'Name': 'Path',
                                          'TypeName': 'VARCHAR',
                                          'Type': VARCHAR,
                                          'Scale': 100,
                                          'IsNullable': NO_NULLS},
                                         {'Name': 'Name',
                                          'TypeName': 'VARCHAR',
                                          'Type': VARCHAR,
                                          'Scale': 100,
                                          'IsNullable': NULLABLE,
                                          'DefaultValue': 'NULL'},
                                         {'Name': 'View',
                                          'TypeName': 'VARCHAR',
                                          'Type': VARCHAR,
                                          'Scale': 100,
                                          'IsNullable': NULLABLE,
                                          'DefaultValue': 'NULL'},
                                         {'Name': 'Method',
                                          'TypeName': 'SMALLINT',
                                          'Type': SMALLINT,
                                          'IsNullable': NULLABLE,
                                          'DefaultValue': 'NULL'}),
                             'PrimaryKeys': ('Resource', )}
    yield 'Properties',     {'CatalogName': g_catalog,                   # noqa
                             'SchemaName':  g_schema,                    # noqa
                             'Type':        'TEXT TABLE',                # noqa
                             'Columns': ({'Name': 'Property',
                                          'TypeName': 'INTEGER',
                                          'Type': INTEGER,
                                          'IsNullable': NO_NULLS},
                                         {'Name': 'Resource',
                                          'TypeName': 'INTEGER',
                                          'Type': INTEGER,
                                          'IsNullable': NO_NULLS},
                                         {'Name': 'Path',
                                          'TypeName': 'VARCHAR',
                                          'Type': VARCHAR,
                                          'Scale': 100,
                                          'IsNullable': NO_NULLS},
                                         {'Name': 'Name',
                                          'TypeName': 'VARCHAR',
                                          'Type': VARCHAR,
                                          'Scale': 100,
                                          'IsNullable': NULLABLE,
                                          'DefaultValue': 'NULL'}),
                             'PrimaryKeys': ('Property', )}
    yield 'Types',          {'CatalogName': g_catalog,                   # noqa
                             'SchemaName':  g_schema,                    # noqa
                             'Type':        'TEXT TABLE',                # noqa
                             'Columns': ({'Name': 'Type',
                                          'TypeName': 'INTEGER',
                                          'Type': INTEGER,
                                          'IsNullable': NO_NULLS},
                                         {'Name': 'Path',
                                          'TypeName': 'VARCHAR',
                                          'Type': VARCHAR,
                                          'Scale': 100,
                                          'IsNullable': NO_NULLS},
                                         {'Name': 'Name',
                                          'TypeName': 'VARCHAR',
                                          'Type': VARCHAR,
                                          'Scale': 100,
                                          'IsNullable': NULLABLE,
                                          'DefaultValue': 'NULL'}),
                             'PrimaryKeys': ('Type', )}
    yield 'PropertyType',   {'CatalogName': g_catalog,                   # noqa
                             'SchemaName':  g_schema,                    # noqa
                             'Type':        'TEXT TABLE',                # noqa
                             'Columns': ({'Name': 'Property',
                                          'TypeName': 'INTEGER',
                                          'Type': 4,
                                          'IsNullable': NO_NULLS},
                                         {'Name': 'Type',
                                          'TypeName': 'INTEGER',
                                          'Type': 4,
                                          'IsNullable': NO_NULLS})}


def getForeignKeys():
    yield (f'{g_catalog}.{g_schema}.Properties',   'Resource', f'{g_catalog}.{g_schema}.Resources',  'Resource', KeyRule.CASCADE, KeyRule.CASCADE)  # noqa
    yield (f'{g_catalog}.{g_schema}.PropertyType', 'Property', f'{g_catalog}.{g_schema}.Properties', 'Property', KeyRule.CASCADE, KeyRule.CASCADE)  # noqa
    yield (f'{g_catalog}.{g_schema}.PropertyType', 'Type',     f'{g_catalog}.{g_schema}.Types',      'Type',     KeyRule.CASCADE, KeyRule.CASCADE)  # noqa


def _getViewQueries(ctx, connection, catalog, schema, name, options, option):
    sel1 = []
    tab1 = []
    query = 'SELECT %(ViewSelect)s FROM %(CardTable)s %(ViewTable)s'

    t1 = 'LEFT JOIN %(ViewName)s ON %(CardTable)s."%(CardColumn)s" = %(ViewName)s."%(CardColumn)s"'
    t2 = 'LEFT JOIN %(DataTable)s AS %(AliasNum)s ON %(CardTable)s."%(CardColumn)s" = %(AliasNum)s."%(CardColumn)s" '
    t2 += 'AND %(AliasNum)s."%(DataColumn)s"=%(ColumnId)s'

    s1 = '%(ViewName)s."%(ColumnName)s"'
    s2 = '%(AliasNum)s."%(DataValue)s" AS "%(ColumnName)s"'
    s3 = '%(CardTable)s."%(CardColumn)s"'
    s4 = '%(CardTable)s."Created", %(CardTable)s."Modified"'
    s5 = '%(CardTable)s."%(CardUri)s"'

    for view, columns in _getAddressbookColumns(ctx, connection):
        i = 1
        sel2 = []
        tab2 = []
        options['ViewName'] = f'{catalog}.{schema}."{view}"'
        for column, index in columns.items():
            options['ColumnName'] = column
            options['ColumnId'] = index
            options['AliasNum'] = 'T%s' % i
            sel1.append(s1 % options)
            tab2.append(t2 % options)
            sel2.append(s2 % options)
            i += 1
        sel2.append(s3 % options)
        options['ViewSelect'] = ', '.join(sel2)
        options['ViewTable'] = ' '.join(tab2)
        tab1.append(t1 % options)
        yield catalog, schema, view, query % options, option
    sel1.append(s3 % options)
    sel1.append(s4 % options)
    sel1.append(s5 % options)
    options['ViewName'] = f'{catalog}.{schema}."{name}"'
    options['ViewSelect'] = ', '.join(sel1)
    options['ViewTable'] = ' '.join(tab1)
    yield catalog, schema, name, query % options, option


def _getViews():
    return {'CardTable':  f'{g_catalog}.{g_schema}."Cards"',       # noqa
            'CardColumn': 'Card',
            'CardUri':    'Uri',                                   # noqa
            'DataTable':  f'{g_catalog}.{g_schema}."CardValues"',  # noqa
            'DataColumn': 'Column',
            'DataValue':  'Value'}                                 # noqa


def _getAddressbookColumns(ctx, connection):
    view = None
    columns = OrderedDict()
    call = getDataSourceCall(ctx, connection, 'getColumns')
    result = call.executeQuery()
    while result.next():
        index = result.getInt(1)
        column = result.getString(2)
        name = result.getString(3)
        if not result.wasNull():
            if view is not None and view != name:
                yield view, columns
                columns = OrderedDict()
            columns[column] = index
            view = name
    if view is not None:
        yield view, columns
    result.close()
    call.close()
