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

from com.sun.star.frame import XTerminateListener

from com.sun.star.util import XCloseListener

from com.sun.star.util import CloseVetoException


class TerminateListener(unohelper.Base,
                        XTerminateListener):
    def __init__(self, datasource):
        self._datasource = datasource

    def queryTermination(self, event):
        pass

    def notifyTermination(self, _event):
        if self._datasource is not None:
            self._datasource.dispose()
            self._datasource = None

    def disposing(self, _event):
        self._datasource = None


class CloseListener(unohelper.Base,
                    XCloseListener):
    def __init__(self, datasource):
        self._datasource = datasource

    # XCloseListener
    def queryClosing(self, _source, ownership):
        # XXX: If it's the ownership we need to throw CloseVetoException
        if ownership:
            raise CloseVetoException()
        self._datasource.dispose()

    def notifyClosing(self, source):
        pass

    def disposing(self, source):
        pass
