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
from com.sun.star.task import XAsyncJob

from .listener import TerminateListener

from .helper import getDesktop
from .helper import getJobArguments
from .helper import notifyDispatch

import uuid
import traceback


class JobAsync(unohelper.Base,
               XServiceInfo,
               XAsyncJob):
    _implementation = ''
    _services = ()

    def __init__(self, ctx):
        self._ctx = ctx

    @classmethod
    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        # Initializes a clean state only for the direct child classes (SetupJob, ControllerJob, etc.)
        # This ensures that the final subclass (the UNO services: Setup, Controller...) shares the exact same state!
        if JobAsync in cls.__bases__:
            cls._managers = {}
            cls._observers = []
            cls._arguments = {}
            cls._listener = None
            cls._ctx = None

    # XAsyncJob
    def executeAsync(self, arguments, listener):
        try:
            kwargs = getJobArguments(arguments)
            key = self._getManagerKey(kwargs)
            if key is not None:
                if key in self._managers:
                    self._managers[key].wakeUp()
                    notifyDispatch(self, kwargs.get('dispatch'))
                else:
                    manager = self._createManager(self._ctx, **kwargs)
                    if manager is not None:
                        self._managers[key] = manager
                        self._addTerminateListener(self._ctx)
        except Exception:
            print("%s.executeAsync() ERROR: %s" % (self.__class__.__name__, traceback.format_exc()))
        finally:
            if listener is not None:
                listener.jobFinished(self, None)
        return None

    # XServiceInfo
    def supportsService(self, service):
        return service in self._services

    def getImplementationName(self):
        return self._implementation

    def getSupportedServiceNames(self):
        return self._services

    @classmethod
    def getManager(cls, key='default'):
        return cls._managers.get(key)

    @classmethod
    def removeManager(cls, key='default'):
        cls._managers.pop(key, None)
        if not cls._managers:
            cls._removeTerminateListener()

    @classmethod
    def terminate(cls, desktop):
        for manager in list(cls._managers.values()):
            manager.terminate(desktop)

    @classmethod
    def addObserver(cls, callback):
        if callback not in cls._observers:
            cls._observers.append(callback)

    @classmethod
    def removeObserver(cls, callback):
        if callback in cls._observers:
            cls._observers.remove(callback)

    @classmethod
    def notifyObservers(cls, *args, **kwargs):
        for observer in list(cls._observers):
            observer(*args, **kwargs)

    @classmethod
    def registerArguments(cls, args) -> str:
        token = str(uuid.uuid4())
        cls._arguments[token] = args
        return token

    @classmethod
    def popArguments(cls, token: str):
        return cls._arguments.pop(token, None)

    @classmethod
    def _addTerminateListener(cls, ctx):
        if cls._listener is None:
            cls._ctx = ctx
            cls._listener = TerminateListener(cls)
            getDesktop(ctx).addTerminateListener(cls._listener)

    @classmethod
    def _removeTerminateListener(cls):
        if cls._listener is not None:
            getDesktop(cls._ctx).removeTerminateListener(cls._listener)
            cls._listener = None
            cls._ctx = None

    # Private methods that must be implemented
    def _createManager(self, ctx, **kwargs):
        raise NotImplementedError

    def _getManagerKey(self, _kwargs):
        return 'default'
