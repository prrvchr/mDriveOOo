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

from com.sun.star.beans.PropertyAttribute import BOUND

from com.sun.star.logging.LogLevel import INFO

from com.sun.star.ucb.ContentInfoAttribute import KIND_DOCUMENT
from com.sun.star.ucb.ContentInfoAttribute import KIND_FOLDER

from com.sun.star.ucb import IllegalIdentifierException

from ..lib.user import User as BaseUser

from ..oauth20.oauth2tool import getRequest
from ..oauth20.configuration import g_service

from ..dbtool.helper import currentDateTimeInTZ
from ..dbtool.helper import currentUnoDateTime

from ..unotool.helper import generateUuid
from ..unotool.helper import getProperty
from ..unotool.helper import getUriFactory

from ..database import DataBase

from ..helper import getContentInfo
from ..helper import getExceptionMessage
from ..helper import showWarning

from .content import Content

from .configuration import g_ucbfolder
from .configuration import g_ucbfile

from ..config.configuration import g_sep

from ..configuration import g_extension
from ..configuration import g_ucpfolder
from ..configuration import g_scheme

from threading import Event


class User(BaseUser):
    def __init__(self, ctx, source, logger, database, provider, sync, name, password=''):
        self._ctx = ctx
        self._name = name
        self._sync = sync
        self._expired = None
        self.Provider = provider
        # self.CanAddChild = not self.Provider.GenerateIds
        self.CanAddChild = True
        self._logger = logger
        self._factory = None
        metadata = database.selectUser(name)
        new = metadata is None
        if not new:
            request = getRequest(ctx, self.Provider.Scheme, name)
            if request is None:
                # If we have a Null value here then it means that the user has abandoned
                # the OAuth2 Wizard, there is nothing more to do except throw an exception
                title, msg = self._getExceptionMessage(90101, name)
                showWarning(self._ctx, title, msg)
                raise IllegalIdentifierException(msg, source)
        else:
            if not self.Provider.isOnLine():
                title, msg = self._getExceptionMessage(90103, name)
                showWarning(self._ctx, title, msg)
                raise IllegalIdentifierException(msg, source)
            request = getRequest(ctx, self.Provider.Scheme, name)
            if request is None:
                # If we have a Null value here then it means that the user has abandoned
                # the OAuth2 Wizard, there is nothing more to do except throw an exception
                title, msg = self._getExceptionMessage(90101, g_service)
                showWarning(self._ctx, title, msg)
                raise IllegalIdentifierException(msg, source)
            user = self.Provider.getUser(source, request, name)
            metadata = database.insertUser(user)
            if metadata is None:
                title, msg = self._getExceptionMessage(90105, name)
                showWarning(self._ctx, title, msg)
                raise IllegalIdentifierException(msg, source)
            if not database.createUser(name, password):
                title, msg = self._getExceptionMessage(90107, name)
                showWarning(self._ctx, title, msg)
                raise IllegalIdentifierException(msg, source)
        self._paths = {}
        self._contents = {}
        self._lock = None
        self._metadata = metadata
        self.Request = request
        self.DataBase = DataBase(ctx, database.Url, name, password)
        if new:
            # Start Replicator for pushing changes…
            self._lock = Event()
            self._sync.set()
        self._logger.logprb(INFO, 'User', '__init__', 90109)

    @property
    def Name(self):
        return self._metadata.get('UserName')

    @property
    def Id(self):
        return self._metadata.get('UserId')

    @property
    def RootId(self):
        return self._metadata.get('RootId')

    @property
    def ShareId(self):
        return self._metadata.get('ShareId')

    @property
    def Token(self):
        return self._metadata.get('Token')

    @Token.setter
    def Token(self, token):
        self._metadata['Token'] = token
        self.DataBase.updateToken(self.Id, token)

    @property
    def SessionMode(self):
        return self.Request.getSessionMode(self.Provider.Host)

    @property
    def DateCreated(self):
        return self._metadata.get('DateCreated')

    @property
    def DateModified(self):
        return self._metadata.get('DateModified')

    @property
    def TimeStamp(self):
        return self._metadata.get('TimeStamp')

    @TimeStamp.setter
    def TimeStamp(self, timestamp):
        self._metadata['TimeStamp'] = timestamp
        self.DataBase.updateTimeStamp(self.Id, timestamp)

    # method called from DataSource
    def dispose(self):
        self.DataBase.dispose()
        self.releaseLock()

    # method called from Replicator
    def releaseLock(self):
        if self._lock is not None and not self._lock.is_set():
            self._lock.set()

    # method called from ContentResultSet.queryContent()
    def getContentByUrl(self, authority, url):
        uri = self._getUriFactory().parse(url)
        return self.getContentByUri(authority, uri)

    # method called from Content.getParent()
    def getContentByParent(self, authority, itemid, path):
        isroot = itemid == self.RootId
        return self._getContent(authority, path.rstrip(g_sep), isroot)

    # method called from DataSource.queryContent()
    def getContentByUri(self, authority, uri):
        path = uri.getPath().rstrip(g_sep)
        return self._getContent(authority, path, not path)

    def setLock(self):
        if self._lock is not None:
            self._lock.wait()

    # method called from Content._identifier
    def getContentIdentifier(self, authority, path, title):
        return self._getScheme(authority) + path + title

    def createNewContent(self, authority, parentid, path, title, contentype):
        data = self._getNewContent(parentid, path, title, contentype)
        content = Content(self._ctx, self, authority, data, True)
        return content

    def getCreatableContentsInfo(self, canaddchild):
        content = []
        if self.CanAddChild and canaddchild:
            properties = (getProperty('Title', 'string', BOUND), )
            content.append(getContentInfo(g_ucbfolder, KIND_FOLDER, properties))
            content.append(getContentInfo(g_ucbfile, KIND_DOCUMENT, properties))
            # if self.Provider.hasProprietaryFormat:
            #     content.append(getContentInfo(self.Provider.ProprietaryFormat, KIND_DOCUMENT, properties))
        return tuple(content)

    def updateContent(self, itemid, prop, value):
        updated, clear = self.DataBase.updateContent(self.Id, itemid, prop, value)
        if clear:
            # if Title as been changed then we need to clear paths cache
            self._paths = {}
        if updated:
            # Start Replicator for pushing changes…
            self._sync.set()

    def insertNewContent(self, _authority, content):
        timestamp = currentDateTimeInTZ()
        inserted = self.DataBase.insertNewContent(self.Id, content, timestamp)
        if inserted:
            # Start Replicator for pushing changes…
            self._sync.set()
        return inserted

    def deleteNewIdentifier(self, itemid):
        if self.Provider.GenerateIds:
            self.DataBase.deleteNewIdentifier(self.Id, itemid)

    def getChildren(self, authority, path, title, properties):
        scheme = self._getScheme(authority)
        return self.DataBase.getChildren(self.Id, scheme, self._composePath(path, title), properties, self.SessionMode)

    def getChildId(self, parentid, path, title, newtitle):
        return self.DataBase.getChildId(parentid, self._composePath(path, title), newtitle)

    def updateConnectionMode(self, itemid, mode):
        return self.DataBase.updateConnectionMode(self.Id, itemid, mode)

    def getRootMetaData(self):
        return self._getContentMetaData(self.RootId, g_sep, '', None, True, True,
                                        g_ucbfolder, self.DateCreated, self.DateModified)

    # Private methods
    def _getContent(self, authority, path, isroot):
        # XXX: Calls can be made with identifiers that do not exist,
        # XXX: in this case we must return None.
        data = None
        if isroot:
            data = self.getRootMetaData()
        else:
            data = self.DataBase.getItem(self.Id, path)
        content = None
        if data is not None:
            content = Content(self._ctx, self, authority, data)
        return content

    def _getScheme(self, authority):
        scheme = g_scheme + '://'
        if authority:
            scheme += self.Name
        return scheme

    def _composePath(self, path, title):
        path += title
        # XXX: If the path doesn't end with a slash, we need to add one
        if not path.endswith(g_sep):
            path += g_sep
        return path

    def _getNewContent(self, parentid, path, title, contentype):
        timestamp = currentUnoDateTime()
        isfolder = contentype == g_ucbfolder
        itemid = self._getNewIdentifier()
        path = self._composePath(path, title)
        return self._getContentMetaData(itemid, path, '', parentid, False,
                                        isfolder, contentype, timestamp, timestamp)

    def _getContentMetaData(self, itemid, path, title, parentid, isroot, isfolder, contentype, created, modified):
        return {'Id':                   itemid,                                 # noqa
                'ObjectId':             itemid,                                 # noqa
                'Path':                 path,                                   # noqa
                'Name':                 title,                                  # noqa
                'Title':                title,                                  # noqa
                'ParentId':             parentid,                               # noqa
                'DateCreated':          created,                                # noqa
                'DateModified':         modified,                               # noqa
                'ContentType':          contentype,                             # noqa
                'MediaType':            g_ucpfolder if isfolder else '',        # noqa
                'Size':                 0,                                      # noqa
                'Link':                 '',                                     # noqa
                'Trashed':              False,                                  # noqa
                'IsRoot':               isroot,                                 # noqa
                'IsFolder':             isfolder,                               # noqa
                'IsDocument':           (not isfolder),                         # noqa
                'CanAddChild':          isfolder,                               # noqa
                'CanRename':            (not isroot),                           # noqa
                'IsReadOnly':           False,                                  # noqa
                'IsVersionable':        (not isfolder),                         # noqa
                'ConnectionMode':       1,                                      # noqa
                'IsHidden':             False,                                  # noqa
                'IsVolume':             False,                                  # noqa
                'IsRemote':             False,                                  # noqa
                'IsRemoveable':         False,                                  # noqa
                'IsFloppy':             False,                                  # noqa
                'IsCompactDisc':        False}                                  # noqa

    def _getUriFactory(self):
        if self._factory is None:
            self._factory = getUriFactory(self._ctx)
        return self._factory

    def _getNewIdentifier(self):
        if self.Provider.GenerateIds:
            identifier = self.DataBase.getNewIdentifier(self.Id)
        else:
            identifier = generateUuid()
        return identifier

    def _getExceptionMessage(self, code, *args):
        return getExceptionMessage(self._logger, code, g_extension, *args)
