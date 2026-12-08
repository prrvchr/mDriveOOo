#!
# -*- coding: utf-8 -*-

"""
╔════════════════════════════════════════════════════════════════════════════════════╗
║                                                                                    ║
║   Copyright (c) 2020-25 https://github.io                                  ║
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

from com.sun.star.uno import Exception as UnoException

from .database import DataBase

from .provider import Provider

from .runner.task import Task

from .unotool.resource import Resource

from .lib.users import Users

from time import sleep


class Synchronize(Task):
    def __init__(self, ctx, callback):
        super().__init__(ctx, 'Replicator', callback)
        self._users = Users()
        self._database = None
        self._provider = None
        self.total = 3

        self.stats_card = {'users': 0, 'pages': 0, 'count': 0}
        self.stats_group = {'users': 0, 'pages': 0, 'count': 0}
        self._resources = {1: Resource(10101),
                           2: Resource(10102),
                           4: Resource(10204),
                           5: Resource(10103),
                           6: Resource(10206)}
        self.steps = self.getSteps(ctx)

    def getSteps(self, ctx):
        size = len(self._users)
        yield (10201, (size,), self._init)

        # Cas 1 : Aucune session utilisateur connectée
        if not self._hasConnectedUser():
            yield (10203, (), self._noop)
            yield self.getStepFinalize()
            return

        # Cas 2 : Pré-calcul du nombre d'étapes SANS consommer le générateur
        count = self._countJobSteps(ctx)
        yield (10202, (count,), self._setStepsCount, count)
        yield from self._getJobSteps()
        yield self.getStepFinalize()

    def _hasConnectedUser(self):
        for user in self._users.getUsers():
            if user.hasSession():
                return True
        return False

    def _countJobSteps(self, ctx):
        if self._database is None:
            self._database = DataBase(ctx)
        if self._provider is None:
            self._provider = Provider(ctx, self._database)

        # Phase 1 : 1 init (10301) + 1 parse (10301) + 1 résumé (10307) = 3
        total = 3
        for user in self._users.getUsers():
            if user.isOffLine():
                total += 1  # 10302
            else:
                books = len(list(user.getBooks()))
                total += max(1, books) + 1  # 10303 (par book ou 1) + 10304

        # Phase 2 : si supportGroup()
        if self._provider.supportGroup():
            # 1 init (10401) + 1 résumé (10407) = 2
            total += 2
            for user in self._users.getUsers():
                if user.isOffLine():
                    total += 1  # 10402
                else:
                    books = len(list(user.getBooks()))
                    total += (books * 2) if books > 0 else 1  # (10403 + 10404) par book ou 1

        return total

    def _getJobSteps(self):
        # --- PHASE 1 : SYNCHRONISATION DES CARTES ---
        yield (10301, (), self._noop)
        for user in self._users.getUsers():
            if user.isOffLine():
                yield (10302, (user.Name,), self._noop)
                continue

            books = list(user.getBooks())
            if not books:
                yield (10303, (user.Name,), self._startUserCard)
            else:
                for i, book in enumerate(books):
                    inc_user = (i == 0)
                    if book.isNew():
                        yield (10303, (user.Name,), self._execFirstPull, user, book, inc_user)
                    else:
                        yield (10303, (user.Name,), self._execPull, user, book, inc_user)

            yield (10304, (user.Name,), self._noop)

        yield (10301, (), self._execParseCard)
        # Évalué uniquement après l'exécution de toute la Phase 1
        yield (
            10307,
            (self.stats_card['users'], self.stats_card['pages'], self.stats_card['count']),
            self._noop
        )

        # --- PHASE 2 : SYNCHRONISATION DES GROUPES ---
        if self._provider.supportGroup():
            yield (10401, (), self._noop)
            for user in self._users.getUsers():
                if user.isOffLine():
                    yield (10402, (user.Name,), self._noop)
                    continue

                books = list(user.getBooks())
                if not books:
                    yield (10403, (user.Name,), self._startUserGroup)
                else:
                    for i, book in enumerate(books):
                        inc_user = (i == 0)
                        yield (10403, (user.Name,), self._execSyncGroup, user, book, inc_user)
                        yield (10404, (user.Name,), self._execDbSyncGroup, user)

            # Évalué uniquement après l'exécution de toute la Phase 2
            yield (
                10407,
                (self.stats_group['users'], self.stats_group['pages'], self.stats_group['count']),
                self._noop
            )

    # --- MÉTHODES D'EXÉCUTION DES ÉTAPES ---

    def _init(self):
        pass

    def _noop(self):
        sleep(0.05)

    def _setStepsCount(self, total):
        self.total += total

    def _startUserCard(self):
        self.stats_card['users'] += 1

    def _startUserGroup(self):
        self.stats_group['users'] += 1

    def _execFirstPull(self, user, book, inc_user):
        if inc_user:
            self.stats_card['users'] += 1
        p, c, args = self._provider.firstPullCard(
            self._database, user, book, self.stats_card['pages'], self.stats_card['count']
        )
        if args:
            raise UnoException(f'Erreur FirstPull : {args}')
        self.stats_card['pages'] = p
        self.stats_card['count'] = c
        book.resetNew()

    def _execPull(self, user, book, inc_user):
        if inc_user:
            self.stats_card['users'] += 1
        p, c, args = self._provider.pullCard(
            self._database, user, book, self.stats_card['pages'], self.stats_card['count']
        )
        if args:
            raise UnoException(f'Erreur Pull : {args}')
        self.stats_card['pages'] = p
        self.stats_card['count'] = c
        book.resetNew()

    def _execParseCard(self):
        if self.stats_card['count'] > 0:
            self._provider.parseCard(self._database)

    def _execSyncGroup(self, user, book, inc_user):
        if inc_user:
            self.stats_group['users'] += 1
        p, c, args = self._provider.syncGroups(
            self._database, user, book, self.stats_group['pages'], self.stats_group['count']
        )
        if args:
            raise UnoException(f'Erreur SyncGroup : {args}')
        self.stats_group['pages'] = p
        self.stats_group['count'] = c

    def _execDbSyncGroup(self, user):
        self._database.syncGroups(user)

    def getStepFinalize(self):
        return (10204, (), self._finalize)

    def _finalize(self):
        if self._database:
            self._database.dispose()
        self._database = None
