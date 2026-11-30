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

# jdbcDriverOOo general configuration
g_extension = 'jdbcDriverOOo'
g_identifier = f'io.github.prrvchr.{g_extension}'
g_services = ('io.github.prrvchr.jdbcdriver.sdbc.Driver',
              'io.github.prrvchr.jdbcdriver.sdbcx.Driver',
              'io.github.prrvchr.jdbcdriver.sdb.Driver')
g_service = f'{g_identifier}.Driver'
g_drivers = f'{g_identifier}.Drivers'
g_apilevel = {0: 'com.sun.star.sdbc',
              1: 'com.sun.star.sdbcx',
              2: 'com.sun.star.sdb'}

g_agent = 'SupportsInstrumentationAgent'
g_url = 'juda:'
g_protocol = g_url + 'jdbc'
g_java = '17'
g_script = 'JavaInfo.io.github.prrvchr.java.info.JavaInfo.getVersion'

# jdbcDriverOOo special configuration
g_basename = 'Driver'
g_defaultlog = f'{g_identifier}.Driver'
g_errorlog = f'{g_identifier}.Error'

g_version = '1.7.1'
