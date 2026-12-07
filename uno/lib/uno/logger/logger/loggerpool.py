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

import uno
import unohelper

from com.sun.star.logging import XLoggerPool2  # @UnresolvedImport

from .logger import Logger

from ..config.helper import isRollerHandlers

from ..unotool.helper import getStringResourceWithLocation

from threading import Lock


class LoggerPool(unohelper.Base,
                 XLoggerPool2):
    def __init__(self, ctx):
        self._ctx = ctx
        self._default = 'org.openoffice.logging.DefaultLogger'
        self._pool = ctx.getByName('/singletons/com.sun.star.logging.LoggerPool')

    # FIXME: for the LoggerPool, the modify listener is global
    _listeners = set()
    # FIXME: for the Logger, the modify listener is global
    _loggers = {}
    _resolvers = {}
    _handlers = {}
    _restarts = {}
    _lock = Lock()

    # XLoggerPool
    def getNamedLogger(self, name):
        logger = self._getNamedLogger(name)
        listeners = LoggerPool._loggers[name]
        return Logger(self._ctx, logger, listeners)

    def getDefaultLogger(self):
        return self.getNamedLogger(self._default)

    # XLoggerPool2
    def getLocalizedLogger(self, name, url, basename):
        logger = self._getNamedLogger(name)
        listeners = LoggerPool._loggers[name]
        resolver = self._getLoggerResolver(url, basename)
        return Logger(self._ctx, logger, listeners, resolver)

    def getLocalizedLoggerFromLogger(self, logger, url, basename):
        resolver = self._getLoggerResolver(url, basename)
        return Logger(self._ctx, logger, set(), resolver)

    def getLoggerNames(self):
        with LoggerPool._lock:
            return tuple(LoggerPool._loggers.keys())

    def getFilteredLoggerNames(self, fltr):
        start = len(fltr) + 1
        with LoggerPool._lock:
            return tuple(name[start:] for name in LoggerPool._loggers if name.startswith(fltr))

    def addModifyListener(self, listener):
        with LoggerPool._lock:
            LoggerPool._listeners.add(listener)

    def removeModifyListener(self, listener):
        with LoggerPool._lock:
            LoggerPool._listeners.discard(listener)

    # Pure Python methods
    def setLoggerRestart(self, name, old, new):
        with LoggerPool._lock:
            initial, _ = LoggerPool._restarts.setdefault(name, (old, old))
            if initial != new:
                LoggerPool._restarts[name] = (initial, new)
            else:
                del LoggerPool._restarts[name]

    def getLoggerRestart(self, name):
        with LoggerPool._lock:
            if name not in LoggerPool._restarts:
                return 0
            return self._getRestartState(*LoggerPool._restarts[name])

    # Private methods
    def _getRestartState(self, old, new):
        (oldhandler, oldlevel), (newhandler, newlevel) = old, new
        handler = oldhandler != newhandler
        # If the handler is RollerHandler, the level does not require a dedicated restart.
        level = False if isRollerHandlers(oldhandler, newhandler) else oldlevel != newlevel
        return int(handler) + 2 * int(level)

    def _getNamedLogger(self, name):
        with LoggerPool._lock:
            toadd = name not in LoggerPool._loggers
            if toadd:
                LoggerPool._loggers[name] = set()
        logger = self._pool.getNamedLogger(name)
        if toadd:
            self._notifyListener()
        return logger

    def _getLoggerResolver(self, url, basename):
        key = '%s/%s' % (url, basename)
        with LoggerPool._lock:
            if key not in LoggerPool._resolvers:
                LoggerPool._resolvers[key] = getStringResourceWithLocation(self._ctx, url, basename)
        return LoggerPool._resolvers[key]

    def _notifyListener(self):
        event = uno.createUnoStruct('com.sun.star.lang.EventObject')
        event.Source = self
        with LoggerPool._lock:
            listeners = list(LoggerPool._listeners)
        for listener in listeners:
            listener.modified(event)
