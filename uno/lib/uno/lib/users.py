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

from threading import Lock


class Users:
    _users = {}
    _lock = Lock()

    def hasUser(self, name):
        with Users._lock:
            return name in Users._users

    def getUser(self, name):
        with Users._lock:
            return Users._users.get(name)

    def addUser(self, user):
        with Users._lock:
            Users._users[user.Name] = user
            return user

    def removeUser(self, name):
        with Users._lock:
            user = Users._users.pop(name, None)
        if user is not None:
            user.dispose()

    def getUsers(self):
        with Users._lock:
            return list(Users._users.values())

    def hasSession(self):
        with Users._lock:
            return any(user.hasSession() for user in Users._users.values())

    def __len__(self):
        with Users._lock:
            return len(Users._users)

    def dispose(self):
        with Users._lock:
            users = list(Users._users.values())
            Users._users.clear()
        for user in users:
            user.dispose()
