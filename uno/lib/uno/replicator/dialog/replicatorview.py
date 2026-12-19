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


from ...unotool.indicator import Factory as Indicator

from ...unotool.layout import Layout

from ...unotool.helper import getContainerWindow
from ...unotool.helper import getDesktop
from ...unotool.helper import getTopWindow
from ...unotool.helper import getWindowPosSize
from ...unotool.helper import setWindowPosSize

from ...config.configuration import g_replicator

from ...configuration import g_identifier


class ReplicatorView():
    def __init__(self, ctx, handler, listener, possize, show, title):
        self._ctx = ctx
        self._frame = getTopWindow(ctx, g_replicator)
        window = self._frame.getContainerWindow()
        self._window = getContainerWindow(ctx, window, handler, g_identifier, 'Replicator')
        # XXX: setComponent is needed if we want a StatusIndicator at the bottom
        self._frame.setComponent(self._window, None)
        self._frame.addCloseListener(listener)
        self._indicator = Indicator(frame=self._frame, height=self._window.getPosSize().Height)
        setWindowPosSize(ctx, window, self._window, possize)
        self._layout = Layout(self._window, **self._getLayouts())
        self._window.addWindowListener(self._layout)
        self._getShow().State = int(show)
        self._frame.setTitle(title)
        self._window.setVisible(True)
        window.setVisible(True)

# ReplicatorView getter methods
    def getWindowPosSize(self):
        window = self._frame.getContainerWindow()
        return getWindowPosSize(window)

    def getWindow(self):
        return self._frame.getContainerWindow()

    def getIndicator(self):
        self._layout.setSuspended(True)
        return self._indicator.createIndicator()

    def getViewData(self):
        return bool(self._getShow().State)

# ReplicatorView setter methods
    def toFront(self):
        if self._getShow().State:
            self._frame.getContainerWindow().toFront()

    def resetIndicator(self):
        self._indicator.resetIndicator()
        self._layout.setSuspended(False, resize=True)

    def close(self):
        self._frame.close(True)

    def dispose(self):
        print("ReplicatorView.dispose()")
        if self._frame:
            self._frame.setComponent(None, None)
            self._frame.getContainerWindow().dispose()
            getDesktop(self._ctx).getFrames().remove(self._frame)
            self._frame = None

    def enableButtons(self, enabled):
        self._getLogButton().Model.Enabled = enabled
        self._getCloseButton().Model.Enabled = enabled

    def setLabelState(self, text):
        self._getLabelState().Text = text

# ReplicatorView private methods
    def _getLayouts(self):
        return {'rows': self._getRows(),
                'tops': self._getTops()}

    def _getRows(self):
        yield self._getShow(), self._getLogButton()

    def _getTops(self):
        yield self._getCloseButton()

# ReplicatorView private control methods
    def _getLabelState(self):
        return self._window.getControl('Label1')

    def _getShow(self):
        return self._window.getControl('CheckBox1')

    def _getLogButton(self):
        return self._window.getControl('CommandButton1')

    def _getCloseButton(self):
        return self._window.getControl('CommandButton2')
