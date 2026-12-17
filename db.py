import pyodbc

def get_connection():
    conn = pyodbc.connect(                          ## Declare connection
        "driver={ODBC Driver 17 for SQL Server};"
        "server=.\\SQLEXPRESS;"
        "database=Bookstore_Order_System;"
        "trusted_connection=yes;" ## Use windows authintication
    )
    return conn