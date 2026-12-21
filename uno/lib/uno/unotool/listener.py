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

from com.sun.star.awt import XMouseListener

from com.sun.star.awt.SystemPointer import ARROW
from com.sun.star.awt.SystemPointer import REFHAND

from com.sun.star.frame import XTerminateListener

from com.sun.star.util import XChangesListener

from com.sun.star.system.SystemShellExecuteFlags import URIS_ONLY

from .helper import createService
from .helper import executeShell


class ChangesListener(unohelper.Base,
                      XChangesListener):
    def __init__(self, callback):
        self._callback = callback

    # XChangesListener
    def changesOccurred(self, event):
        if self._callback:
            self._callback(event)

    def disposing(self, _event):
        self._callback = None


class LinkListener(unohelper.Base,
                   XMouseListener):
    def __init__(self, ctx, control):
        self._ctx = ctx
        self._url = ''
        self._control = control
        self._control.addMouseListener(self)
        self._pointer = createService(ctx, 'com.sun.star.awt.Pointer')

    def setUrl(self, url):
        self._url = url
        self._control.Model.HelpText = url

    def dispose(self):
        if self._control:
            self._control.removeMouseListener(self)
            self._control = None
        if self._pointer:
            self._pointer = None

    # XMouseListener
    def mousePressed(self, event):
        if self._url and event.Buttons == 1:
            executeShell(self._ctx, self._url, flag=URIS_ONLY)

    def mouseEntered(self, _event):
        if self._url and self._pointer and self._control:
            self._pointer.setType(REFHAND)
            self._control.getPeer().setPointer(self._pointer)

    def mouseExited(self, _event):
        if self._url and self._pointer and self._control:
            self._pointer.setType(ARROW)
            self._control.getPeer().setPointer(self._pointer)

    def mouseReleased(self, _event):
        pass

    def disposing(self, _event):
        self._control = None
        self._pointer = None


class TerminateListener(unohelper.Base,
                        XTerminateListener):
    def __init__(self, job):
        self._job = job

    # XTerminateListener
    def queryTermination(self, event):
        if self._job:
            self._job.terminate(event.Source)

    def notifyTermination(self, _event):
        pass

    def disposing(self, _event):
        self._job = None
