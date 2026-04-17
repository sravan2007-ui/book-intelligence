"""
config/__init__.py
Patch Django to use PyMySQL instead of mysqlclient.
This is required because mysqlclient needs native C libraries.
PyMySQL is a pure-Python MySQL driver that works out of the box.
"""
import pymysql
pymysql.install_as_MySQLdb()
