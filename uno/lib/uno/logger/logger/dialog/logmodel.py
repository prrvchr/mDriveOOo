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

from com.sun.star.awt import Rectangle

from com.sun.star.logging.LogLevel import ALL
from com.sun.star.logging.LogLevel import INFO
from com.sun.star.logging.LogLevel import SEVERE

from ..loggerpool import LoggerPool

from ..logwrapper import LogWrapper

from ...unotool.changelistener import ChangesListener

from ..helper import getDefaultHandlerUrl
from ..helper import getHandlerUrl
from ..helper import getIndexLevel
from ..helper import getLevelIndex
from ..helper import getLoggerContent

from ...config.helper import isRollerHandler

from ...setup.task.helper import isLinuxDistribution
from ...setup.task.helper import parseRequirements

from ...unotool.helper import getConfiguration
from ...unotool.helper import getPathSubstitution
from ...unotool.helper import getResourceLocation
from ...unotool.helper import getSimpleFile
from ...unotool.helper import getStringResource

from ...config.configuration import g_dialog
from ...config.configuration import g_requirements

from ...configuration import g_extension
from ...configuration import g_identifier

from importlib import metadata
from packaging.requirements import Requirement
import os
import sys
import sysconfig
import traceback


class LogModel():
    def __init__(self, ctx, callback, logger, handler, url):
        self._ctx = ctx
        self._name = logger.Name
        self._info = INFO
        self._pool = LoggerPool(ctx)
        self._sf = getSimpleFile(ctx)
        self._config = getConfiguration(ctx, g_identifier, True)
        self._logger = LogWrapper(ctx, basename='Logger', logger=logger)
        if handler:
            self._listener = None
            self._logconfig = None
            self._level = logger.Level
            self._maxsize = 0
            self._url, self._handler = url, handler.getImplementationName()
        else:
            self._listener = ChangesListener(callback)
            path = f'/org.openoffice.Office.Logging/Settings/{logger.Name}'
            self._logconfig = getConfiguration(ctx, path, True)
            self._logconfig.addChangesListener(self._listener)
            self._level = self._getHandlerSettings('Level', ALL)
            self._maxsize = self._getHandlerSettings('MaxSize', 0)
            self._url, self._handler = getDefaultHandlerUrl(ctx, self._logconfig, logger.Name)
        self._resolver = getStringResource(ctx, g_identifier, g_dialog, 'LogWindow')
        self._resources = {'RestartMsg': 'LogWindow.Label3.Label.%s'}  # noqa

    @property
    def _index(self):
        return getLevelIndex(self._level)

# Public getter method
    def getInitData(self):
        return self._getLogPosSize(), self.getTitle(), *self._getOptionData()

    def changeDefaultHandler(self, handler):
        self._url, self._handler = getHandlerUrl(self._ctx, self._logconfig, handler, self._logger.Name)
        return self._getOptionData()

    def changeLogLevel(self):
        return self._getOptionData()

    def getLogIndex(self, level):
        return getLevelIndex(level)

    def getLoggerData(self):
        if self._url and self._sf.exists(self._url):
            return getLoggerContent(self._sf, self._url)
        return ''

    def getLoggerName(self):
        return self._name

    def getTitle(self):
        return f'{g_extension} - {self._name}'

# Public setter method
    def saveOptions(self, index, maxsize):
        if self._logconfig:
            level = getIndexLevel(index)
            if level != self._level:
                self._pool.setLoggerRestart(self._name, self._getOldConfig(), self._getNewConfig(level))
                self._setHandlerSettings('Level', level)
                self._level = level
            if self._isRoller() and maxsize != self._maxsize:
                self._setHandlerSettings('MaxSize', maxsize)
                self._maxsize = maxsize
            if self._logconfig.hasPendingChanges():
                self._logconfig.commitChanges()
        return self._getRestartMsg()

    def _getOldConfig(self):
        return self._handler, self._level

    def _getNewConfig(self, level):
        return self._handler, level

    def clearLogger(self):
        if self._isRoller():
            self._setHandlerSettings('RollerURL', self._url)
            self._logconfig.commitChanges()

    def removeLogHandler(self, handler):
        self._logger.removeLogHandler(handler)

    def removeChangeListener(self):
        if self._logconfig and self._listener:
            self._logconfig.removeChangesListener(self._listener)
            self._listener = None

    def savePosSize(self, possize):
        loggers = self._config.getByName('LogPosSizes')
        value = uno.Any('[]long', (possize.X, possize.Y, possize.Width, possize.Height))
        if loggers.hasByName(self._name):
            node = loggers.getByName(self._name)
        else:
            node = loggers.createInstance()
            loggers.insertByName(self._name, node)
        uno.invoke(node, 'replaceByName', ('LogPosSize', value))
        if self._config.hasPendingChanges():
            self._config.commitChanges()

    def logInfos(self):
        level = self._info
        self._logger.logr(level, 20101, sys.version)
        if isLinuxDistribution(self._ctx):
            self._logger.logr(level, 20102, sys.executable)
        else:
            url = getPathSubstitution(self._ctx, '$(prog)')
            path = os.path.realpath(uno.fileUrlToSystemPath(url))
            self._logger.logr(level, 20103, path)
        self._logger.logr(level, 20104, sysconfig.get_config_var('EXT_SUFFIX'))
        self._logger.logr(level, 20105, os.pathsep.join(sys.path))
        # If a requirements file exists at the extension root,
        # then we check if the requirements are met
        url = getResourceLocation(self._ctx, g_identifier, g_requirements)
        if getSimpleFile(self._ctx).exists(url):
            self._logRequirements(level, url)

# Private setter method
    def _setHandlerSettings(self, name, value):
        if self._logconfig.hasByName('HandlerSettings'):
            config = self._logconfig.getByName('HandlerSettings')
            if config.hasByName(name):
                config.replaceByName(name, value)
            else:
                config.insertByName(name, value)

    def _getRestartMsg(self):
        state = self._pool.getLoggerRestart(self._name)
        resource = self._resources.get('RestartMsg') % state
        return self._resolver.resolveString(resource)

    def _logRequirements(self, default, url):
        info = sys.version_info
        ver = '%s.%s.%s' % (info.major, info.minor, info.micro)
        for requirement in parseRequirements(url):
            name = requirement.name
            level = default
            try:
                data = self._getMetadata(name)
                if data is None:
                    level = SEVERE
                    msg = self._getMissingMessage(name)
                else:
                    msg = self._getPackageMessage(requirement, name, data, ver)
            except Exception as e:
                msg = self._logger.resolveString(20207, name, e, traceback.format_exc())
                level = SEVERE
            self._logger.logr(level, 20208, msg)

# Private getter method
    def _isRoller(self):
        return isRollerHandler(self._handler)

    def _getOptionData(self):
        return self._isRoller(), self._getRestartMsg(), self._maxsize, *self._getLevelData()

    def _getLevelData(self):
        return self._index, self._logger.Level <= self._info

    def _getHandlerSettings(self, name, value):
        if self._logconfig.hasByName('HandlerSettings'):
            config = self._logconfig.getByName('HandlerSettings')
            if config.hasByName(name):
                value = config.getByName(name)
        return value

    def _getLogPosSize(self):
        loggers = self._config.getByName('LogPosSizes')
        if loggers.hasByName(self._name):
            return Rectangle(*loggers.getByName(self._name).getPropertyValue('LogPosSize'))
        return Rectangle(-1, -1, -1, -1)

    def _isLoggerLoaded(self):
        return self._url is not None

    def _getMetadata(self, name):
        try:
            return metadata.metadata(name)
        except metadata.PackageNotFoundError:
            return None

    def _getPackageMessage(self, requirement, name, data, ver):
        dver = data.get('Version')
        pver = data.get('Requires-Python')
        if pver is None:
            pver = '>=' + ver

        location = None
        distfiles = metadata.files(name)
        if distfiles:
            location = str(distfiles[0].locate().parent.parent)

        if location:
            req = Requirement('python' + pver)
            is_version_match = requirement.specifier.contains(dver)
            is_python_match = req.specifier.contains(ver)

            rver = str(requirement.specifier) if requirement.specifier else ""
            if is_version_match:
                if is_python_match:
                    msg = self._logger.resolveString(20201, name, dver, location)
                else:
                    msg = self._logger.resolveString(20202, name, dver, pver, ver, location)
            elif is_python_match:
                msg = self._logger.resolveString(20203, name, dver, rver, location)
            else:
                msg = self._logger.resolveString(20204, name, dver, pver, rver, ver, location)
        else:
            rver = str(requirement.specifier) if requirement.specifier else ""
            msg = self._logger.resolveString(20205, name, dver, rver)
        return msg

    def _getMissingMessage(self, name):
        return self._logger.resolveString(20206, name)
