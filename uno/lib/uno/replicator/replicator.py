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

from .dialog.replicatormanager import ReplicatorManager

from ..unotool.helper import getJobArguments

import traceback


class Replicator(unohelper.Base,
                 XServiceInfo,
                 XAsyncJob):
    def __init__(self, ctx):
        self._ctx = ctx

    _manager = None

    def resetManager(self):
        Replicator._manager = None

    # XAsyncJob
    def executeAsync(self, arguments, listener):
        try:
            print("Replicator.executeAsync() 1")
            kwargs = getJobArguments(arguments)
            if Replicator._manager:
                print("Replicator.executeAsync() 2")
                Replicator._manager.wakeUp(**kwargs)
            else:
                print("Replicator.executeAsync() 3")
                Replicator._manager = ReplicatorManager(self._ctx, self, **kwargs)
        except Exception:
            # FIXME: It is essential to notify LibreOffice of
            # FIXME: the Job's completion so as not to block its loading.
            print("ReplicatorManager.executeAsync() ERROR: %s" % traceback.format_exc())
        finally:
            if listener is not None:
                listener.jobFinished(self, None)
        return None

    # XServiceInfo
    def supportsService(self, service):
        return service in self.getSupportedServiceNames()

    def getImplementationName(self):
        raise NotImplementedError

    def getSupportedServiceNames(self):
        raise NotImplementedError
