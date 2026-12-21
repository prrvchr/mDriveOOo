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

from com.sun.star.logging.LogLevel import INFO

from com.sun.star.frame import TerminationVetoException

from com.sun.star.util import CloseVetoException

from .replicatormodel import ReplicatorModel

from .replicatorview import ReplicatorView

from .replicatorhandler import CloseListener

from .replicatorhandler import ReplicatorHandler

from .replicatorhandler import TerminateListener

from ...lib.users import Users

from ...logger.logwrapper import LogWrapper

from ...logger.loggerpool import LoggerPool

from ...runner.cancel import Cancel

from ...runner.runner import Runner

from ...synchronize import Synchronize

from ...unotool.callback import CallBack

from ...logger.helper import showLogger

from ...unotool.helper import getCallBack
from ...unotool.helper import getDesktop
from ...unotool.helper import getWindowPosSize

from ...configuration import g_synclog

from threading import Timer
import traceback


class ReplicatorManager():
    def __init__(self, ctx, job, dispatch=None, **_kwargs):
            self._ctx = ctx
            self._job = job
            self._dispatch = dispatch
            self._model = ReplicatorModel(ctx)
            self._owner = False
            self._running = False
            self._pending = False
            self._cancel = Cancel()
            self._timer = None
            self._indicator = None
            self._closelistener = CloseListener(ctx, self)
            self._terminatelistener = TerminateListener(ctx, self)
            self._view = ReplicatorView(ctx, ReplicatorHandler(ctx, self), self._closelistener, *self._model.getViewData())
            self._logger = LogWrapper(ctx, g_synclog, 'Replicator')
            getDesktop(ctx).addTerminateListener(self._terminatelistener)
            self._callback = CallBack(self._startReplicator)
            self._asyncCall = getCallBack(ctx)
            self._logger.logr(INFO, 10101)
            self._startReplicator()

    def wakeUp(self):
        if self._cancel.isSet():
            return
        self._view.toFront()
        if self._running:
            # A replication is already running, we are requesting
            # an immediate follow-on process upon its completion.
            self._pending = True
        else:
            # Waiting on the timer: cancel it and start immediately
            self._cancelTimer()
            self._call()

# XCloseListener
    def queryClosing(self, _source, _ownership):
        self._shutDown()
        if self._running:
            raise CloseVetoException("Replication in progress", self._job)
        self._dispose()

    def notifyClosing(self, source):
        source.removeCloseListener(self._closelistener)
        desktop = getDesktop(self._ctx)
        desktop.removeTerminateListener(self._terminatelistener)
        self._view.dispose()
        if self._owner:
            self._asyncCall.addCallback(CallBack(desktop.terminate), None)

# XTerminateListener
    def queryTermination(self, _source):
        self._shutDown()
        if self._running:
            self._owner = True
            raise TerminationVetoException("Replication in progress", self._job)
        self._close()

    def viewLog(self):
        logger = LoggerPool(self._ctx).getNamedLogger(g_synclog)
        showLogger(self._ctx, Name=g_synclog, Logger=logger)

    def closeReplicator(self):
        self._shutDown()
        if not self._running:
            self._close()

    def onReplicatorEnd(self, success=True, _error=None):
        self._running = False
        if self._indicator:
            self._view.resetIndicator(self._indicator)
            self._indicator = None
        if self._cancel.isSet():
            self._close()
        else:
            self._view.setLabelState(self._model.getLabelState(0))
            if not success:
                # Force window to front on error even if CheckBox1 is unchecked
                self._view.getWindow().toFront()
            if self._pending:
                self._pending = False
                self._call()
            elif Users().hasSession():
                self._timer = Timer(self._model.getTimeout(), self._call)
                self._timer.daemon = True
                self._timer.start()
            else:
                self.closeReplicator()

    def _startReplicator(self):
        if self._running or self._cancel.isSet():
            return
        if not Users().hasSession():
            self.closeReplicator()
            return
        self._running = True
        self._cancelTimer()
        self._view.setLabelState(self._model.getLabelState(1))
        self._indicator = self._view.getIndicator()
        task = Synchronize(self._ctx, self.onReplicatorEnd, self._logger)
        runner = Runner(self._ctx, task, self._cancel, self._indicator, self._logger)
        runner.start()

    def _close(self):
        self._view.close()

    def _shutDown(self):
        if self._cancel.isSet():
            return
        self._cancel.set()
        self._view.enableButtons(False)
        self._view.setLabelState(self._model.getLabelState(2))
        self._cancelTimer()

    def _dispose(self):
        self._logger.logr(INFO, 10201)
        self._model.savePosSize(getWindowPosSize(self._view.getWindow()))
        self._model.saveSetting(self._view.getViewData())
        if self._job:
            self._job.removeManager()
            self._job = None

    def _cancelTimer(self):
        if self._timer:
            self._timer.cancel()
            self._timer = None

    def _call(self):
        self._asyncCall.addCallback(self._callback, None)
