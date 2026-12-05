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

from com.sun.star.logging.LogLevel import ALL
from com.sun.star.logging.LogLevel import OFF

from ...logger.loggerpool import LoggerPool

from ...logger.helper import getAvailableLoggers
from ...logger.helper import getDefaultHandler
from ...logger.helper import getHandlerIndex
from ...logger.helper import getIndexLevel
from ...logger.helper import getLevelIndex
from ...logger.helper import getLogHandlers
from ...logger.helper import isRollerHandler

from ...unotool.helper import getConfiguration

from ...configuration import g_identifier


class LogModel():
    def __init__(self, ctx, listener):
        self._ctx = ctx
        self._level = ALL
        self.disposed = False
        self._listener = listener
        self._pool = LoggerPool(ctx)
        self._pool.addModifyListener(listener)
        path = '/org.openoffice.Office.Logging/Settings'
        self._config = getConfiguration(ctx, path, True)
        self._settings = {}

# Public getter method
    def initLoggers(self):
        self._settings = {}
        return self.getLoggerNames()

    def getLoggerNames(self):
        return getAvailableLoggers(self._config, g_identifier)

    def getLogger(self, name):
        return self._pool.getNamedLogger(name)

    def getLoggerIndex(self):
        return self._index if self._index else -1

    def getLoggerSetting(self, name):
        return self._getLoggerSetting(name)

    def saveSetting(self):
        for name in self._settings:
            if not self._config.hasByName(name):
                continue
            level, handler = self._settings[name]
            config = self._config.getByName(name)
            if level != config.LogLevel:
                config.LogLevel = level
                self._pool.getNamedLogger(name).Level = level
            if handler != config.DefaultHandler:
                self._pool.setLoggerRestart(name, config.DefaultHandler, handler)
                config.DefaultHandler = handler
        if self._config.hasPendingChanges():
            self._config.commitChanges()
        return False

# Public setter method
    def dispose(self):
        self.disposed = True
        if self._listener:
            self._pool.removeModifyListener(self._listener)
            self._listener = None

    def enableLogger(self, name, enabled):
        level = self._level if enabled else OFF
        self._settings[name][0] = level
        return getLevelIndex(level)

    def setLevel(self, name, index):
        self._settings[name][0] = getIndexLevel(index)

    def toggleHandler(self, name, index, roller):
        self._settings[name][1] = self._getLogHandler(index, roller)

# Private getter method
    def _getLoggerSetting(self, name):
        if name not in self._settings:
            if self._config.hasByName(name):
                config = self._config.getByName(name)
                level = config.LogLevel
                handler = config.DefaultHandler
            else:
                level = OFF
                handler = getDefaultHandler()
            self._settings[name] = [level, handler]
        level, handler = self._settings[name]
        if level != OFF:
            self._level = level
        return level != OFF, getLevelIndex(level), getHandlerIndex(handler), isRollerHandler(handler)

    def _getLogHandler(self, index, roller):
        return getLogHandlers()[index * (index + roller)]
