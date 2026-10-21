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

# Provider configuration
g_scheme = 'vnd-microsoft'
g_extension = 'mDriveOOo'
g_identifier = f'io.github.prrvchr.{g_extension}'

g_provider = 'Microsoft'
g_host = 'graph.microsoft.com'
g_version = 'beta'  # v1.0 or beta
g_url = f'https://{g_host}/{g_version}'
g_upload = '%s/me/drive/items/%%s:/%%s:/createUploadSession' % g_url

g_userkeys = ('id', 'userPrincipalName', 'displayName')
g_userfields = ','.join(g_userkeys)
g_drivekeys = ('id', 'createdDateTime', 'lastModifiedDateTime', 'name')
g_drivefields = ','.join(g_drivekeys)
g_itemkeys = ('file', 'size', 'parentReference')
g_itemfields = '%s,%s' % (g_drivefields, ','.join(g_itemkeys))
g_pages = 100

# Data chunk: 327680 (320Ko) is the Request iter_content() buffer_size, must be a multiple of 64
g_chunk = 320 * 1024

g_ucpfolder = 'application/vnd.microsoft-apps.folder'
g_ucplink = 'application/vnd.microsoft-apps.link'

g_doc_map = {'application/vnd.microsoft-apps.document':     'application/vnd.oasis.opendocument.text',          # noqa
             'application/vnd.microsoft-apps.spreadsheet':  'application/vnd.oasis.opendocument.spreadsheet',   # noqa
             'application/vnd.microsoft-apps.presentation': 'application/vnd.oasis.opendocument.presentation',  # noqa
             'application/vnd.microsoft-apps.drawing':      'application/vnd.oasis.opendocument.graphics'}      # noqa

# Logging required global variable
g_basename = 'ContentProvider'
g_defaultlog = f'{g_identifier}.Drive'
g_synclog = f'{g_identifier}.Replicator'
g_errorlog = f'{g_identifier}.Error'
