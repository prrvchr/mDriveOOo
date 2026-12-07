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

from com.sun.star.ucb.ChangeAction import INSERT, UPDATE, MOVE, DELETE  # noqa
from com.sun.star.ucb.ContentProperties import TITLE, CONTENT, TRASHED  # noqa

from com.sun.star.uno import Exception as UnoException

from .database import DataBase

from .provider import Provider

from .runner.task import Task

from .lib.users import Users

from .dbtool.helper import currentDateTimeInTZ
from .dbtool.helper import getDateTimeToString

from .unotool.helper import getConfiguration

from .dbinit import getDataBaseUrl

from .logger.helper import getLogger

from .configuration import g_basename
from .configuration import g_defaultlog
from .configuration import g_identifier

import traceback


class Synchronize(Task):
    def __init__(self, ctx, callback):
        try:
            super().__init__(ctx, 'Replicator', callback)
            self._ctx = ctx
            self._users = Users()
            self._full = 2
            self._fullPull = False
            self._url = getDataBaseUrl(ctx)
            self._database = None
            self._provider = Provider(ctx, getLogger(ctx, g_defaultlog, g_basename))
            self._config = getConfiguration(ctx, g_identifier)
            self.total = 2
            self.steps = self.getSteps()
        except Exception:
            print("Synchronize.__init__() ERROR: %s" % traceback.format_exc())

    def fullPull(self):
        return self._fullPull

    # --- Générateur principal ---
    def getSteps(self):
        yield (10101, (), self._init)

        policy = self._getPolicy()
        if policy == self._getSynchronizePolicy('NONE_IS_MASTER'):
            yield (10122, (), self._noop)
        elif self._provider.isOffLine():
            yield (10123, (), self._noop)
        else:
            reset = self._config.getByName('ResetSync')
            total = sum(1 for _ in self._getSyncSteps(policy, reset))
            yield (10102, (total, ), self._setStepsCount, total)
            yield from self._getSyncSteps(policy, reset, consume_reset=True)

        yield (10124, (), self._finalize)

    def _getSyncSteps(self, policy, reset, consume_reset=False):
        full = reset == self._full
        share = self._getShareSetting()

        if consume_reset and reset:
            yield (10121, (), self._clearResetSetting)

        for user in self._users.getUsers():
            end = currentDateTimeInTZ()
            if self._isNewUser(user) or reset:
                yield (10131, (user.Name,), self._execInitUser, user, full, share)
            elif policy == self._getSynchronizePolicy('SERVER_IS_MASTER'):
                yield (10131, (user.Name,), self._execPullUser, user)
                yield from self._getPushSteps(user, end)
            elif policy == self._getSynchronizePolicy('CLIENT_IS_MASTER'):
                yield from self._getPushSteps(user, end)
                yield (10131, (user.Name,), self._execPullUser, user)

    def _getPushSteps(self, user, end):
        # En phase de comptage (_database is None), on ouvre temporairement la base en lecture
        db = self._database or DataBase(self._ctx, self._url)
        try:
            start = user.TimeStamp
            items = list(db.getPushItems(user.Id, start, end))
            if items:
                pushed_items = []
                for item in items:
                    yield (10301, (user.Name,), self._execPushItem, user, item, start, end, pushed_items)
                yield (10303, (user.Name, len(items)), self._execUpdatePushItems, user, pushed_items)
        finally:
            if self._database is None:
                db.dispose()

    # --- Étapes atomiques ---
    def _init(self):
        self._database = DataBase(self._ctx, self._url)

    def _finalize(self):
        if self._database:
            self._database.dispose()
            self._database = None

    def _noop(self):
        pass

    def _setStepsCount(self, total):
        self.total += total

    def _clearResetSetting(self):
        config = getConfiguration(self._ctx, g_identifier, True)
        config.replaceByName('ResetSync', 0)
        if config.hasPendingChanges():
            config.commitChanges()

    def _execInitUser(self, user, full, _share):
        self._checkNewIdentifier(user)
        _count, _download, _pages, _count2, _download2, _pages2, token = self._provider.firstPull(user, full)
        self._provider.initUser(user, token)
        user.TimeStamp = currentDateTimeInTZ()
        user.releaseLock()
        self._fullPull = True

    def _execPullUser(self, user):
        self._checkNewIdentifier(user)
        _count, _download, _pages, token = self._provider.pullUser(user)
        if token:
            user.Token = token

    def _execPushItem(self, user, item, start, end, pushed_items):
        metadata = self._database.getMetaData(user, item.get('Id'))
        pushed = self._pushItem(user, item, metadata, start, end)
        if pushed is None:
            modified = getDateTimeToString(metadata.get('DateModified'))
            raise UnoException(f"Push failed for {metadata.get('Title')} ({modified})")
        pushed_items.append(pushed)

    def _execUpdatePushItems(self, user, pushed_items):
        timestamp = self._database.updatePushItems(user.Id, pushed_items)
        if timestamp is not None:
            user.TimeStamp = timestamp

    # --- Méthodes métier conservées de replicator1.py ---
    def _checkNewIdentifier(self, user):
        if not self._provider.GenerateIds:
            user.CanAddChild = True
            return
        if self._provider.isOffLine():
            user.CanAddChild = self._database.countIdentifier(user.Id) > 0
            return
        count = self._database.countIdentifier(user.Id)
        if count < min(self._provider.IdentifierRange):
            self._provider.pullNewIdentifiers(user)
        user.CanAddChild = True

    def _pushItem(self, user, item, metadata, start, end):
        itemid = item.get('Id')
        newid = None
        _timestamp = item.get('TimeStamp')
        action = item.get('ChangeAction')
        chunk, retry, delay = self._getUploadSetting()
        if action & INSERT:
            created = getDateTimeToString(metadata.get('DateCreated'))
            if metadata.get('IsFolder'):
                newid = self._provider.createFolder(user, itemid, metadata)
            elif metadata.get('IsDocument'):
                newid, _args = self._provider.uploadFile(10314, user, itemid, metadata, created, chunk, retry, delay, True)
        elif action & UPDATE:
            for prop in self._database.getPushProperties(user.Id, itemid, start, end):
                properties = prop.get('Properties')
                modified = getDateTimeToString(metadata.get('DateModified'))
                if properties & TITLE:
                    newid = self._provider.updateName(user.Request, itemid, metadata)
                elif properties & CONTENT:
                    newid, _args = self._provider.uploadFile(10314, user, itemid, metadata, modified, chunk, retry, delay, False)
                elif properties & TRASHED:
                    newid = self._provider.updateTrashed(user.Request, itemid, metadata)
        elif action & MOVE:
            self._database.getItemParentIds(itemid, metadata, start, end)
            newid = self._provider.updateParents(user.Request, itemid, metadata)
        elif action & DELETE:
            newid = self._provider.updateTrashed(user.Request, itemid, metadata)
        return newid

    def _isNewUser(self, user):
        return len(user.Token) == 0

    def _getPolicy(self):
        policy = self._config.getByName('SynchronizePolicy')
        return self._getSynchronizePolicy(policy)

    def _getSynchronizePolicy(self, policy):
        try:
            return uno.getConstantByName('com.sun.star.ucb.SynchronizePolicy.%s' % policy)
        except Exception:
            return uno.Enum('com.sun.star.ucb.SynchronizePolicy', policy)

    def _getUploadSetting(self):
        config = self._config.getByHierarchicalName('Settings/Upload')
        return config.getByName('Chunk'), config.getByName('Retry'), config.getByName('Delay')

    def _getShareSetting(self):
        return self._config.getByName('SharedDocuments')
