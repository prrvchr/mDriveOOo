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
import unohelper

from com.sun.star.logging.LogLevel import ALL
from com.sun.star.logging.LogLevel import OFF

from com.sun.star.awt import XCallback

from com.sun.star.logging import XLogHandler

from ..unotool.helper import createService
from ..unotool.helper import getCallBack

from threading import Lock
from threading import Timer


class BaseHandler(unohelper.Base,
                  XLogHandler):
    def __init__(self, ctx, level=ALL):
        self._encoding = 'UTF-8'
        self._formatter = createService(ctx, 'com.sun.star.logging.PlainTextFormatter')
        self._level = level
        self._listeners = set()

    # XLogHandler
    @property
    def Encoding(self):
        return self._encoding

    @Encoding.setter
    def Encoding(self, value):
        self._encoding = value

    @property
    def Formatter(self):
        return self._formatter

    @Formatter.setter
    def Formatter(self, value):
        self._formatter = value

    @property
    def Level(self):
        return self._level

    @Level.setter
    def Level(self, value):
        self._level = value

    def flush(self):
        pass

    def publish(self, _record):
        raise NotImplementedError

    # XComponent
    def dispose(self):
        event = uno.createUnoStruct('com.sun.star.lang.EventObject', self)
        for listener in list(self._listeners):
            listener.disposing(event)

    def addEventListener(self, listener):
        self._listeners.add(listener)

    def removeEventListener(self, listener):
        self._listeners.discard(listener)


class ViewHandler(BaseHandler):
    def __init__(self, ctx, callback, level=ALL, delay=0.05):
        super().__init__(ctx, level)
        self._callback = callback
        self._delay = delay
        self._async = getCallBack(ctx)
        self._lock = Lock()
        self._buffer = []
        self._reset = False
        self._scheduled = False
        self._timer = None

    def reset(self, content=''):
        with self._lock:
            if self._timer:
                self._timer.cancel()
                self._timer = None
            self._buffer.insert(0, content)
            self._reset = True
            self._scheduled = True
            self._scheduleAsync()

    def publish(self, record):
        if self._level <= record.Level < OFF and self._callback:
            self._publish(self._formatter.format(record))
            return True
        return False

    def flush(self):
        with self._lock:
            text = ''.join(self._buffer)
            reset = self._reset
            self._buffer.clear()
            self._reset = False
        if (text or reset) and self._callback:
            self._callback(text, reset)
        with self._lock:
            self._scheduled = False
            # Si de nouveaux logs sont arrivés pendant l'affichage VCL, on replanifie un flush
            if self._buffer:
                self._scheduled = True
                self._timer = Timer(self._delay, self._scheduleAsync)
                self._timer.daemon = True
                self._timer.start()

    def flush1(self):
        with self._lock:
            text = ''.join(self._buffer)
            reset = self._reset
            self._buffer.clear()
            self._reset = False
            self._scheduled = False
        if (text or reset) and self._callback:
            self._callback(text, reset)

    def dispose(self):
        with self._lock:
            self._callback = None
            self._buffer.clear()
            if self._timer:
                self._timer.cancel()
                self._timer = None
        super().dispose()

    def _publish(self, msg):
        with self._lock:
            self._buffer.append(msg)
            if not self._scheduled:
                self._scheduled = True
                self._timer = Timer(self._delay, self._scheduleAsync)
                self._timer.daemon = True
                self._timer.start()

    def _scheduleAsync(self):
        if self._callback:
            self._async.addCallback(ViewCallback(self.flush), None)


class ViewCallback(unohelper.Base,
                   XCallback):
    def __init__(self, flush):
        self._flush = flush

    def notify(self, _data):
        self._flush()
