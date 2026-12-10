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

from com.sun.star.logging.LogLevel import INFO
from com.sun.star.logging.LogLevel import SEVERE

from com.sun.star.sdbc import SQLException

from com.sun.star.sdbcx import XDataDefinitionSupplier
from com.sun.star.sdbcx import XCreateCatalog
from com.sun.star.sdbcx import XDropCatalog

from ..driver import Driver as DriverBase


class Driver(DriverBase,
             XDataDefinitionSupplier,
             XCreateCatalog,
             XDropCatalog):

    def __init__(self, ctx, config, lock, level, implementation):
        services = ('com.sun.star.sdbc.Driver', 'com.sun.star.sdbcx.Driver')
        super().__init__(ctx, config, lock, level, implementation, services)

    # XDataDefinitionSupplier
    def getDataDefinitionByConnection(self, connection):
        try:
            mtd = 'getDataDefinitionByConnection'
            self._logger.logprb(INFO, self._cls, mtd, 10501)
            data = None
            if connection.supportsService("com.sun.star.sdbcx.DatabaseDefinition"):
                data = connection
            return data
        except SQLException as e:
            self._logger.logprb(SEVERE, self._cls, mtd, 10502, e.__class__.__name__, e.Message)
            raise

    def getDataDefinitionByURL(self, url, infos):
        self._logger.logprb(INFO, self._cls, 'getDataDefinitionByURL', 10601, url)
        data = None
        if self.acceptsURL(url):
            data = self.getDataDefinitionByConnection(self.connect(url, infos))
        return data

    # XCreateCatalog
    def createCatalog(self, _info):
        self._logger.logprb(INFO, self._cls, 'createCatalog', 10701)

    # XDropCatalog
    def dropCatalog(self, name, _info):
        self._logger.logprb(INFO, self._cls, 'dropCatalog', 10801, name)
