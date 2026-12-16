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

import uno

from ...unotool.layout import Layout

from ...unotool.helper import getContainerWindow
from ...unotool.helper import getTopWindow
from ...unotool.helper import getWindowPosSize
from ...unotool.helper import setWindowPosSize

from ...configuration import g_identifier


class EditorView():
    def __init__(self, ctx, parent, handler, listener, possize, title):
        self._ctx = ctx
        self._listener = None
        self._frame = getTopWindow(ctx, parent=parent)
        window = self._frame.getContainerWindow()
        self._window = getContainerWindow(ctx, window, handler, g_identifier, 'EditorWindow')
        # XXX: setComponent is needed if we want a StatusIndicator at the bottom
        self._frame.setComponent(self._window, None)
        self._frame.addCloseListener(listener)
        setWindowPosSize(ctx, window, self._window, possize)
        self._layout = Layout(self._window, **self._getLayouts())
        self._window.addWindowListener(self._layout)
        self._frame.setTitle(title)

# EditorView getter methods
    def getWindowPosSize(self):
        return getWindowPosSize(self._frame.getContainerWindow())

    def getTextContent(self):
        return self._getTextField().Text

# EditorView setter methods
    def selectRange(self, start, end):
        field = self._getTextField()
        selection = uno.createUnoStruct('com.sun.star.awt.Selection', start, end)
        field.setFocus()
        field.setSelection(selection)

    def setTextContent(self, text, writable):
        control = self._getTextField()
        control.setEditable(writable)
        control.Text = text
        control.setFocus()
        self._window.setVisible(True)
        self._frame.getContainerWindow().setVisible(True)

    def setMessage(self, msg):
        self._getMessageText().Text = msg

    def enableSave(self, enabled):
        self._getSaveButton().Model.Enabled = enabled

    def close(self):
        self._frame.close(True)

    def toFront(self):
        self._frame.getContainerWindow().toFront()

    def enableButtons(self, enabled):
        self._getCancelButton().Model.Enabled = enabled
        self._getSaveButton().Model.Enabled = enabled

    def dispose(self):
        if self._layout:
            self._layout.dispose()
            self._layout = None
        if self._frame:
            self._frame.setComponent(None, None)
            self._frame.getContainerWindow().dispose()
            self._frame = None

# EditorView private methods
    def _getLayouts(self):
        return {'horizontals': self._getHorizontals(),
                'controls': self._getControls(),
                'bottoms': self._getButtoms(),
                'lefts': self._getLefts()}

    def _getHorizontals(self):
        yield self._getMessageText()

    def _getControls(self):
        yield self._getTextField()

    def _getButtoms(self):
        yield self._getSaveButton()

    def _getLefts(self):
        yield self._getCancelButton()

# EditorView private control methods
    def _getTextField(self):
        return self._window.getControl('TextField1')

    def _getMessageText(self):
        return self._window.getControl('Label1')

    def _getCancelButton(self):
        return self._window.getControl('CommandButton1')

    def _getSaveButton(self):
        return self._window.getControl('CommandButton2')
