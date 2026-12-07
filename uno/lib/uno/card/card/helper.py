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

from com.sun.star.logging.LogLevel import SEVERE

from ..setup.setupcheck import Check

from ..dbinit import getDataSourceUrl

from ..dbtool.helper import getSqlException as getException

from ..logger.helper import getLogger

from ..helper import getExtensions

from ..dbtool.configuration import g_dotcode

from ..jdbcdriver.configuration import g_java
from ..jdbcdriver.configuration import g_script

from ..configuration import g_basename
from ..configuration import g_defaultlog
from ..configuration import g_extension


def getSetupState(ctx):
    database = getDataSourceUrl(ctx)
    java = g_extension, g_java, g_script
    return Check.getState(ctx, database=database, java=java, python=True, extensions=getExtensions())


def getUserId(metadata):
    return metadata.get('User')


def getUserSchema(metadata):
    # FIXME: We need to replace the dot for schema name
    # FIXME: g_dotcode is used in database procedure too...
    return metadata.get('Name').replace('.', chr(g_dotcode))


def getSqlException(ctx, source, state, code, cls, mtd, *args):
    logger = getLogger(ctx, g_defaultlog, g_basename)
    return getLogException(logger, source, state, code, cls, mtd, *args)


def getLogException(logger, source, state, code, cls, mtd, *args):
    status = logger.resolveString(state)
    msg = logger.resolveString(code, *args)
    logger.logp(SEVERE, cls, mtd, msg)
    return getException(status, code, msg, source)
