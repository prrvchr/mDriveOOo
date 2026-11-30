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

from com.sun.star.logging.LogLevel import OFF

from com.sun.star.lang import XServiceInfo
from com.sun.star.lang import XInitialization

from .loghandler import BaseHandler

from ..unotool import createService
from ..unotool import getResourceLocation
from ..unotool import getSimpleFile

from ..config.configuration import g_folderlog

from ..configuration import g_identifier

from threading import Lock


class RollerHandler(BaseHandler,
                    XServiceInfo,
                    XInitialization):
    def __init__(self, ctx, *args):
        super().__init__(ctx)
        self._ctx = ctx
        self._url = None
        self._lock = Lock()
        self._sf = getSimpleFile(ctx)
        self._out = createService(ctx, 'com.sun.star.io.TextOutputStream')
        self._out.setEncoding(self._encoding)
        if args:
            self.initialize(args)

    # XInitialization
    def initialize(self, args):
        if len(args) == 1 and isinstance(args[0], tuple):
            args = args[0]
        url = None
        for arg in args:
            if arg.Name == 'FileURL':
                url = arg.Value
            elif arg.Name == 'Encoding' and arg.Value:
                self.Encoding = arg.Value
            elif arg.Name == 'Level' and arg.Value is not None:
                self.Level = arg.Value
            elif arg.Name == 'Formatter' and arg.Value is not None:
                self.Formatter = arg.Value
        if url:
            path = getResourceLocation(self._ctx, g_identifier, g_folderlog)
            self._url = url.replace('$(userurl)', path)
            self._initLog()

    # XLogHandler
    @BaseHandler.Encoding.setter  # noqa
    def Encoding(self, value):
        self._encoding = value
        self._out.setEncoding(value)

    def publish(self, record):
        if self._url and self._level <= record.Level < OFF:
            with self._lock:
                self._publishRecord(record)
            return True
        return False

    # XServiceInfo
    def supportsService(self, service):
        return service in self.getSupportedServiceNames()

    def getImplementationName(self):
        raise NotImplementedError

    def getSupportedServiceNames(self):
        raise NotImplementedError

    # Private methods
    def _initLog(self):
        if self._url and not self._sf.exists(self._url):
            self._publishMessage(self._formatter.getHead())

    def _publishRecord(self, record):
        self._initLog()
        self._publishMessage(self._formatter.format(record))

    def _publishMessage(self, msg):
        output = self._sf.openFileWrite(self._url)
        output.seek(output.getLength())
        self._out.setOutputStream(output)
        self._out.writeString(msg)
        self._out.getOutputStream().flush()
        self._out.getOutputStream().closeOutput()
