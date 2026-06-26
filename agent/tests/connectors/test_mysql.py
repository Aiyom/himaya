from src.connectors.base import BaseConnector
from src.connectors.mysql import MySQLConnector


def test_mysql_is_base_connector():
    assert issubclass(MySQLConnector, BaseConnector)


def test_mysql_count_pattern_sql():
    connector = MySQLConnector(host="localhost", port=3306, db="test", user="reader", password="secret")
    sql = connector._build_count_sql("customers", "phone", r"^\\+966")
    assert "REGEXP" in sql
    assert "customers" in sql
