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

from com.sun.star.frame import TerminationVetoException

from com.sun.star.util import CloseVetoException

from .setupmodel import SetupModel

from .setupview import SetupView

from .setuphandler import CloseListener
from .setuphandler import WindowHandler

from ..setupcheck import SetupCheck

from ...config.configuration import State

from ...runner.cancel import Cancel

from ...unotool.callback import CallBack

from ...unotool.jobmanager import JobManager

from ...unotool.transferable import Factory as Transferable

from ...unotool.helper import getCallBack
from ...unotool.helper import getSystemClipboard
from ...unotool.helper import notifyDispatch


class SetupManager(JobManager):
    def __init__(self, ctx, job, /, database=None, java=(), agent=(), python=False, extensions=None, *, dispatch=None, mode=None, parent=None, state=None):  # noqa
        super().__init__(ctx)
        self._job = job
        self._dispatch = dispatch
        self._cancel = Cancel()
        self._running = True
        self._step = 0
        self._steps = None
        self._reported = False
        self._model = SetupModel(ctx, database, java, agent, python, extensions, mode)
        self._state = self._model.getDefaultState()
        self._listener = CloseListener(self)
        self._view = SetupView(ctx, parent, WindowHandler(self), self._listener, *self._model.getViewData())
        if state:
            self.notify(state)
        else:
            database = self._model.getDataBasePath()
            self._check = SetupCheck(self._ctx, self.notify, database=database, java=java, agent=agent, python=python, extensions=extensions)
            self._check.start()

    def notify(self, state):
        self._running = False
        self._state = state
        self._steps = self._buildSteps()
        self._view.enableButtons(True)

    def isRunnable(self):
        return self._view.execute()

    def dispose(self):
        self._view.dispose()

    def _buildSteps(self) -> list:
        steps = []
        if self._model.hasExtension() and not self._state.extension:
            steps.append(self._checkExtension)
        if self._model.hasJava() and not self._state.java:
            steps.append(self._checkJava)
        if self._model.hasDataBase() and self._state.extension and self._state.java:
            steps.append(self._checkDataBase)
        if self._model.hasPython():
            steps.append(self._checkPython)
        return steps

    def next(self):
        self._step += 1
        if self._running:
            return

        if self._steps:
            step = self._steps.pop(0)
            step()
            return

        if self._state.runnable or not self._steps:
            if not self._reported:
                self._setReport()
                self._reported = True
            else:
                self._running = True
                self._model.deregisterJob()
                self._running = False
                self._close()

# ManagerJob methods
    def wakeUp(self):
        self._view.toFront()

    def terminate(self, desktop):
        self._shutDown()
        if self._running:
            self._desktop = desktop
            raise TerminationVetoException("Replication in progress", self._job)
        self._close()

# XCloseListener
    def queryClosing(self, _source, _ownership):
        self._cancel.set(disposed=True)
        if self._running:
            raise CloseVetoException()
        self._dispose()

    def notifyClosing(self, source):
        source.removeCloseListener(self._listener)
        self._view.dispose()
        if self._desktop:
            desktop = self._desktop
            self._desktop = None
            getCallBack(self._ctx).addCallback(CallBack(desktop.terminate), None)

    def copy(self):
        transferable = Transferable(self._ctx).getByString(self._view.getTraceBack())
        getSystemClipboard(self._ctx).setContents(transferable, None)

    def cancel(self):
        self._cancel.set(disposed=True)
        if not self._running:
            self._close()

    def setMaxProgress(self, value):
        self._view.setMaxProgress(value)

    def setProgress(self, text, progress):
        self._view.setProgress(text, progress)

    def _close(self):
        if self._view.isModal():
            self._dispose()
        self._view.close(self._state.runnable)

    def _dispose(self):
        self._view.enableButtons(False)
        self._model.savePosSize(self._view.getWindowPosSize())
        if self._dispatch and self._state:
            state = self._state.toTuple()
            notifyDispatch(self._job, self._dispatch, result=state)
        if self._job:
            self._job.notifyObservers(self._state)
            self._job.removeManager()

    def notifyCheck(self, success, error):
        self._running = False
        if self._cancel.isSet():
            return self._close()
        if error:
            return self._setError(error)
        self._setResult(success)

    def _checkExtension(self):
        self._running = True
        self._model.setCheckExtension(self.notifyCheck, self._state)
        self._setHeader()
        self._model.startCheck(self._cancel, self._view.getIndicator())

    def _checkJava(self):
        self._running = True
        self._model.setCheckJava(self.notifyCheck, self._state)
        self._setHeader()
        self._model.startCheck(self._cancel, self._view.getIndicator())

    def _checkDataBase(self):
        self._running = True
        self._model.setCheckDataBase(self.notifyCheck, self._state)
        self._setHeader()
        self._model.startCheck(self._cancel, self._view.getIndicator())

    def _checkPython(self):
        self._running = True
        self._model.setCheckPython(self.notifyPython, self._state)
        self._setHeader()
        self._model.startCheck(self._cancel, self._view.getIndicator())

    def notifyPython(self, _success, checked, internet, error):
        self._running = False
        if self._cancel.isSet():
            return self._close()
        if error:
            return self._setError(error)
        self._model.setPythonData()
        if not checked and internet:
            self._steps.insert(0, self._installPackages)
        elif self._state.pcode == 3:
            self._steps.insert(0, self._checkConflict)
        self._setResult(checked)

    def _installPackages(self):
        self._running = True
        self._model.setCheckPypi(self.notifyPypi, self._state)
        self._setHeader()
        self._model.startCheck(self._cancel, self._view.getIndicator())

    def notifyPypi(self, success, error):
        self._running = False
        if success:
            State.restart = True
        if self._cancel.isSet():
            return self._close()
        if error:
            return self._setError(error)
        if self._state.pcode == 3:
            self._steps.insert(0, self._checkConflict)
        self._setResult(success)

    def _checkConflict(self):
        self._running = True
        self._model.setCheckConflict(self.notifyCheck, self._state)
        self._setHeader()
        self._model.startCheck(self._cancel, self._view.getIndicator())

    def _setHeader(self):
        if not self._cancel.isSet():
            self._view.setHeader(self._model.getHeader())

    def _setResult(self, success):
        if not self._cancel.isSet():
            self._view.setResult(*self._model.getResult(success))

    def _setError(self, error):
        if not self._cancel.isSet():
            self._view.setError(self._model.getError(error.cause), error.trace)

    def _setReport(self):
        if not self._cancel.isSet():
            success, *result = self._model.getReport()
            self._view.setResult(*result)
            if success:
                self._step = 7
