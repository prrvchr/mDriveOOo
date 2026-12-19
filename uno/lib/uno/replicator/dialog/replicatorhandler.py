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

from com.sun.star.awt import XContainerWindowEventHandler

from com.sun.star.frame import XTerminateListener2

from com.sun.star.util import XCloseListener

from ...logger.decorator import log_exception


class ReplicatorHandler(unohelper.Base,
                        XContainerWindowEventHandler):
    def __init__(self, ctx, manager):
        self._ctx = ctx
        self._manager = manager

    # XContainerWindowEventHandler
    @log_exception(10101, basename='Replicator', default=False)
    def callHandlerMethod(self, _dialog, _event, method):
        handled = False
        if method == 'ViewLog':
            self._manager.viewLog()
            handled = True
        elif method == 'CloseReplicator':
            self._manager.closeReplicator()
            handled = True
        return handled

    def getSupportedMethodNames(self):
        return ('ViewLog',
                'CloseReplicator')


class CloseListener(unohelper.Base,
                    XCloseListener):
    def __init__(self, ctx, manager):
        self._ctx = ctx
        self._manager = manager

    # XCloseListener
    @log_exception(20101, basename='Replicator')
    def queryClosing(self, event, ownership):
        self._manager.queryClosing(event.Source, ownership)

    @log_exception(20201, basename='Replicator')
    def notifyClosing(self, event):
        self._manager.notifyClosing(event.Source)

    def disposing(self, _event):
        self._manager = None


class TerminateListener(unohelper.Base,
                        XTerminateListener2):
    def __init__(self, ctx, manager):
        self._ctx = ctx
        self._manager = manager

    # XTerminateListener2
    def cancelTermination(self, _event):
        pass

    @log_exception(30101, basename='Replicator')
    def queryTermination(self, event):
        self._manager.queryTermination(event.Source)

    def notifyTermination(self, _event):
        pass

    def disposing(self, _event):
        self._manager = None
