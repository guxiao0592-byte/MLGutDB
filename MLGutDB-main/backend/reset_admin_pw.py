import sqlite3
from werkzeug.security import generate_password_hash

DB = r"data/mlgut.db"  # 按你的实际路径调整

conn = sqlite3.connect(DB)
cur = conn.cursor()

cur.execute(
    "UPDATE admins SET password=?, token_version=token_version+1, is_active=1 WHERE username=?",
    (generate_password_hash("admin123"), "admin"),
)

print("updated rows:", cur.rowcount)
conn.commit()
conn.close()
print("✅ admin 密码已重置为 admin123（并让旧 token 失效）")
