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

from com.sun.star.logging.LogLevel import INFO
from com.sun.star.logging.LogLevel import SEVERE

from com.sun.star.ucb.ChangeAction import INSERT, UPDATE, MOVE, DELETE  # noqa
from com.sun.star.ucb.ContentProperties import TITLE, CONTENT, TRASHED  # noqa

from com.sun.star.uno import Exception as UnoException

from .database import DataBase

from .provider import Provider

from .runner.task import Task

from .unotool.resource import Resource

from .lib.users import Users

from .dbtool.helper import currentDateTimeInTZ
from .dbtool.helper import getDateTimeToString

from .unotool.helper import getConfiguration

from .dbinit import getDataBaseUrl

from .logger.helper import getLogger

from .configuration import g_basename
from .configuration import g_identifier
from .configuration import g_synclog

from time import sleep


class Synchronize(Task):
    def __init__(self, ctx, callback, logger):
        super().__init__(ctx, 'Synchronize', callback)
        self._ctx = ctx
        self._logger = logger
        self._cls = 'Replicator'
        self._users = Users()
        self._full = 2
        self._fullPull = False
        self._url = getDataBaseUrl(ctx)
        self._database = None
        self._logger = getLogger(ctx, g_synclog, g_basename)
        self._provider = Provider(ctx, self._logger)
        self._config = getConfiguration(ctx, g_identifier)
        self.total = 3
        self._resources = {1: Resource(10101),
                           2: Resource(10102),
                           4: Resource(10304),
                           5: Resource(10103),
                           6: Resource(10203)}
        self.steps = self.getSteps()

    def fullPull(self):
        return self._fullPull

    # --- Générateur principal ---
    def getSteps(self):
        yield (10201, (), self._init)

        policy = self._getPolicy()
        if policy == self._getSynchronizePolicy('NONE_IS_MASTER'):
            yield (10302, (), self._noop)
        elif self._provider.isOffLine():
            yield (10303, (), self._noop)
        else:
            reset = self._config.getByName('ResetSync')
            total = sum(1 for _ in self._getSyncSteps(policy, reset))
            yield (10202, (total,), self._setStepsCount, total)
            yield from self._getSyncSteps(policy, reset)

        yield self.getStepFinalize()

    def _getSyncSteps(self, policy, reset):
        full = reset == self._full
        share = self._getShareSetting()

        yield (10301, (), self._clearResetSetting, reset)

        for user in self._users.getUsers():
            end = currentDateTimeInTZ()
            yield (10401, (user.Name,), self._noop)
            if self._isNewUser(user) or reset:
                yield (10801, (user.Name,), self._execInitUser, user, full, share)
                yield (10804, (user.Name,), self._noop)
            elif policy == self._getSynchronizePolicy('SERVER_IS_MASTER'):
                yield (10701, (user.Name,), self._execPullUser, user)
                yield (10703, (user.Name,), self._noop)
                yield from self._getPushSteps(user, end)
            elif policy == self._getSynchronizePolicy('CLIENT_IS_MASTER'):
                yield from self._getPushSteps(user, end)
                yield (10701, (user.Name,), self._execPullUser, user)
                yield (10703, (user.Name,), self._noop)
            yield (10402, (user.Name,), self._noop)

    def _getPushSteps(self, user, end):
        db = self._database or DataBase(self._ctx, self._url)
        try:
            start = user.TimeStamp
            items = list(db.getPushItems(user.Id, start, end))
            if items:
                pushed_items = []
                yield (10501, (user.Name,), self._noop)
                for item in items:
                    yield (10501, (user.Name,), self._execPushItem, user, item, start, end, pushed_items)
                yield (10503, (user.Name, len(items)), self._execUpdatePushItems, user, pushed_items)
                yield (10504, (user.Name,), self._noop)
        finally:
            if self._database is None:
                db.dispose()

    # --- Étapes atomiques ---
    def _init(self):
        self._database = DataBase(self._ctx, self._url)

    def getStepFinalize(self):
        return (10304, (), self._finalize)

    def _finalize(self):
        if self._database:
            self._database.dispose()
            self._database = None

    def _noop(self):
        sleep(0.05)

    def _setStepsCount(self, total):
        self.total += total

    def _clearResetSetting(self, reset):
        if reset:
            config = getConfiguration(self._ctx, g_identifier, True)
            config.replaceByName('ResetSync', 0)
            if config.hasPendingChanges():
                config.commitChanges()

    def _execInitUser(self, user, full, share):
        self._checkNewIdentifier(user)
        count, download, pages, count2, download2, pages2, token = self._provider.firstPull(user, full)
        if share:
            self._log(INFO, 10802, user.Name, count, download, pages)
        self._log(INFO, 10803, user.Name, count2, download2, pages2, token)
        self._provider.initUser(user, token)
        user.TimeStamp = currentDateTimeInTZ()
        user.releaseLock()
        self._fullPull = True

    def _execPullUser(self, user):
        self._checkNewIdentifier(user)
        count, download, pages, token = self._provider.pullUser(user)
        self._log(INFO, 10702, user.Name, count, download, pages, token)
        if token:
            user.Token = token

    def _execPushItem(self, user, item, start, end, pushed_items):
        metadata = self._database.getMetaData(user, item.get('Id'))
        pushed = self._pushItem(user, item, metadata, start, end)
        if pushed is None:
            modified = getDateTimeToString(metadata.get('DateModified'))
            self._log(SEVERE, 10502, metadata.get('Title'), modified, metadata.get('Id'))
            raise UnoException(self.resolveString(10502, metadata.get('Title'), modified, metadata.get('Id')))
        pushed_items.append(pushed)

    def _execUpdatePushItems(self, user, pushed_items):
        timestamp = self._database.updatePushItems(user.Id, pushed_items)
        if timestamp is not None:
            user.TimeStamp = timestamp

    # --- Méthodes métier ---
    def _checkNewIdentifier(self, user):
        if not self._provider.GenerateIds:
            user.CanAddChild = True
            return
        if self._provider.isOffLine():
            user.CanAddChild = self._database.countIdentifier(user.Id) > 0
            return
        count = self._database.countIdentifier(user.Id)
        if count < min(self._provider.IdentifierRange):
            total, msg = self._provider.pullNewIdentifiers(user)
            if total:
                self._log(INFO, 10704, user.Name, count, total)
            else:
                self._log(INFO, 10705, user.Name, msg)
        user.CanAddChild = True

    def _pushItem(self, user, item, metadata, start, end):
        itemid = item.get('Id')
        newid = None
        timestamp = item.get('TimeStamp')
        action = item.get('ChangeAction')
        chunk, retry, delay = self._getUploadSetting()
        if action & INSERT:
            created = getDateTimeToString(metadata.get('DateCreated'))
            if metadata.get('IsFolder'):
                newid = self._provider.createFolder(user, itemid, metadata)
                self._log(INFO, 10601, metadata.get('Title'), created)
            elif metadata.get('IsDocument'):
                newid, args = self._provider.uploadFile(10604, user, itemid, metadata, created, chunk, retry, delay, True)
                self._log(INFO if newid else SEVERE, *args)
        elif action & UPDATE:
            for prop in self._database.getPushProperties(user.Id, itemid, start, end):
                properties = prop.get('Properties')
                modified = getDateTimeToString(metadata.get('DateModified'))
                if properties & TITLE:
                    newid = self._provider.updateName(user.Request, itemid, metadata)
                    self._log(INFO, 10602, metadata.get('Title'), modified)
                elif properties & CONTENT:
                    newid, args = self._provider.uploadFile(10604, user, itemid, metadata, modified, chunk, retry, delay, False)
                    self._log(INFO if newid else SEVERE, *args)
                elif properties & TRASHED:
                    newid = self._provider.updateTrashed(user.Request, itemid, metadata)
                    self._log(INFO, 10603, metadata.get('Title'), modified)
        elif action & MOVE:
            self._database.getItemParentIds(itemid, metadata, start, end)
            newid = self._provider.updateParents(user.Request, itemid, metadata)
        elif action & DELETE:
            newid = self._provider.updateTrashed(user.Request, itemid, metadata)
            self._log(INFO, 10603, metadata.get('Title'), timestamp)
        return newid

    def _log(self, level, resource, *args):
        msg = self.resolveString(resource, *args)
        self._logger.logp(level, self.getClass(resource), self.getMethod(resource), msg)

    def _isNewUser(self, user):
        return len(user.Token) == 0

    def _getPolicy(self):
        policy = self._config.getByName('SynchronizePolicy')
        return self._getSynchronizePolicy(policy)

    def _getSynchronizePolicy(self, policy):
        # FIXME: OpenOffice need uno.getConstantByName() vs uno.Enum()
        try:
            return uno.getConstantByName('com.sun.star.ucb.SynchronizePolicy.%s' % policy)
        # FIXME: LibreOffice raise exception on uno.getConstantByName() on Enum...
        except Exception:
            return uno.Enum('com.sun.star.ucb.SynchronizePolicy', policy)

    def _getUploadSetting(self):
        node = self._config.getByName('Upload')
        return node.getByName('Chunk'), node.getByName('Retry'), node.getByName('Delay')

    def _getShareSetting(self):
        return self._config.getByName('SharedDocuments')
