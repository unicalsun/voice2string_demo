"""
数据库初始化脚本
用于创建数据库和表

执行流程：
python init_db.py
│
├─ 1. 读取 DATABASE_URL（app/core/config.py）
│     postgresql://postgres:123456@192.168.3.12:1921/voice2txt
│
├─ 2. create_database_if_not_exists()
│     连接 postgres 默认库 → 检查 voice2txt 是否存在 → 不存在则 CREATE DATABASE
│
└─ 3. init_db()  (app/core/database.py)
      Base.metadata.create_all() → 自动根据 ORM 模型建表

#
"""

import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

from app.core.config import get_settings
from app.core.database import init_db

settings = get_settings()


def create_database_if_not_exists():
    """如果数据库不存在则创建"""
    # 解析数据库连接 URL
    # 格式: postgresql://user:password@host:port/dbname
    url = settings.DATABASE_URL
    parts = url.split("://")[-1].split("@")
    user_pass = parts[0].split(":")
    host_port_db = parts[1].split("/")

    user = user_pass[0]
    password = user_pass[1]
    host = host_port_db[0].split(":")[0]
    port = host_port_db[0].split(":")[1] if ":" in host_port_db[0] else "5432"
    db_name = host_port_db[1]

    # 先连接 postgres 默认数据库
    conn = psycopg2.connect(
        user=user,
        password=password,
        host=host,
        port=port,
        database="postgres",
    )
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    cursor = conn.cursor()

    # 检查数据库是否存在
    cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (db_name,))
    exists = cursor.fetchone()

    if not exists:
        print(f"[CREATE] Creating database: {db_name}")
        cursor.execute(f'CREATE DATABASE "{db_name}"')
        print(f"[OK] Database {db_name} created")
    else:
        print(f"[OK] Database {db_name} already exists")

    cursor.close()
    conn.close()


def main():
    """初始化数据库"""
    print("[INIT] Initializing database...")

    # 创建数据库（如果不存在）
    create_database_if_not_exists()

    # 创建表
    print("[INIT] Creating tables...")
    init_db()
    print("[DONE] Database initialization completed")


if __name__ == "__main__":
    main()
