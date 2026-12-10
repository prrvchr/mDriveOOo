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

import unohelper

from com.sun.star.lang import XServiceInfo

from com.sun.star.logging.LogLevel import INFO
from com.sun.star.logging.LogLevel import SEVERE

from com.sun.star.sdbc import XDriver
from com.sun.star.sdbc import SQLException

from .documenthandler import DocumentHandler

from .config.configuration import State

from .helper import getException

from .unotool.helper import createService
from .unotool.helper import getPropertyValueSet
from .unotool.helper import getResourceLocation

from .logger.helper import getLogger

from .helper import getSetupState

from .jdbcdriver.configuration import g_drivers
from .jdbcdriver.configuration import g_apilevel

from .configuration import g_basename
from .configuration import g_dbname
from .configuration import g_defaultlog
from .configuration import g_driver
from .configuration import g_identifier
from .configuration import g_protocol
from .configuration import g_url
from .configuration import g_user
from .configuration import g_version

import traceback


class Driver(unohelper.Base,
             XServiceInfo,
             XDriver):
    def __init__(self, ctx, config, lock, level, implementation, services):
        self._ctx = ctx
        self._cls = 'Driver'
        mtd = '__init__'
        self._lock = lock
        self._config = config
        self._level = level
        self._implementation = implementation
        self._services = services
        self._logger = getLogger(ctx, g_defaultlog, g_basename)
        self._logger.logprb(INFO, self._cls, mtd, 10101, implementation, g_apilevel[level])
        state = getSetupState(ctx)
        self._error = False
        if state.runnable:
            try:
                driver = createService(ctx, g_drivers, level, self._logger.Logger)
            except SQLException as e:
                self._error = True
                State.restart = True
                self._driver = None
                self._logger.logp(SEVERE, self._cls, mtd, e.Message)
            else:
                self._driver = driver
                self._logger.logprb(INFO, self._cls, mtd, 10102, implementation, g_apilevel[level])
        else:
            State.restart = True
            self._driver = None
            self._logger.logp(SEVERE, self._cls, mtd, state.getMessage(ctx))
        self._version = [int(x) for x in g_version.split('.')] + [0, 0]
        # FIXME: If we want to add the StorageChangeListener only once,
        # FIXME: we need to be able to retrieve the DocumentHandler (keep a reference)
        self._handlers = []

    # XDriver
    def connect(self, url, infos):
        mtd = 'connect'
        # XXX: We need to test first if configuration is OK...
        newinfos, document, storage, location = self._getConnectionInfo(infos)
        if storage is None or location is None:
            self._logException(10202, url)
            raise self._getException(1001, None, 10201, 10202, url)
        handler = None
        driver = self._getDriver(mtd)
        try:
            handler = self._getDocumentHandler(driver, location)
            # XXX: Getting path from handler unpacks the database files
            path = handler.getConnectionUrl(storage)
            self._logger.logprb(INFO, self._cls, mtd, 10203, location)
            connection = driver.connect(path, newinfos)
        except SQLException:
            # XXX: Database files will only be deleted if they have been unpacked
            if handler:
                handler.removeFolder()
            raise
        except Exception as e:
            self._logger.logprb(SEVERE, self._cls, mtd, 10205, str(e), traceback.format_exc())
            # XXX: Database files will only be deleted if they have been unpacked
            if handler:
                handler.removeFolder()
            raise
        # XXX: Connection has been done we can add close and change listener to document
        self._setDocumentHandler(document, handler)
        version = connection.getMetaData().getDriverVersion()
        self._logger.logprb(INFO, self._cls, mtd, 10204, g_dbname, version, g_user)
        return connection

    def acceptsURL(self, url):
        accept = url and url.startswith(g_url)
        self._logger.logprb(INFO, self._cls, 'acceptsURL', 10301 + int(accept), url)
        return accept

    def getPropertyInfo(self, url, infos):
        try:
            mtd = 'getPropertyInfo'
            self._logger.logprb(INFO, self._cls, mtd, 10401, url)
            # XXX: We need to test first if configuration is OK...
            if not self.acceptsURL(url) or self._driver is None:
                if self._driver is None:
                    state = getSetupState(self._ctx)
                    self._logger.logp(SEVERE, self._cls, mtd, state.getMessage(self._ctx))
                return ()
            drvinfo = self._getDriver(mtd).getPropertyInfo(g_protocol, infos)
            for info in drvinfo:
                self._logger.logprb(INFO, self._cls, mtd, 10402, info.Name, info.Value)
            return drvinfo
        except SQLException as e:
            self._logger.logp(SEVERE, self._cls, mtd, 10403, e.__class__.__name__, e.Message)
            raise
        except Exception as e:
            self._logger.logprb(SEVERE, self._cls, mtd, 10404, e.__class__.__name__, traceback.format_exc())
            raise

    def getMajorVersion(self):
        return self._version[0]

    def getMinorVersion(self):
        return self._version[1]

    # XServiceInfo
    def supportsService(self, service):
        return service in self._services

    def getImplementationName(self):
        return self._implementation

    def getSupportedServiceNames(self):
        return self._services

    # Driver private getter methods
    def _getDriver(self, mtd):
        with self._lock:
            if self._driver is None:
                if self._error:
                    try:
                        driver = createService(self._ctx, g_drivers, self._level, self._logger.getLogger())
                    except SQLException as e:
                        self._logger.logp(SEVERE, self._cls, mtd, e.Message)
                        raise
                    else:
                        self._error = False
                        self._driver = driver
                else:
                    state = getSetupState(self._ctx)
                    msg = state.getMessage(self._ctx)
                    self._logger.logp(SEVERE, self._cls, mtd, msg)
                    raise SQLException(msg, self, '08001', state.code, None)
            return self._driver

    def _getConnectionInfo(self, infos):
        document = storage = url = None
        crs = self._config.getByName('UseCachedRowSet')
        rstype = self._config.getByName('ResultSetType')
        system = self._config.getByName('ShowSystemTable')
        newinfos = {'Url': g_url, 'UseCachedRowSet': crs, 'ResultSetType': rstype, 'ShowSystemTable': system}
        if g_user:
            newinfos['user'] = g_user
        if g_driver:
            path = getResourceLocation(self._ctx, g_identifier, g_driver)
            newinfos['JavaDriverClassPath'] = path
        for info in infos:
            if info.Name == 'URL':
                url = info.Value
            elif info.Name == 'Storage':
                storage = info.Value
            elif info.Name == 'Document':
                document = info.Value
            else:
                newinfos[info.Name] = info.Value
        return getPropertyValueSet(newinfos), document, storage, url

    def _getHandler(self, location):
        document = None
        # XXX: If we want to be able to remove dead handler we need to do copy
        for handler in self._handlers[:]:
            url = handler.URL
            # XXX: The URL is None for a closed connection and can be cleared.
            if url is None:
                self._handlers.remove(handler)
            elif url == location:
                document = handler
        return document

    def _getDocumentHandler(self, driver, location):
        with self._lock:
            handler = self._getHandler(location)
            if handler is None:
                handler = DocumentHandler(self._ctx, self._lock, self._logger, driver, location)
            return handler

    def _setDocumentHandler(self, document, handler):
        with self._lock:
            # FIXME: We only add handler if connection is successful
            if handler not in self._handlers:
                if self._setListener(document, handler):
                    self._handlers.append(handler)

    def _setListener(self, document, handler):
        # FIXME: With OpenOffice there is no Document in the info
        # FIXME: parameter provided during the connection
        if document is None:
            document = handler.getDocument()
        if document is not None:
            document.addStorageChangeListener(handler)
            document.addCloseListener(handler)
            return True
        return False

    def _logException(self, resource, *args):
        self._logger.logprb(SEVERE, 'Driver', 'connect', resource, *args)

    def _getException(self, code, exc, state, resource, *args):
        return getException(self._logger, self, code, exc, state, resource, *args)
