# backup_mysql.py

import os
import sys
from datetime import datetime, date
from decimal import Decimal
import uuid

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

# إعدادات
BACKUP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'database', 'mysql')
CHUNK_SIZE_MB = 50  # حجم كل جزء بالميجابايت


def get_mysql_connection():
    """إنشاء اتصال بـ MySQL"""
    import pymysql
    
    db_config = settings.DATABASES['default']
    
    conn = pymysql.connect(
        host=db_config['HOST'],
        port=int(db_config['PORT']),
        user=db_config['USER'],
        password=db_config['PASSWORD'],
        database=db_config['NAME'],
        charset='utf8mb4',
        cursorclass=pymysql.cursors.Cursor
    )
    return conn


def get_all_tables(cursor):
    """الحصول على قائمة جميع الجداول"""
    cursor.execute("SHOW TABLES")
    return [row[0] for row in cursor.fetchall()]


def format_value(val):
    """تحويل القيمة إلى صيغة SQL صحيحة (يدعم جميع الأنواع)"""
    if val is None:
        return 'NULL'
    elif isinstance(val, bool):
        return '1' if val else '0'
    elif isinstance(val, int):
        return str(val)
    elif isinstance(val, float):
        return repr(val)
    elif isinstance(val, Decimal):
        return str(val)
    elif isinstance(val, datetime):
        return f"'{val.strftime('%Y-%m-%d %H:%M:%S')}'"
    elif isinstance(val, date):
        return f"'{val.strftime('%Y-%m-%d')}'"
    elif isinstance(val, bytes):
        # تحويل البيانات الثنائية إلى HEX
        return f"X'{val.hex()}'"
    elif isinstance(val, uuid.UUID):
        return f"'{str(val)}'"
    elif isinstance(val, (list, dict)):
        # JSON (في حال وجود JSON fields)
        import json
        escaped = json.dumps(val, ensure_ascii=False).replace("'", "''")
        return f"'{escaped}'"
    else:
        # النصوص العادية
        escaped = str(val).replace("'", "''").replace('\\', '\\\\')
        return f"'{escaped}'"


def export_structure(cursor, table_name, file_path):
    """تصدير هيكل الجدول"""
    cursor.execute(f"SHOW CREATE TABLE `{table_name}`")
    result = cursor.fetchone()
    
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(f"-- ============================================\n")
        f.write(f"-- Table Structure: {table_name}\n")
        f.write(f"-- Exported: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"-- ============================================\n\n")
        f.write(f"DROP TABLE IF EXISTS `{table_name}`;\n")
        f.write(f"{result[1]};\n\n")


def export_data_chunked(cursor, table_name, backup_dir, chunk_size_mb=50):
    """
    تصدير بيانات الجدول مع تقسيم إلى أجزاء بحجم محدد
    يُرجع عدد الملفات التي تم إنشاؤها
    """
    cursor.execute(f"SELECT * FROM `{table_name}`")
    columns = [desc[0] for desc in cursor.description]
    col_list = ', '.join(f'`{c}`' for c in columns)
    
    chunk_size_bytes = chunk_size_mb * 1024 * 1024
    part_number = 1
    current_file = None
    current_size = 0
    total_rows = 0
    files_created = []
    
    def open_new_file():
        """فتح ملف جديد"""
        nonlocal current_file, current_size
        if current_file:
            current_file.close()
        
        file_path = os.path.join(
            backup_dir,
            f"{table_name}_data_part{part_number:03d}.sql"
        )
        current_file = open(file_path, 'w', encoding='utf-8')
        current_size = 0
        
        # كتابة header
        header = (
            f"-- ============================================\n"
            f"-- Table Data: {table_name}\n"
            f"-- Part: {part_number}\n"
            f"-- Exported: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"-- ============================================\n\n"
        )
        current_file.write(header)
        current_size += len(header.encode('utf-8'))
        files_created.append(file_path)
    
    def write_row(row):
        """كتابة صف واحد"""
        nonlocal current_size, total_rows
        
        values = ', '.join(format_value(v) for v in row)
        line = f"INSERT INTO `{table_name}` ({col_list}) VALUES ({values});\n"
        line_bytes = len(line.encode('utf-8'))
        
        # إذا تجاوز الملف الحجم المحدد، افتح ملفاً جديداً
        if current_size + line_bytes > chunk_size_bytes:
            nonlocal part_number
            part_number += 1
            open_new_file()
        
        current_file.write(line)
        current_size += line_bytes
        total_rows += 1
    
    # فتح الملف الأول
    open_new_file()
    
    # قراءة البيانات صف بصف (لتوفير الذاكرة)
    while True:
        row = cursor.fetchone()
        if row is None:
            break
        write_row(row)
    
    # إغلاق الملف الأخير
    if current_file:
        current_file.close()
    
    return total_rows, files_created


def main():
    print("=" * 60)
    print("MySQL Backup via Python (Chunked Structure + Data)")
    print("=" * 60)
    
    os.makedirs(BACKUP_DIR, exist_ok=True)
    
    try:
        print("\n[1] Connecting to MySQL...")
        conn = get_mysql_connection()
        cursor = conn.cursor()
        print("  ✓ Connected successfully.")
        
        print("\n[2] Discovering tables...")
        tables = get_all_tables(cursor)
        
        if not tables:
            print("  ✗ No tables found!")
            return
        
        print(f"  ✓ Found {len(tables)} table(s).")
        
        print(f"\n[3] Exporting tables (chunk size: {CHUNK_SIZE_MB} MB)...")
        
        total_tables = 0
        total_rows_all = 0
        
        for table_name in tables:
            print(f"\n  📋 Processing: {table_name}")
            
            # تصدير الهيكل
            struct_file = os.path.join(BACKUP_DIR, f"{table_name}_structure.sql")
            export_structure(cursor, table_name, struct_file)
            print(f"    ✓ Structure exported")
            
            # تصدير البيانات مع التقسيم
            total_rows, files = export_data_chunked(
                cursor, table_name, BACKUP_DIR, CHUNK_SIZE_MB
            )
            total_rows_all += total_rows
            
            if total_rows == 0:
                print(f"    ✓ Data: 0 rows (empty table)")
            else:
                print(f"    ✓ Data: {total_rows} rows → {len(files)} file(s)")
                for f in files:
                    size_mb = os.path.getsize(f) / (1024 * 1024)
                    print(f"        → {os.path.basename(f)} ({size_mb:.2f} MB)")
            
            total_tables += 1
        
        cursor.close()
        conn.close()
        
        print("\n" + "=" * 60)
        print(f"✓ Backup completed!")
        print(f"  Tables: {total_tables}")
        print(f"  Total rows: {total_rows_all}")
        print(f"  Location: {BACKUP_DIR}")
        print("=" * 60)
        
    except Exception as e:
        import traceback
        print(f"\n✗ Critical Error: {e}")
        traceback.print_exc()


if __name__ == "__main__":
    main()