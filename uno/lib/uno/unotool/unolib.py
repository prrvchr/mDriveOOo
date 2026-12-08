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

from com.sun.star.beans import XPropertySet

from com.sun.star.beans import XPropertySetInfo

from com.sun.star.beans import XPropertiesChangeNotifier

from com.sun.star.beans import XPropertySetInfoChangeNotifier

from com.sun.star.beans import UnknownPropertyException


class PropertySetInfo(unohelper.Base,
                      XPropertySetInfo):
    def __init__(self, properties=None):
        self._properties = properties if properties else {}

    # XPropertySetInfo
    def getProperties(self):
        return tuple(self._properties.values())

    def getPropertyByName(self, name):
        if name in self._properties:
            return self._properties[name]
        raise UnknownPropertyException("UnknownPropertyException", None)

    def hasPropertyByName(self, name):
        return name in self._properties


class PropertySet(XPropertySet):
    def _getPropertySetInfo(self):
        raise NotImplementedError()

    # XPropertySet
    def getPropertySetInfo(self):
        properties = self._getPropertySetInfo()
        return PropertySetInfo(properties)

    def setPropertyValue(self, name, value):
        properties = self._getPropertySetInfo()
        if name in properties and hasattr(self, name):
            setattr(self, name, value)
        else:
            message = 'Cant setPropertyValue, UnknownProperty: %s - %s' % (name, value)
            raise UnknownPropertyException(message, self)

    def getPropertyValue(self, name):
        if name in self._getPropertySetInfo() and hasattr(self, name):
            return getattr(self, name)
        else:
            message = 'Cant getPropertyValue, UnknownProperty: %s' % name
            raise UnknownPropertyException(message, self)

    def addPropertyChangeListener(self, name, listener):
        pass

    def removePropertyChangeListener(self, name, listener):
        pass

    def addVetoableChangeListener(self, name, listener):
        pass

    def removeVetoableChangeListener(self, name, listener):
        pass


class PropertiesChangeNotifier(XPropertiesChangeNotifier):
    def __init__(self):
        self.propertiesListener = {}

    # XPropertiesChangeNotifier
    def addPropertiesChangeListener(self, names, listener):
        for name in names:
            if name not in self.propertiesListener:
                self.propertiesListener[name] = []
            self.propertiesListener[name].append(listener)

    def removePropertiesChangeListener(self, names, listener):
        for name in names:
            if name in self.propertiesListener:
                if listener in self.propertiesListener[name]:
                    self.propertiesListener[name].remove(listener)


class PropertySetInfoChangeNotifier(XPropertySetInfoChangeNotifier):
    def __init__(self):
        self.propertyInfoListeners = []
    # XPropertySetInfoChangeNotifier

    def addPropertySetInfoChangeListener(self, listener):
        self.propertyInfoListeners.append(listener)

    def removePropertySetInfoChangeListener(self, listener):
        if listener in self.propertyInfoListeners:
            self.propertyInfoListeners.remove(listener)
