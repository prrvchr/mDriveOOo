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

from ...config.helper import isRollerHandler

from ...logger.helper import getAvailableLoggers
from ...logger.helper import getDefaultHandler
from ...logger.helper import getFileUrl
from ...logger.helper import getHandlerIndex
from ...logger.helper import getIndexLevel
from ...logger.helper import getLevelIndex
from ...logger.helper import getLogHandlers
from ...logger.helper import getRollerUrl
from ...logger.helper import parseHandlerUrl

from ...unotool.helper import createService
from ...unotool.helper import getConfiguration
from ...unotool.helper import getPropertyValueSet

from ...configuration import g_identifier


class LogModel():
    def __init__(self, ctx, listener, jlg):
        self._ctx = ctx
        self._jlg = jlg
        self.disposed = False
        self._jloggers = set()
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

    def getLoggerNames1(self):
        return getAvailableLoggers(self._config, g_identifier)

    def getLoggerNames(self):
        loggers = set(getAvailableLoggers(self._config, g_identifier))
        if self._jlg:
            self._jloggers = set(name for name in self._pool.getLoggerNames() if name.startswith(g_identifier) and name not in loggers)
        loggers.update(self._jloggers)
        return sorted(loggers)

    def getDynamicHandler(self, name):
        if name not in self._jloggers:
            return None, None
        _, level, handler = self._settings[name]
        arguments = {'Level': level}
        if isRollerHandler(handler):
            url = parseHandlerUrl(self._ctx, name, getRollerUrl())
            arguments['RollerURL'] = url
        else:
            url = parseHandlerUrl(self._ctx, name, getFileUrl())
            arguments['FileURL'] = url
        properties = getPropertyValueSet(arguments)
        return createService(self._ctx, handler, properties), url

    def getLoggerSetting(self, name):
        if name not in self._settings:
            if self._config.hasByName(name):
                config = self._config.getByName(name)
                level = config.LogLevel
                enabled = level != OFF
                level = level if enabled else ALL
                handler = config.DefaultHandler
            else:
                level = ALL
                enabled = False
                handler = getDefaultHandler()
            self._settings[name] = [enabled, level, handler]
        enabled, level, handler = self._settings[name]
        return enabled, getLevelIndex(level), getHandlerIndex(handler), isRollerHandler(handler)

    def saveSetting(self):
        for name in self._settings:
            if not self._config.hasByName(name):
                continue
            enabled, level, handler = self._settings[name]
            level = level if enabled else OFF
            config = self._config.getByName(name)
            if level != config.LogLevel:
                config.LogLevel = level
                self._pool.getNamedLogger(name).Level = level
            if handler != config.DefaultHandler:
                self._pool.setLoggerRestart(name, self._getOldConfig(config), self._getConfig(config, handler))
                config.DefaultHandler = handler
        if self._config.hasPendingChanges():
            self._config.commitChanges()
            return True
        return False

    def getLogger(self, name):
        return self._pool.getNamedLogger(name)

    def enableLogger(self, name, enabled):
        self._settings[name][0] = enabled
        return getLevelIndex(self._settings[name][1]) if enabled else -1

# Public setter method
    def dispose(self):
        self.disposed = True
        if self._listener:
            self._pool.removeModifyListener(self._listener)
            self._listener = None

    def setLevel(self, name, index):
        self._settings[name][1] = getIndexLevel(index)

    def toggleHandler(self, name, index, roller):
        self._settings[name][2] = self._getLogHandler(index, roller)

# Private getter method
    def _getHandlerService(self, service, arguments):
        return createService(self._ctx, service, getPropertyValueSet(arguments))

    def _getOldConfig(self, config):
        return self._getConfig(config, config.DefaultHandler)

    def _getConfig(self, config, handler):
        return handler, config.HandlerSettings.Level

    def _getLogHandler(self, index, roller):
        return getLogHandlers()[index * (index + roller)]
