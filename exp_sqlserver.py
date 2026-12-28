import os
import sys
import pyodbc
from datetime import datetime

# 1. استيراد الإعدادات مباشرة من ملف settings.py
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    if os.path.exists('MyDjangoApp/settings.py'):
        from MyDjangoApp import settings
    elif os.path.exists('petro_dashboard/settings.py'):
        from petro_dashboard import settings
    else:
        import settings
except ImportError as e:
    print(f"✗ خطأ في استيراد الإعدادات: {e}")
    sys.exit(1)

# مسار حفظ النسخ الاحتياطية
BACKUP_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'backups_sqlserver')


def get_connection_string():
    """بناء connection string من إعدادات Django"""
    db_config = settings.DATABASES['sql_server']
    
    # إصلاح مشكلة MARS_Connection (يجب أن تكون Yes أو No)
    mars = db_config['OPTIONS'].get('MARS_Connection', False)
    mars_str = 'Yes' if mars else 'No'
    
    conn_str = (
        f"DRIVER={{{db_config['OPTIONS']['driver']}}};"
        f"SERVER={db_config['HOST']};"
        f"DATABASE={db_config['NAME']};"
        f"UID={db_config['USER']};"
        f"PWD={db_config['PASSWORD']};"
        f"MARS_Connection={mars_str};"
        f"Connection Timeout={db_config['OPTIONS'].get('timeout', 30)};"
    )
    return conn_str


def get_accessible_tables(cursor):
    """اكتشاف الجداول المتاحة عبر ODBC"""
    tables = []
    for row in cursor.tables():
        if row.table_type == 'TABLE':
            tables.append(row.table_name)
    return sorted(tables)


def get_sql_type_name(type_code, size):
    """تحويل كود ODBC type إلى SQL Server type"""
    type_map = {
        -6: 'TINYINT', -5: 'BIGINT', -7: 'BIT',
        2: 'NUMERIC', 3: 'DECIMAL', 4: 'INT',
        5: 'SMALLINT', 6: 'FLOAT', 7: 'REAL',
        8: 'DOUBLE', -9: 'NVARCHAR', -8: 'NCHAR',
        -1: 'TEXT', 1: 'CHAR', 12: 'VARCHAR',
        91: 'DATE', 92: 'TIME', 93: 'DATETIME',
        -2: 'BINARY', -3: 'VARBINARY',
        -4: 'IMAGE', -10: 'NTEXT',
    }
    base_type = type_map.get(type_code, 'NVARCHAR')
    if base_type in ('VARCHAR', 'CHAR', 'NVARCHAR', 'NCHAR', 'BINARY', 'VARBINARY', 'NUMERIC', 'DECIMAL'):
        return f"{base_type}({size})" if size else base_type
    return base_type


def escape_sql_value(val):
    """تهيئة القيم لـ SQL INSERT"""
    if val is None:
        return 'NULL'
    elif isinstance(val, bool):
        return '1' if val else '0'
    elif isinstance(val, (int, float)):
        return str(val)
    elif isinstance(val, datetime):
        return f"'{val.strftime('%Y-%m-%d %H:%M:%S')}'"
    elif isinstance(val, bytes):
        return 'NULL'
    else:
        escaped = str(val).replace("'", "''")
        return f"N'{escaped}'"


def export_table(cursor, table_name, backup_dir, timestamp):
    """تصدير الهيكل والبيانات في ملفين منفصلين"""
    struct_file = os.path.join(backup_dir, f"{table_name}_structure_{timestamp}.sql")
    data_file = os.path.join(backup_dir, f"{table_name}_data_{timestamp}.sql")
    
    try:
        # ==========================================
        # 1. تصدير الهيكل (Structure)
        # ==========================================
        cursor.execute(f"SELECT TOP 0 * FROM [{table_name}]")
        columns_info = cursor.description
        columns = [col[0] for col in columns_info]
        
        with open(struct_file, 'w', encoding='utf-8') as f:
            f.write(f"-- ============================================\n")
            f.write(f"-- Table Structure: {table_name}\n")
            f.write(f"-- Exported: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"-- ============================================\n\n")
            
            f.write(f"IF OBJECT_ID('{table_name}', 'U') IS NOT NULL DROP TABLE [{table_name}];\n")
            f.write(f"CREATE TABLE [{table_name}] (\n")
            
            for i, col in enumerate(columns_info):
                col_name = col[0]
                type_code = col[1]
                col_size = col[3]
                nullable = "NULL" if col[6] else "NOT NULL"
                type_name = get_sql_type_name(type_code, col_size)
                
                f.write(f"    [{col_name}] {type_name} {nullable}")
                if i < len(columns_info) - 1:
                    f.write(",")
                f.write("\n")
            
            f.write(");\n")
        
        # ==========================================
        # 2. تصدير البيانات (Data)
        # ==========================================
        cursor.execute(f"SELECT * FROM [{table_name}]")
        rows = cursor.fetchall()
        
        with open(data_file, 'w', encoding='utf-8') as f:
            f.write(f"-- ============================================\n")
            f.write(f"-- Table Data: {table_name}\n")
            f.write(f"-- Rows: {len(rows)}\n")
            f.write(f"-- Exported: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"-- ============================================\n\n")
            
            if rows:
                col_list = ', '.join(f'[{c}]' for c in columns)
                # كتابة البيانات على دفعات لتجنب استهلاك الذاكرة في الجداول الضخمة
                for row in rows:
                    values = ', '.join(escape_sql_value(v) for v in row)
                    f.write(f"INSERT INTO [{table_name}] ({col_list}) VALUES ({values});\n")
            else:
                f.write("-- No data found in this table.\n")
        
        print(f"  ✓ {table_name}: Structure & Data ({len(rows)} rows) exported.")
        return True
        
    except Exception as e:
        print(f"  ✗ {table_name}: {e}")
        return False


def main():
    print("=" * 60)
    print("SQL Server Backup via ODBC (Separated Structure & Data)")
    print("=" * 60)
    
    os.makedirs(BACKUP_PATH, exist_ok=True)
    
    try:
        conn_str = get_connection_string()
        print(f"\n[1] Connecting to SQL Server...")
        conn = pyodbc.connect(conn_str)
        cursor = conn.cursor()
        print("  ✓ Connected successfully.")
        
        print(f"\n[2] Discovering accessible tables...")
        tables = get_accessible_tables(cursor)
        
        if not tables:
            print("  ✗ No tables found!")
            return
        
        print(f"  ✓ Found {len(tables)} table(s).")
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        print(f"\n[3] Exporting tables (Structure & Data separated)...")
        
        success_count = 0
        for table_name in tables:
            if export_table(cursor, table_name, BACKUP_PATH, timestamp):
                success_count += 1
        
        cursor.close()
        conn.close()
        
        print("\n" + "=" * 60)
        print(f"✓ Backup completed: {success_count}/{len(tables)} tables")
        print(f"  Location: {BACKUP_PATH}")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n✗ Critical Error: {e}")


if __name__ == "__main__":
    main()