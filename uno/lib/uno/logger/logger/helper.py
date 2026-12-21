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

from com.sun.star.logging.LogLevel import SEVERE
from com.sun.star.logging.LogLevel import WARNING
from com.sun.star.logging.LogLevel import INFO
from com.sun.star.logging.LogLevel import CONFIG
from com.sun.star.logging.LogLevel import FINE
from com.sun.star.logging.LogLevel import FINER
from com.sun.star.logging.LogLevel import FINEST
from com.sun.star.logging.LogLevel import ALL
from com.sun.star.logging.LogLevel import OFF

from .logwrapper import LogWrapper

from ..unotool.helper import executeDesktopDispatch
from ..unotool.helper import getConfiguration
from ..unotool.helper import getLastNamedParts
from ..unotool.helper import getPathSubstitution
from ..unotool.helper import getResourceLocation

from ..config.configuration import g_jobservice
from ..config.configuration import g_logger
from ..config.configuration import g_roller
from ..config.configuration import g_sep

from ..configuration import g_basename
from ..configuration import g_defaultlog

import os
import xml.etree.ElementTree as ET


def getJavaLoggerPrefix():
    return 'jsl.'


def getCachedRowSetLogger():
    return 'jsl.io.github.prrvchr.java.rowset.internal.CachedRowSetWriter'


def getLogger(ctx, name=g_defaultlog, basename=g_basename, logger=None):
    return LogWrapper(ctx, name, basename, logger)


def getLoggerName(url):
    _path, filename = getLastNamedParts(url, g_sep)
    name, _ext = getLastNamedParts(filename)
    return name


def getLoggerPath(ctx, url, name):
    path = getPathSubstitution(ctx, url.replace('$(loggername)', name))
    return getLastNamedParts(path, g_sep)


def showLogger(ctx, listener=None, /, **kwargs):  # noqa
    url = g_jobservice + g_logger
    executeDesktopDispatch(ctx, url, listener, **kwargs)


def getLoggerUrl(ctx, name):
    settings = getConfiguration(ctx, '/org.openoffice.Office.Logging/Settings')
    if settings.hasByName(name):
        return getDefaultHandlerUrl(ctx, settings.getByName(name), name)
    return _getConsoleHandlerUrl()


def getDefaultHandlerUrl(ctx, config, name):
    return getHandlerUrl(ctx, config, config.DefaultHandler, name)


def getHandlerUrl(ctx, config, handler, name):
    if handler == 'com.sun.star.logging.FileHandler':
        return _getFileHandlerUrl(ctx, config, name), handler
    if handler == g_roller:
        return _getRollerHandlerUrl(ctx, config, name), handler
    return _getConsoleHandlerUrl()


def getHandlerIndex(handler):
    if handler in getLogHandlers():
        return getLogHandlers().index(handler)
    return 0


def getIndexLevel(index):
    if 0 <= index < len(_getLogLevels()):
        return _getLogLevels()[index]
    return OFF


def getLevelIndex(level):
    if level in _getLogLevels():
        return _getLogLevels().index(level)
    return -1


def getLogHandlers():
    return ('com.sun.star.logging.ConsoleHandler',
            'com.sun.star.logging.FileHandler',
            g_roller)


def getDefaultHandler():
    return getLogHandlers()[0]


def parseHandlerUrl(ctx, name, url):
    url = url.replace('$(loggername)', name)
    return getPathSubstitution(ctx, url)


def getFileUrl():
    return '$(userurl)/$(loggername).log'


def getRollerUrl():
    return '$(userurl)/logs/$(loggername).log'


def getConfiguredLoggers(ctx, identifier, xcu='Logging.xcu'):
    url = getResourceLocation(ctx, identifier, xcu)
    path = os.path.normpath(uno.fileUrlToSystemPath(url))
    if not os.path.exists(path):
        return []
    ns = 'http://openoffice.org/2001/registry'
    oor = {'oor': ns}
    settings = ET.parse(path).getroot().find(".//node[@oor:name='Settings']", oor)
    if settings is None:
        return []
    name = f'{{{ns}}}name'
    return [logger for node in settings.findall('node', oor) if (logger := node.get(name))]  # noqa


def _getLogLevels():
    return (SEVERE,
            WARNING,
            INFO,
            CONFIG,
            FINE,
            FINER,
            FINEST,
            ALL)


def _getFileHandlerUrl(ctx, config, name):
    return _getLoggerHandlerUrl(ctx, config, getFileUrl(), 'FileURL', name)


def _getRollerHandlerUrl(ctx, config, name):
    return _getLoggerHandlerUrl(ctx, config, getRollerUrl(), 'RollerURL', name)


def _getConsoleHandlerUrl():
    return None, 'com.sun.star.logging.ConsoleHandler'


def _getLoggerHandlerUrl(ctx, config, url, setting, name):
    handler = config.getByName('HandlerSettings')
    if handler.hasByName(setting):
        url = handler.getByName(setting)
    return parseHandlerUrl(ctx, name, url)
