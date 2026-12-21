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

from .editormodel import EditorModel

from .editorview import EditorView

from .editorhandler import CloseListener
from .editorhandler import WindowHandler

from ...unotool.jobmanager import JobManager

from ...unotool.helper import notifyDispatch


class EditorManager(JobManager):
    def __init__(self, ctx, job, /, url=None, parent=None, arguments=None, callback=None, dispatch=None):  # noqa
        super().__init__(ctx)
        self._job = job
        self._dispatch = dispatch
        self._callback = callback
        self._model = EditorModel(ctx, url, arguments)
        self._listener = CloseListener(self)
        self._view = EditorView(ctx, parent, WindowHandler(self), self._listener, *self._model.getViewData())
        self._view.setTextContent(*self._model.getFileContent())

# ManagerJob methods
    def wakeUp(self):
        self._view.toFront()

    def terminate(self, _desktop):
        self._close()

# XCloseListener
    def queryClosing(self, _source, _ownership):
        self._dispose()

    def notifyClosing(self, source):
        source.removeCloseListener(self._listener)
        self._view.dispose()

    def textChanged(self):
        msg, enabled = self._model.getMessage(self._view.getTextContent())
        self._view.setMessage(msg)
        self._view.enableSave(enabled)

    def cancel(self):
        self._close()

    def save(self):
        text = self._view.getTextContent()
        valid, msg, start, end = self._model.validate(text)
        if not valid:
            self._view.setMessage(msg)
            self._view.selectRange(start, end)
            self._view.enableSave(False)
            return
        self._model.saveContent(text)
        self._close()

    def _close(self):
        self._view.close()

    def _dispose(self):
        self._view.enableButtons(False)
        self._model.saveWindowPosSize(self._view.getWindowPosSize())
        if self._dispatch:
            notifyDispatch(self._job, self._dispatch)
        if self._job:
            self._job.removeManager(self._model.url)
