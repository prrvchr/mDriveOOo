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

from ...unotool.layout import Layout

from ...runner.progress import Progress

from ...unotool.helper import getContainerWindow
from ...unotool.helper import getDialog
from ...unotool.helper import getDialogPosSize
from ...unotool.helper import getTopWindow
from ...unotool.helper import getWindowPosSize
from ...unotool.helper import setDialogPosition
from ...unotool.helper import setWindowPosSize

from ...configuration import g_identifier


class SetupView():
    def __init__(self, ctx, parent, handler, listener, possize, title, header, step=1):
        self._ctx = ctx
        if parent:
            self._frame = parent
            self._dialog = getDialog(ctx, g_identifier, 'SetupDialog', parent=parent)
            window = self._dialog.getPeer()
        else:
            self._frame = getTopWindow(ctx)
            self._dialog = None
            window = self._frame.getContainerWindow()
        self._window = getContainerWindow(ctx, window, handler, g_identifier, 'SetupWindow')
        if parent:
            setDialogPosition(ctx, self._dialog, parent, possize)
            self._dialog.Title = title
            self._layout = None
        else:
            # XXX: setComponent is needed if we want a StatusIndicator at the bottom
            self._frame.setComponent(self._window, None)
            self._frame.addCloseListener(listener)
            setWindowPosSize(ctx, window, self._window, possize)
            self._layout = Layout(self._window, **self._getLayouts())
            self._window.addWindowListener(self._layout)
            self._frame.setTitle(title)
        self._window.setVisible(True)
        window.setVisible(True)
        self._getPageHeader(step).Text = header

# SetupView getter methods
    def isModal(self):
        return self._dialog is not None

    def getWindowPosSize(self):
        if self.isModal():
            return getDialogPosSize(self._dialog, self._frame)
        return getWindowPosSize(self._frame.getContainerWindow())

    def getTraceBack(self):
        return self._getErrorText().Text

    def getIndicator(self):
        return Progress(self._getProgressBar().Model, self._getProgressText())

# SetupView setter methods
    def execute(self):
        if self.isModal():
            return self._dialog.execute()
        return 0

    def close(self, runnable):
        if self.isModal():
            self._dialog.endDialog(runnable)
        else:
            self._frame.close(True)

    def toFront(self):
        if not self.isModal():
            self._frame.getContainerWindow().toFront()

    def dispose(self):
        if self._layout:
            self._layout.dispose()
            self._layout = None
        if not self.isModal():
            self._frame.setComponent(None, None)
            self._frame.getContainerWindow().dispose()
            self._frame = None

    def setHeader(self, header, enabled=False, step=2):
        self._setStep(header, step)
        self._getNextButton().Model.Enabled = enabled

    def setResult(self, header, text='', enabled=True, step=3):
        self._setStep(header, step)
        self._getResultText().Text = text
        self._getNextButton().Model.Enabled = enabled

    def setError(self, header, trace, enabled=False, step=4):
        self._setStep(header, step)
        self._getErrorText().Text = trace
        self._getNextButton().Model.Enabled = enabled

    def setMaxProgress(self, value):
        model = self._getProgressBar().Model
        model.ProgressValue = 0
        model.ProgressValueMax = value

    def setProgress(self, text, progress):
        # FIXME: To ensure the label is correctly updated, the progress bar must be updated last.
        self._getProgressText().Text = text
        self._getProgressBar().Model.ProgressValue = progress

    def enableButtons(self, enabled):
        self._getCancelButton().Model.Enabled = enabled
        self._getNextButton().Model.Enabled = enabled

# SetupView private methods
    def _setStep(self, header, step):
        self._window.Model.Step = step
        self._getPageHeader(step).Text = header

    def _getLayouts(self):
        return {'horizontals': self._getHorizontals(),
                'controls': self._getControls(),
                'bottoms': self._getButtoms()}

    def _getControls(self):
        yield self._getResultText()
        yield self._getErrorText()

    def _getHorizontals(self):
        yield self._getProgressBar()
        yield self._getProgressText()
        for index in range(1, 5):
            yield self._getPageHeader(index)

    def _getButtoms(self):
        yield self._getCancelButton()
        yield self._getNextButton()

# SetupView private control methods
    def _getPageHeader(self, step):
        return self._window.getControl('Label%s' % step)

    def _getProgressBar(self):
        return self._window.getControl('ProgressBar1')

    def _getProgressText(self):
        return self._window.getControl('Label5')

    def _getResultText(self):
        return self._window.getControl('Label6')

    def _getErrorText(self):
        return self._window.getControl('TextField1')

    def _getCancelButton(self):
        return self._window.getControl('CommandButton2')

    def _getNextButton(self):
        return self._window.getControl('CommandButton3')
