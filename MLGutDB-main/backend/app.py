from flask import Flask, jsonify, request
import sqlite3
import os
import json
from datetime import datetime
import socket
from functools import wraps
import time
import hashlib
import math
import threading
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from werkzeug.exceptions import HTTPException
import jwt  # PyJWT
from flask import send_from_directory
from collections import Counter
import pandas as pd  # 确保安装了 pandas 和 openpyxl
import re
from collections import defaultdict
try:
    from config_loader import load_env_file
    from integration import (
        ensure_integrated_schema,
        ensure_integrated_content_current,
        get_curation_summary,
        get_microorganism_profile,
        get_record_enrichment,
        list_curated_microorganisms,
        list_food_intersections,
        mark_integrated_content_stale,
        refresh_microorganism_profiles,
        refresh_sequence_summary_for_original_name,
    )
    from analysis_engine import (
        list_profile_dataset,
        predict_signature_score,
        run_clustering_analysis,
        run_enrichment_analysis,
        run_network_analysis,
        train_signature_classifier,
    )
    from rag_integration import rag_manager
except ImportError:
    from .config_loader import load_env_file
    from .integration import (
        ensure_integrated_schema,
        ensure_integrated_content_current,
        get_curation_summary,
        get_microorganism_profile,
        get_record_enrichment,
        list_curated_microorganisms,
        list_food_intersections,
        mark_integrated_content_stale,
        refresh_microorganism_profiles,
        refresh_sequence_summary_for_original_name,
    )
    from .analysis_engine import (
        list_profile_dataset,
        predict_signature_score,
        run_clustering_analysis,
        run_enrichment_analysis,
        run_network_analysis,
        train_signature_classifier,
    )
    from .rag_integration import rag_manager

load_env_file(override=True)

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.environ.get("MLGUTDB_DATABASE_PATH", os.path.join(BASE_DIR, "data", "mlgut.db"))
CURATED_REFRESH_LOCK = threading.Lock()


def parse_bool_env(name: str, default: bool = False) -> bool:
    raw_value = os.environ.get(name)
    if raw_value is None:
        return default
    return raw_value.strip().lower() in {"1", "true", "yes", "on"}


def parse_csv_env(name: str, default: set[str] | None = None) -> set[str]:
    raw_value = os.environ.get(name, "")
    items = {item.strip().rstrip("/") for item in raw_value.split(",") if item.strip()}
    if items:
        return items
    return set(default or set())


APP_ENV = os.environ.get("MLGUTDB_ENV", os.environ.get("FLASK_ENV", "development")).strip().lower() or "development"
IS_DEVELOPMENT = parse_bool_env("MLGUTDB_DEBUG", APP_ENV != "production")
ENABLE_DEV_ENDPOINTS = parse_bool_env("MLGUTDB_ENABLE_DEV_ENDPOINTS", APP_ENV != "production")
DEFAULT_ALLOWED_ORIGINS = {
    "http://127.0.0.1:8080",
    "http://localhost:8080",
    "http://127.0.0.1:5001",
    "http://localhost:5001",
}
ALLOWED_ORIGINS = parse_csv_env(
    "MLGUTDB_ALLOWED_ORIGINS",
    DEFAULT_ALLOWED_ORIGINS if APP_ENV != "production" else set(),
)

# === Security Config ===
app.config["SECRET_KEY"] = os.environ.get("MLGUTDB_SECRET_KEY", "CHANGE_ME_TO_A_LONG_RANDOM_SECRET")
app.config["JWT_EXPIRES_HOURS"] = int(os.environ.get("JWT_EXPIRES_HOURS", "12"))
app.config["JSON_AS_ASCII"] = False
app.config["ENABLE_DEV_ENDPOINTS"] = ENABLE_DEV_ENDPOINTS
app.config["ENVIRONMENT"] = APP_ENV
app.config["DEBUG"] = IS_DEVELOPMENT

# 上传限制（你也可以按需改）
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024  # 20MB
ALLOWED_EXTENSIONS = {"csv", "xlsx", "xls"}


def is_local_dev_origin(origin: str) -> bool:
    if not origin:
        return False
    return bool(re.match(r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$", origin)) or bool(
        re.match(r"^https?://(?:10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+|172\.(?:1[6-9]|2\d|3[0-1])\.\d+\.\d+)(:\d+)?$", origin)
    )


def is_origin_allowed(origin: str) -> bool:
    normalized_origin = (origin or "").rstrip("/")
    if not normalized_origin:
        return False
    if normalized_origin in ALLOWED_ORIGINS:
        return True
    if APP_ENV != "production" and is_local_dev_origin(normalized_origin):
        return True
    return False


def json_error_response(message: str, status_code: int = 400):
    return jsonify({"success": False, "error": message}), status_code


def sanitize_for_json(value):
    if value is None or isinstance(value, (str, bool, int)):
        return value

    if isinstance(value, float):
        return value if math.isfinite(value) else None

    if isinstance(value, dict):
        return {key: sanitize_for_json(item) for key, item in value.items()}

    if isinstance(value, (list, tuple, set)):
        return [sanitize_for_json(item) for item in value]

    if isinstance(value, datetime):
        return value.isoformat()

    if hasattr(value, "item") and callable(value.item):
        try:
            return sanitize_for_json(value.item())
        except Exception:
            pass

    if hasattr(value, "tolist") and callable(value.tolist):
        try:
            converted = value.tolist()
            if converted is not value:
                return sanitize_for_json(converted)
        except Exception:
            pass

    try:
        if pd.isna(value):
            return None
    except Exception:
        pass

    return value

# ISO代码到中文名称的映射
iso_to_chinese_name = {
    "CN": "中国",
    "US": "美国",
    "IT": "意大利",
    "IN": "印度",
    "KZ": "哈萨克斯坦",
    "JP": "日本",
    "DE": "德国",
    "GB": "英国",
    "ES": "西班牙",
    "FR": "法国",
    "CA": "加拿大",
    "AU": "澳大利亚",
    "BR": "巴西",
    "RU": "俄罗斯",
    "KR": "韩国",
    "NL": "荷兰",
    "CH": "瑞士",
    "SE": "瑞典",
    "PL": "波兰",
    "TR": "土耳其",
    "IR": "伊朗",
    "FI": "芬兰",
    "DK": "丹麦",
    "NO": "挪威",
    "AT": "奥地利",
    "BE": "比利时",
    "PT": "葡萄牙",
    "GR": "希腊",
    "CZ": "捷克",
    "HU": "匈牙利",
    "RO": "罗马尼亚",
    "TH": "泰国",
    "MY": "马来西亚",
    "SG": "新加坡",
    "ID": "印度尼西亚",
    "PH": "菲律宾",
    "VN": "越南",
    "EG": "埃及",
    "ZA": "南非",
    "SA": "沙特阿拉伯",
    "AE": "阿联酋",
    "IL": "以色列",
    "MX": "墨西哥",
    "AR": "阿根廷",
    "CL": "智利",
    "CO": "哥伦比亚",
    "PE": "秘鲁",
    "NZ": "新西兰",
    "IE": "爱尔兰",
}
# 1) 先补几个你日志里出现过、但你字典里没写的别名
# 在你的 app.py 开头，扩展这个字典
COUNTRY_TO_ISO2 = {
    # 完整国家名称映射
    "Poland": "PL",
    "USA": "US",  # 别名
    "Germany": "DE",
    "United Kingdom": "GB",
    "Singapore": "SG",
    "India": "IN",
    "Italy": "IT",
    "United States of America": "US",
    "United States": "US",
    "Israel": "IL",
    "Iran": "IR",
    "Finland": "FI",
    "Republic of Korea": "KR",  # 韩国
    "Argentina": "AR",
    "Netherlands": "NL",
    "Japan": "JP",
    "Australia": "AU",
    "Brazil": "BR",
    "Portugal": "PT",
    "China": "CN",  # 必须添加！
    "Kazakhstan": "KZ",
    "Thailand": "TH",
    "Spain": "ES",
    "Sweden": "SE",
    "UK": "GB",  # 别名
    "Finland": "FI",
    "Iran": "IR",
    "Romania": "RO",
    "Germany": "DE",
    "Puerto Rico": "PR",
    "Saudi Arabia": "SA",
    "South Africa": "ZA",
    "Canada": "CA",
    "Ireland": "IE",
    "Hungary": "HU",
    "Denmark": "DK",
    "Czech Republic": "CZ",
    "France": "FR",
    "Malaysia": "MY",
    "Egypt": "EG",
    "Croatia": "HR",
    "Uganda": "UG",
    "Turkey": "TR",
    "Switzerland": "CH",
    "Taiwan": "TW",
    "Mexico": "MX",
    "Russia": "RU",
    "Serbia": "RS",
    "Luxembourg": "LU",
    "Turkey": "TR",
    "South Korea": "KR",
    "Sri Lanka": "LK",
    "Lithuania": "LT",
    "Slovakia": "SK",
    "Chile": "CL",
    "Serbia": "RS",
    "United Arab Emirates": "AE",
    "People's Republic of China": "CN",  # 别名
    "The People's Republic of China": "CN",
    "P. R. China": "CN",
    "Ukraine": "UA",
    "Qatar": "QA",
    "Tunisia": "TN",
    "Nigeria": "NG",
    "Oman": "OM",
    "Czechia": "CZ",
    "Bangladesh": "BD",
    "Bulgaria": "BG",
    "Ecuador": "EC",
    "Jordan": "JO",
    "Iraq": "IQ",
    "Lebanon": "LB",
    "México": "MX",
    "Brasil": "BR",

    # 你之前已经有的
    "PR China": "CN",
    "Palestine": "PS",
    "Korea": "KR",
    "Türkiye": "TR",

    # 新增常见格式
    "China and the U.S.": "CN",  # 只取第一个
    "the U.S.": "US",  # 别名
    "U.S.": "US",
    "PRC": "CN",
    "Korea, Republic of": "KR",
    "Korea (South)": "KR",
    "Korea South": "KR",
    "South Korea": "KR",
    "Russian Federation": "RU",
    "Greece": "GR",
    "Iran/India": "IR",  # 分隔符处理中会拆分
    "Turkey": "TR",
    "Hong Kong": "HK",
    "Taiwan": "TW",
    "Indonesia": "ID",
    "Belgium": "BE",
    "Austria": "AT",
    "Lebanon": "LB",
    "Pakistan": "PK",
    "Unknown": "",  # 特殊处理
    "North America": "",  # 跳过
    "Asia": "",  # 跳过
    "Europe": "",  # 跳过
}

# 2) 这些不是国家的，直接跳过（你日志里明确出现了）
NON_COUNTRY_TOKENS = {
    "Europe", "Asia", "Africa", "North America", "South America", "Oceania",
    "developing countries", "Developing countries",
    "Central Asia", "European", "not specified", "unclear", "Unknown"
}

def split_countries(raw: str):
    if not raw:
        return []
    s = raw.strip()

    # 统一连接词
    s = s.replace("&", " and ")
    # "China and the U.S." => "China / the U.S."
    s = s.replace(" and ", "/")

    # 统一分隔符：/ , ; |
    parts = re.split(r"[\/,;|]+", s)
    parts = [p.strip() for p in parts if p and p.strip()]
    return parts

@app.route('/api/map/country-stats', methods=['GET'])
def get_country_stats():
    try:
        conn = get_db_connection()

        # 获取所有数据
        query = """
        SELECT country, microorganism, relative_abundance_change
        FROM microorganism_alzheimer
        WHERE country IS NOT NULL AND country != ''
        """
        rows = conn.execute(query).fetchall()
        conn.close()

        acc_count = defaultdict(int)
        acc_micro = defaultdict(set)
        acc_changes = defaultdict(set)

        # 用于记录已打印的未知国家，避免重复打印
        seen_unknown_countries = set()

        for r in rows:
            raw_country = r['country'] or ''
            micro = (r['microorganism'] or '').strip()
            change = (r['relative_abundance_change'] or '').strip()

            # 拆分国家
            countries = split_countries(raw_country)

            for c in countries:
                if c in NON_COUNTRY_TOKENS:
                    continue

                # 使用改进的ISO获取函数
                iso = get_country_iso_code(c)

                if not iso:
                    # 尝试更宽松的匹配
                    iso = COUNTRY_TO_ISO2.get(c, '')
                    if not iso:
                        iso = COUNTRY_TO_ISO2.get(c.replace('.', '').strip(), '')

                if not iso:
                    # 只打印首次出现的未知国家，避免重复
                    if c not in seen_unknown_countries:
                        print(f"警告: 未找到国家 {c}（来自 {raw_country}） 的ISO代码")
                        seen_unknown_countries.add(c)
                    continue

                acc_count[iso] += 1
                if micro:
                    acc_micro[iso].add(micro)
                if change:
                    acc_changes[iso].add(change)

        map_data = []
        total_count = 0

        for iso, cnt in sorted(acc_count.items(), key=lambda x: x[1], reverse=True):
            # 获取国家中文名称
            chinese_name = iso_to_chinese_name.get(iso, iso)

            # 为前端准备两种格式的数据
            map_data.append({
                "country_code": iso,
                "country_name": chinese_name,  # 中文名称
                "original_name": iso,  # ISO代码
                "data_count": cnt,
                "top_microorganisms": list(acc_micro[iso])[:3],
                "changes": list(acc_changes[iso]),
            })
            total_count += cnt

        return jsonify({
            "success": True,
            "data": {
                "countries": map_data,
                "total_countries": len(map_data),
                "total_records": total_count,
                "timestamp": datetime.now().isoformat()
            }
        })
    except Exception as e:
        print(f"获取国家统计数据错误: {e}")
        import traceback
        traceback.print_exc()  # 打印完整的错误堆栈
        return jsonify({"success": False, "error": str(e)}), 500

def normalize_country_name(country_name):
    """标准化国家名称"""
    if not country_name:
        return ''

    # 转换为字符串并去除空格
    name = str(country_name).strip()

    # 常见国家名称标准化
    country_mapping = {
        # 美国别名
        "USA": "United States",
        "US": "United States",
        "U.S.": "United States",
        "U.S": "United States",
        "United States of America": "United States",
        "the U.S.": "United States",

        # 中国别名
        "PRC": "China",
        "PR China": "China",
        "People's Republic of China": "China",
        "China, People's Republic of": "China",

        # 英国别名
        "UK": "United Kingdom",
        "U.K.": "United Kingdom",

        # 韩国别名
        "Republic of Korea": "South Korea",
        "Korea, Republic of": "South Korea",
        "Korea (South)": "South Korea",
        "Korea South": "South Korea",
        "Korea": "South Korea",

        # 俄罗斯别名
        "Russian Federation": "Russia",
        "Russian Fed.": "Russia",

        # 其他常见别名
        "Czech Republic": "Czechia",
    }

    # 检查映射
    if name in country_mapping:
        return country_mapping[name]

    # 如果是多个国家（用分隔符分隔）
    separators = ['/', ';', '|', ',', ' and ']
    for sep in separators:
        if sep in name:
            # 取第一个国家
            first_country = name.split(sep)[0].strip()
            return normalize_country_name(first_country)

    return name

def get_country_iso_code(country_name):
    """获取国家的ISO代码"""
    if not country_name:
        return ''

    # 先尝试直接映射
    iso = COUNTRY_TO_ISO2.get(country_name.strip(), '')
    if iso:
        return iso

    # 去除点号再试
    iso = COUNTRY_TO_ISO2.get(country_name.strip().replace('.', ''), '')
    if iso:
        return iso

    # 常见国家名称标准化
    country_mapping = {
        "USA": "US",
        "U.S.": "US",
        "U.S": "US",
        "United States of America": "US",
        "the U.S.": "US",
        "PR China": "CN",
        "People's Republic of China": "CN",
        "UK": "GB",
        "U.K.": "GB",
        "Republic of Korea": "KR",
        "Korea, Republic of": "KR",
        "Russian Federation": "RU",
        "Czech Republic": "CZ",
    }

    return country_mapping.get(country_name.strip(), '')

def normalize_country(s: str) -> str:
    if not s:
        return ''
    s = s.strip()
    # 常见分隔符只取第一个
    for sep in ['/', ';', '|', ',']:
        if sep in s:
            s = s.split(sep, 1)[0].strip()
    return s


def ensure_country_column():
    """确保数据库中有 country 字段"""
    conn = get_db_connection()
    cursor = conn.cursor()

    # 检查 country 字段是否存在
    cursor.execute("PRAGMA table_info(microorganism_alzheimer)")
    columns = [col[1] for col in cursor.fetchall()]

    if 'country' not in columns:
        print("添加 country 字段到 microorganism_alzheimer 表...")
        try:
            # 添加 country 字段
            cursor.execute("ALTER TABLE microorganism_alzheimer ADD COLUMN country TEXT")
            conn.commit()
            print("✅ 成功添加 country 字段")

            # 如果有数据，可以设置一些默认值
            # 例如：cursor.execute("UPDATE microorganism_alzheimer SET country = 'China' WHERE country IS NULL")

        except Exception as e:
            print(f"❌ 添加 country 字段失败: {e}")

    conn.close()

def get_current_admin():
    """解析 JWT 并返回管理员行（Row），失败则抛异常"""
    token = get_bearer_token()
    if not token:
        raise PermissionError("未登录")

    try:
        payload = jwt.decode(token, app.config["SECRET_KEY"], algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise PermissionError("登录已过期")
    except Exception:
        raise PermissionError("token 无效")

    if payload.get("type") != "admin":
        raise PermissionError("token 类型不正确")

    admin_id = int(payload["sub"])
    conn = get_db_connection()
    admin = conn.execute("SELECT * FROM admins WHERE id = ?", (admin_id,)).fetchone()
    conn.close()

    if not admin:
        raise PermissionError("管理员不存在")
    if int(admin["is_active"]) != 1:
        raise PermissionError("账号已禁用")
    if int(payload.get("token_version", -1)) != int(admin["token_version"]):
        raise PermissionError("登录状态已失效，请重新登录")

    return admin

def get_bearer_token() -> str | None:
    auth = request.headers.get("Authorization", "")
    if not auth:
        return None
    # 支持 "Bearer xxx" 或直接传 token（兼容你旧前端）
    if auth.lower().startswith("bearer "):
        return auth.split(" ", 1)[1].strip()
    return auth.strip()



def admin_required(fn):
    """需要管理员登录"""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if request.method == "OPTIONS":
            return ("", 204)
        try:
            admin = get_current_admin()
            # 挂到 request，方便路由里用
            request.current_admin = admin
            return fn(*args, **kwargs)
        except PermissionError as e:
            return jsonify({"success": False, "error": str(e)}), 401
    return wrapper


def development_only(fn):
    """仅在开发或显式启用时开放的接口。"""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if app.config.get("ENABLE_DEV_ENDPOINTS"):
            return fn(*args, **kwargs)
        return json_error_response("该接口仅在开发环境启用", 404)
    return wrapper


def super_admin_required(fn):
    """需要总管理员"""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if request.method == "OPTIONS":
            return ("", 204)
        try:
            admin = get_current_admin()
            request.current_admin = admin
            if admin["role"] != "super_admin":
                return jsonify({"success": False, "error": "权限不足：需要总管理员"}), 403
            return fn(*args, **kwargs)
        except PermissionError as e:
            return jsonify({"success": False, "error": str(e)}), 401
    return wrapper

def check_maintenance_mode(f):
    """维护模式检查装饰器"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # 跳过OPTIONS预检请求
        if request.method == "OPTIONS":
            return f(*args, **kwargs)

        # 跳过健康检查等不需要维护模式检查的端点
        skip_paths = [
            '/api/health',
            '/api/check-maintenance',
            '/api/admin/login',
            '/api/admin/me',
            '/api/admin/dashboard/stats'
        ]

        if request.path in skip_paths:
            return f(*args, **kwargs)

        # 检查是否处于维护模式
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT value FROM settings WHERE key = 'maintenance_mode'")
            result = cursor.fetchone()
            conn.close()

            if result and result['value'].lower() == 'true':
                # 检查是否为管理员
                auth_header = request.headers.get("Authorization")
                if auth_header:
                    # 尝试验证管理员token
                    try:
                        token = get_bearer_token()
                        if token:
                            payload = jwt.decode(token, app.config["SECRET_KEY"], algorithms=["HS256"])
                            if payload.get("type") == "admin":
                                # 管理员允许访问
                                return f(*args, **kwargs)
                    except:
                        pass

                # 普通用户返回维护信息
                return jsonify({
                    'success': False,
                    'error': '系统维护中，请稍后再试',
                    'maintenance_mode': True
                }), 503

        except Exception as e:
            print(f"维护模式检查出错: {e}")
            # 出错时默认允许访问

        return f(*args, **kwargs)
    return decorated_function

def init_settings_table():
    """初始化设置表"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            key TEXT UNIQUE NOT NULL,
            value TEXT NOT NULL,
            description TEXT,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 插入默认设置
    default_settings = [
        ('site_name', 'MLGutDB', '网站名称'),
        ('site_description', '阿尔茨海默病相关肠道微生物数据库', '网站描述'),
        ('contact_email', 'admin@mlgutdb.com', '联系邮箱'),
        ('maintenance_mode', 'false', '维护模式'),
        ('default_page_size', '20', '默认每页显示数量'),
        ('auto_review_threshold', '70', '自动审核阈值'),
        ('backup_frequency', 'weekly', '备份频率'),
        ('max_file_size', '10', '最大文件大小(MB)'),
        ('enable_email', 'false', '启用邮件通知'),
        ('smtp_host', '', 'SMTP服务器'),
        ('smtp_port', '465', 'SMTP端口'),
        ('smtp_encryption', 'ssl', 'SMTP加密方式'),
        ('smtp_from', '', '发件邮箱'),
        ('smtp_username', '', 'SMTP用户名'),
        ('smtp_password', '', 'SMTP密码')
    ]

    for key, value, description in default_settings:
        cursor.execute(
            "INSERT OR IGNORE INTO settings (key, value, description) VALUES (?, ?, ?)",
            (key, value, description)
        )

    conn.commit()
    conn.close()



@app.route('/api/map/country-detail/<country_name>', methods=['GET'])
def get_country_detail(country_name):
    """获取特定国家的详细数据"""
    try:
        conn = get_db_connection()

        # 查询该国家的所有数据
        query = """
        SELECT * FROM microorganism_alzheimer
        WHERE country = ?
        ORDER BY relevance_score DESC
        LIMIT 50
        """

        results = conn.execute(query, (country_name,)).fetchall()
        conn.close()

        data = [dict(row) for row in results]

        if not data:
            return jsonify({
                'success': False,
                'error': f'没有找到 {country_name} 的数据'
            }), 404

        # 计算统计信息
        stats = {
            'total_records': len(data),
            'increased_count': sum(1 for row in data if row.get('relative_abundance_change', '').lower() in ['increase', 'increased', '上升', '增加']),
            'decreased_count': sum(1 for row in data if row.get('relative_abundance_change', '').lower() in ['decrease', 'decreased', '下降', '减少']),
            'avg_relevance_score': sum(row.get('relevance_score', 0) for row in data) / len(data) if data else 0,
            'unique_microorganisms': len(set(row.get('microorganism', '') for row in data if row.get('microorganism')))
        }

        return jsonify({
            'success': True,
            'data': {
                'country': country_name,
                'records': data,
                'statistics': stats
            }
        })

    except Exception as e:
        print(f"获取国家详情错误: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/map/global-summary', methods=['GET'])
def get_global_summary():
    """获取全球数据摘要"""
    try:
        conn = get_db_connection()

        # 获取全球统计数据
        total_query = "SELECT COUNT(*) as count FROM microorganism_alzheimer"
        total = conn.execute(total_query).fetchone()['count']

        # 有国家数据的记录数
        with_country_query = "SELECT COUNT(*) as count FROM microorganism_alzheimer WHERE country IS NOT NULL AND country != ''"
        with_country = conn.execute(with_country_query).fetchone()['count']

        # 国家分布
        country_dist_query = """
        SELECT country, COUNT(*) as count
        FROM microorganism_alzheimer
        WHERE country IS NOT NULL AND country != ''
        GROUP BY country
        ORDER BY count DESC
        LIMIT 10
        """
        top_countries = conn.execute(country_dist_query).fetchall()

        # 微生物分布
        micro_dist_query = """
        SELECT microorganism, COUNT(*) as count
        FROM microorganism_alzheimer
        WHERE microorganism IS NOT NULL AND microorganism != ''
        GROUP BY microorganism
        ORDER BY count DESC
        LIMIT 10
        """
        top_microorganisms = conn.execute(micro_dist_query).fetchall()

        # 国家数量
        country_count_query = "SELECT COUNT(DISTINCT country) as count FROM microorganism_alzheimer WHERE country IS NOT NULL AND country != ''"
        country_count_result = conn.execute(country_count_query).fetchone()
        country_count = country_count_result['count'] if country_count_result else 0

        conn.close()

        coverage_rate = (with_country / total * 100) if total > 0 else 0

        return jsonify({
            'success': True,
            'data': {
                'total_records': total,
                'records_with_country': with_country,
                'country_count': country_count,
                'coverage_rate': round(coverage_rate, 2),
                'top_countries': [{'country': row['country'], 'count': row['count']} for row in top_countries],
                'top_microorganisms': [{'microorganism': row['microorganism'], 'count': row['count']} for row in top_microorganisms],
                'timestamp': datetime.now().isoformat()
            }
        })

    except Exception as e:
        print(f"获取全球摘要错误: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/map/test', methods=['GET'])
@development_only
def test_map_api():
    """测试地图API是否正常工作"""
    try:
        conn = get_db_connection()

        # 检查是否有country字段
        cursor = conn.execute("PRAGMA table_info(microorganism_alzheimer)")
        columns = [col[1] for col in cursor.fetchall()]
        has_country = 'country' in columns

        # 检查数据统计
        total_query = "SELECT COUNT(*) as count FROM microorganism_alzheimer"
        total = conn.execute(total_query).fetchone()['count']

        country_data_query = """
        SELECT COUNT(*) as count, COUNT(DISTINCT country) as country_count
        FROM microorganism_alzheimer
        WHERE country IS NOT NULL AND country != ''
        """
        country_data = conn.execute(country_data_query).fetchone()

        conn.close()

        return jsonify({
            'success': True,
            'data': {
                'database_status': 'connected',
                'total_records': total,
                'has_country_field': has_country,
                'records_with_country': country_data['count'] if country_data else 0,
                'unique_countries': country_data['country_count'] if country_data else 0,
                'timestamp': datetime.now().isoformat()
            }
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/map/add-mock-data', methods=['POST'])
@development_only
def add_mock_country_data():
    """添加模拟国家数据用于测试"""
    try:
        conn = get_db_connection()

        # 检查是否有country字段
        cursor = conn.execute("PRAGMA table_info(microorganism_alzheimer)")
        columns = [col[1] for col in cursor.fetchall()]

        if 'country' not in columns:
            # 添加country字段
            conn.execute("ALTER TABLE microorganism_alzheimer ADD COLUMN country TEXT")
            print("✅ 已添加 country 字段")

        # 添加模拟国家数据
        countries = ['中国', '美国', '日本', '德国', '英国', '法国', '印度', '意大利', '巴西', '加拿大']
        records = conn.execute("SELECT id FROM microorganism_alzheimer LIMIT 100").fetchall()

        updated_count = 0
        for i, record in enumerate(records):
            country = countries[i % len(countries)]
            conn.execute(
                "UPDATE microorganism_alzheimer SET country = ? WHERE id = ?",
                (country, record['id'])
            )
            updated_count += 1

        if updated_count > 0:
            mark_integrated_content_stale(conn, 'country_field_updated_by_mock_data')
        conn.commit()
        conn.close()

        return jsonify({
            'success': True,
            'message': f'已为 {updated_count} 条记录添加模拟国家数据',
            'data': {
                'updated_count': updated_count,
                'countries_used': countries
            }
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/map/routes', methods=['GET'])
@development_only
def list_map_routes():
    """列出所有地图相关API路由"""
    routes = []
    for rule in app.url_map.iter_rules():
        if '/api/map/' in rule.rule:
            routes.append({
                'route': rule.rule,
                'methods': list(rule.methods)
            })

    return jsonify({
        'success': True,
        'data': routes
    })

@app.route('/api/map/update-country', methods=['POST'])
@admin_required
def update_country_field():
    """手动更新国家字段（如果需要）"""
    try:
        data = request.get_json()
        record_id = data.get('id')
        country = data.get('country')

        if not record_id or not country:
            return jsonify({'success': False, 'error': '缺少ID或国家名称'}), 400

        conn = get_db_connection()
        conn.execute(
            "UPDATE microorganism_alzheimer SET country = ? WHERE id = ?",
            (country, record_id)
        )
        mark_integrated_content_stale(conn, 'country_field_updated')
        conn.commit()
        conn.close()

        return jsonify({
            'success': True,
            'message': f'已更新记录 {record_id} 的国家为 {country}'
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# 辅助函数
def get_country_code(country_name):
    """根据国家名称获取国家代码"""
    country_code_map = {
        # 英文国家名
        'China': 'CN', 'United States': 'US', 'Japan': 'JP', 'Germany': 'DE',
        'United Kingdom': 'GB', 'France': 'FR', 'India': 'IN', 'Italy': 'IT',
        'Brazil': 'BR', 'Canada': 'CA', 'South Korea': 'KR', 'Australia': 'AU',
        'Russia': 'RU', 'Spain': 'ES', 'Mexico': 'MX', 'Indonesia': 'ID',
        'Netherlands': 'NL', 'Saudi Arabia': 'SA', 'Turkey': 'TR', 'Switzerland': 'CH',
        'Sweden': 'SE', 'Argentina': 'AR', 'Poland': 'PL', 'Belgium': 'BE',
        'Norway': 'NO', 'Austria': 'AT', 'United Arab Emirates': 'AE', 'Singapore': 'SG',
        'Malaysia': 'MY', 'Denmark': 'DK', 'Finland': 'FI', 'Thailand': 'TH',
        'Ireland': 'IE', 'South Africa': 'ZA', 'Portugal': 'PT', 'Israel': 'IL',
        'Czech Republic': 'CZ', 'Greece': 'GR', 'Hungary': 'HU', 'Romania': 'RO',
        'Chile': 'CL', 'Pakistan': 'PK', 'Philippines': 'PH', 'Colombia': 'CO',
        'Vietnam': 'VN', 'Nigeria': 'NG', 'Egypt': 'EG', 'Bangladesh': 'BD',
        'Peru': 'PE', 'Morocco': 'MA',

        # 中文国家名
        '中国': 'CN', '美国': 'US', '日本': 'JP', '德国': 'DE',
        '英国': 'GB', '法国': 'FR', '印度': 'IN', '意大利': 'IT',
        '巴西': 'BR', '加拿大': 'CA', '韩国': 'KR', '澳大利亚': 'AU',
        '俄罗斯': 'RU', '西班牙': 'ES', '墨西哥': 'MX', '印度尼西亚': 'ID',
        '荷兰': 'NL', '沙特阿拉伯': 'SA', '土耳其': 'TR', '瑞士': 'CH',
        '瑞典': 'SE', '阿根廷': 'AR', '波兰': 'PL', '比利时': 'BE',
        '挪威': 'NO', '奥地利': 'AT', '阿拉伯联合酋长国': 'AE', '新加坡': 'SG',
        '马来西亚': 'MY', '丹麦': 'DK', '芬兰': 'FI', '泰国': 'TH',
        '爱尔兰': 'IE', '南非': 'ZA', '葡萄牙': 'PT', '以色列': 'IL',
        '捷克': 'CZ', '希腊': 'GR', '匈牙利': 'HU', '罗马尼亚': 'RO',
        '智利': 'CL', '巴基斯坦': 'PK', '菲律宾': 'PH', '哥伦比亚': 'CO',
        '越南': 'VN', '尼日利亚': 'NG', '埃及': 'EG', '孟加拉国': 'BD',
        '秘鲁': 'PE', '摩洛哥': 'MA'
    }

    return country_code_map.get(country_name, 'XX')

@app.route('/api/check-maintenance', methods=['GET'])
def check_maintenance():
    """检查系统是否处于维护模式"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT value FROM settings WHERE key = 'maintenance_mode'")
        result = cursor.fetchone()
        conn.close()

        is_maintenance = result and result['value'].lower() == 'true'

        return jsonify({
            'success': True,
            'maintenance_mode': is_maintenance,
            'message': '系统维护中' if is_maintenance else '系统正常运行'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/admin/settings', methods=['GET', 'POST'])
@super_admin_required
def admin_settings():
    """获取或保存系统设置"""
    try:
        if request.method == 'GET':
            # 从数据库读取所有设置
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT key, value FROM settings")
            settings_dict = {row['key']: row['value'] for row in cursor.fetchall()}
            conn.close()

            # 转换为前端需要的格式
            maintenance_mode = settings_dict.get('maintenance_mode', 'false').lower() == 'true'
            enable_email = settings_dict.get('enable_email', 'false').lower() == 'true'

            return jsonify({
                'success': True,
                'data': {
                    'basic': {
                        'siteName': settings_dict.get('site_name', 'MLGutDB'),
                        'siteDescription': settings_dict.get('site_description', '阿尔茨海默病相关肠道微生物数据库'),
                        'contactEmail': settings_dict.get('contact_email', 'admin@mlgutdb.com'),
                        'icpNumber': '',
                        'maintenanceMode': maintenance_mode
                    },
                    'data': {
                        'defaultPageSize': int(settings_dict.get('default_page_size', 20)),
                        'autoReviewThreshold': int(settings_dict.get('auto_review_threshold', 70)),
                        'backupFrequency': settings_dict.get('backup_frequency', 'weekly'),
                        'allowedFileTypes': ['csv', 'xlsx'],
                        'maxFileSize': int(settings_dict.get('max_file_size', 10))
                    },
                    'notifications': {
                        'enableEmail': enable_email,
                        'smtpHost': settings_dict.get('smtp_host', ''),
                        'smtpPort': int(settings_dict.get('smtp_port', 465)),
                        'smtpEncryption': settings_dict.get('smtp_encryption', 'ssl'),
                        'smtpFrom': settings_dict.get('smtp_from', ''),
                        'smtpUsername': settings_dict.get('smtp_username', ''),
                        'smtpPassword': settings_dict.get('smtp_password', '')
                    }
                }
            })

        elif request.method == 'POST':
            # 保存设置到数据库
            data = request.get_json()

            # 映射前端字段到数据库字段
            field_mapping = {
                'basic.siteName': 'site_name',
                'basic.siteDescription': 'site_description',
                'basic.contactEmail': 'contact_email',
                'basic.maintenanceMode': 'maintenance_mode',
                'data.defaultPageSize': 'default_page_size',
                'data.autoReviewThreshold': 'auto_review_threshold',
                'data.backupFrequency': 'backup_frequency',
                'data.maxFileSize': 'max_file_size',
                'notifications.enableEmail': 'enable_email',
                'notifications.smtpHost': 'smtp_host',
                'notifications.smtpPort': 'smtp_port',
                'notifications.smtpEncryption': 'smtp_encryption',
                'notifications.smtpFrom': 'smtp_from',
                'notifications.smtpUsername': 'smtp_username',
                'notifications.smtpPassword': 'smtp_password'
            }

            conn = get_db_connection()
            cursor = conn.cursor()

            for frontend_key, db_key in field_mapping.items():
                # 从嵌套的字典中获取值
                keys = frontend_key.split('.')
                value = data
                try:
                    for key in keys:
                        value = value[key]

                    # 转换布尔值为字符串
                    if isinstance(value, bool):
                        value = 'true' if value else 'false'
                    else:
                        value = str(value)

                    cursor.execute(
                        "INSERT OR REPLACE INTO settings (key, value, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP)",
                        (db_key, value)
                    )
                except (KeyError, TypeError):
                    continue

            conn.commit()
            conn.close()

            return jsonify({
                'success': True,
                'message': '设置保存成功'
            })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/admin/users', methods=['GET', 'POST', 'PUT', 'DELETE'])
@admin_required
def admin_users():
    try:
        current = request.current_admin
        conn = get_db_connection()

        if request.method == 'GET':
            admins = conn.execute(
                'SELECT id, username, email, name, role, is_active, last_login_at, created_at FROM admins ORDER BY created_at DESC'
            ).fetchall()
            conn.close()

            # 转换为前端需要的格式
            admin_list = []
            for admin in admins:
                admin_dict = dict(admin)
                # 映射角色名称给前端
                if admin_dict['role'] == 'super_admin':
                    admin_dict['role'] = 'admin'
                elif admin_dict['role'] == 'assistant_admin':
                    admin_dict['role'] = 'reviewer'
                admin_list.append(admin_dict)

            return jsonify({'success': True, 'data': admin_list})

        # 下面三种操作：必须 super_admin
        if current["role"] != "super_admin":
            conn.close()
            return jsonify({"success": False, "error": "权限不足：需要总管理员"}), 403

        if request.method == 'POST':
            data = request.get_json() or {}
            username = (data.get("username") or "").strip()
            password = data.get("password") or ""
            email = (data.get("email") or "").strip()
            name = (data.get("name") or "").strip()
            role = (data.get("role") or "reviewer").strip()

            # 映射前端角色到后端角色
            if role == "admin":
                backend_role = "super_admin"
            elif role == "reviewer":
                backend_role = "assistant_admin"
            else:
                return jsonify({"success": False, "error": "role 必须是 admin 或 reviewer"}), 400

            required_fields = {"username": username, "password": password, "email": email}
            for k, v in required_fields.items():
                if not v:
                    conn.close()
                    return jsonify({'success': False, 'error': f'缺少必填字段: {k}'}), 400

            if len(password) < 8:
                conn.close()
                return jsonify({'success': False, 'error': '密码至少 8 位'}), 400

            existing = conn.execute('SELECT id FROM admins WHERE username = ?', (username,)).fetchone()
            if existing:
                conn.close()
                return jsonify({'success': False, 'error': '用户名已存在'}), 400

            conn.execute('''
                INSERT INTO admins (username, password, email, name, role, is_active, token_version)
                VALUES (?, ?, ?, ?, ?, 1, 0)
            ''', (username, generate_password_hash(password), email, name, backend_role))
            conn.commit()
            new_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
            conn.close()

            return jsonify({'success': True, 'data': {'id': new_id}, 'message': '管理员创建成功'})

        if request.method == 'PUT':
            data = request.get_json() or {}
            user_id = data.get('id')
            if not user_id:
                conn.close()
                return jsonify({'success': False, 'error': '缺少用户ID'}), 400

            target = conn.execute("SELECT * FROM admins WHERE id = ?", (user_id,)).fetchone()
            if not target:
                conn.close()
                return jsonify({'success': False, 'error': '管理员不存在'}), 404

            # 防止把最后一个 super_admin 搞没（可选但推荐）
            if target["role"] == "super_admin" and data.get("is_active") == 0:
                super_count = conn.execute("SELECT COUNT(*) AS c FROM admins WHERE role='super_admin' AND is_active=1").fetchone()["c"]
                if super_count <= 1:
                    conn.close()
                    return jsonify({"success": False, "error": "不能禁用最后一个总管理员"}), 400

            updates = []
            values = []

            for field in ['email', 'name', 'is_active']:
                if field in data:
                    updates.append(f"{field} = ?")
                    values.append(data[field])

            # 处理角色字段
            if 'role' in data:
                # 映射前端角色到后端角色
                if data['role'] == "admin":
                    backend_role = "super_admin"
                elif data['role'] == "reviewer":
                    backend_role = "assistant_admin"
                else:
                    conn.close()
                    return jsonify({"success": False, "error": "role 必须是 admin 或 reviewer"}), 400

                updates.append("role = ?")
                values.append(backend_role)

            # 如果要重置密码：更新密码 + token_version +1 强制失效
            if data.get('password'):
                if len(data['password']) < 8:
                    conn.close()
                    return jsonify({'success': False, 'error': '密码至少 8 位'}), 400
                updates.append("password = ?")
                values.append(generate_password_hash(data['password']))
                updates.append("token_version = token_version + 1")

            if not updates:
                conn.close()
                return jsonify({"success": False, "error": "没有可更新字段"}), 400

            values.append(user_id)
            query = f"UPDATE admins SET {', '.join(updates)} WHERE id = ?"
            conn.execute(query, values)
            conn.commit()
            conn.close()
            return jsonify({'success': True, 'message': '管理员更新成功'})

        if request.method == 'DELETE':
            user_id = request.args.get('id')
            if not user_id:
                conn.close()
                return jsonify({'success': False, 'error': '缺少用户ID'}), 400

            target = conn.execute("SELECT * FROM admins WHERE id = ?", (user_id,)).fetchone()
            if not target:
                conn.close()
                return jsonify({"success": False, "error": "管理员不存在"}), 404

            # 防止删最后一个 super_admin
            if target["role"] == "super_admin":
                super_count = conn.execute("SELECT COUNT(*) AS c FROM admins WHERE role='super_admin'").fetchone()["c"]
                if super_count <= 1:
                    conn.close()
                    return jsonify({"success": False, "error": "不能删除最后一个总管理员"}), 400

            conn.execute('DELETE FROM admins WHERE id = ?', (user_id,))
            conn.commit()
            conn.close()
            return jsonify({'success': True, 'message': '管理员删除成功'})

    except Exception as e:
        try:
            conn.close()
        except:
            pass
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/admin/system-info', methods=['GET'])
@admin_required
def system_info():
    """获取系统信息"""
    try:

        conn = get_db_connection()

        # 数据记录数
        record_count = conn.execute(
            'SELECT COUNT(*) as count FROM microorganism_alzheimer'
        ).fetchone()['count']

        # 提交记录数
        submission_count = conn.execute(
            'SELECT COUNT(*) as count FROM submissions'
        ).fetchone()['count']

        # 管理员数量
        admin_count = conn.execute(
            'SELECT COUNT(*) as count FROM admins'
        ).fetchone()['count']

        # 数据库文件大小
        import os
        db_size = os.path.getsize(DATABASE_PATH) if os.path.exists(DATABASE_PATH) else 0

        conn.close()

        return jsonify({
            'success': True,
            'data': {
                'databaseSize': f"{db_size / 1024 / 1024:.2f} MB",
                'recordCount': record_count,
                'submissionCount': submission_count,
                'adminCount': admin_count,
                'serverTime': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/admin/dashboard/stats', methods=['GET'])
@admin_required
def get_dashboard_stats():
    """获取仪表盘统计数据"""
    try:

        conn = get_db_connection()

        # 待审核提交数量
        pending_count = conn.execute(
            "SELECT COUNT(*) as count FROM submissions WHERE status = 'pending'"
        ).fetchone()['count']

        # 总数据记录数
        total_records = conn.execute(
            "SELECT COUNT(*) as count FROM microorganism_alzheimer"
        ).fetchone()['count']

        # 今日提交数量
        today_count = conn.execute("""
            SELECT COUNT(*) as count FROM submissions
            WHERE DATE(submit_time) = DATE('now')
        """).fetchone()['count']

        # 总提交用户数
        total_submitters = conn.execute("""
            SELECT COUNT(DISTINCT submitter_email) as count FROM submissions
        """).fetchone()['count']

        conn.close()

        return jsonify({
            'success': True,
            'data': {
                'pendingSubmissions': pending_count,
                'totalRecords': total_records,
                'todaySubmissions': today_count,
                'totalSubmitters': total_submitters
            }
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/admin/submissions/all', methods=['GET'])
@admin_required
def get_all_submissions():
    """获取所有提交记录（带筛选）"""
    try:
        # 获取筛选参数
        status = request.args.get('status')
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 20, type=int)

        conn = get_db_connection()

        # 构建查询
        query = "SELECT * FROM submissions WHERE 1=1"
        params = []

        if status:
            query += " AND status = ?"
            params.append(status)

        if start_date:
            query += " AND DATE(submit_time) >= ?"
            params.append(start_date)

        if end_date:
            query += " AND DATE(submit_time) <= ?"
            params.append(end_date)

        # 获取总数
        count_query = f"SELECT COUNT(*) as count FROM ({query})"
        total = conn.execute(count_query, params).fetchone()['count']

        # 添加排序和分页
        query += " ORDER BY submit_time DESC LIMIT ? OFFSET ?"
        offset = (page - 1) * page_size
        params.extend([page_size, offset])

        submissions = conn.execute(query, params).fetchall()
        conn.close()

        return jsonify({
            'success': True,
            'data': [dict(row) for row in submissions],
            'pagination': {
                'total': total,
                'page': page,
                'page_size': page_size,
                'total_pages': (total + page_size - 1) // page_size
            }
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# 统一追加基础响应头
@app.after_request
def after_request(response):
    origin = request.headers.get("Origin")
    if is_origin_allowed(origin):
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Vary"] = "Origin"

    response.headers["Access-Control-Allow-Headers"] = "Content-Type,Authorization,X-Requested-With"
    response.headers["Access-Control-Allow-Methods"] = "GET,PUT,POST,DELETE,OPTIONS"
    response.headers["Access-Control-Allow-Credentials"] = "true"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.errorhandler(404)
def handle_not_found(error):
    if request.path.startswith('/api/'):
        return json_error_response('接口不存在', 404)
    return error


@app.errorhandler(405)
def handle_method_not_allowed(error):
    if request.path.startswith('/api/'):
        return json_error_response('请求方法不被允许', 405)
    return error


@app.errorhandler(413)
def handle_request_too_large(error):
    if request.path.startswith('/api/'):
        return json_error_response('上传文件超过大小限制', 413)
    return error


@app.errorhandler(Exception)
def handle_unexpected_error(error):
    if isinstance(error, HTTPException):
        return error

    app.logger.exception("Unhandled exception on %s", request.path)
    if request.path.startswith('/api/'):
        message = str(error) if app.config.get("DEBUG") else '服务器内部错误'
        return json_error_response(message, 500)
    return "Internal Server Error", 500

def get_db_connection():
    """获取数据库连接（解决 SQLite database is locked）"""
    if not os.path.exists(DATABASE_PATH):
        raise FileNotFoundError(f"数据库文件不存在: {DATABASE_PATH}")

    # timeout: 等待锁释放（秒）
    conn = sqlite3.connect(
        DATABASE_PATH,
        timeout=30,
        check_same_thread=False
    )
    conn.row_factory = sqlite3.Row

    # ✅ 关键：WAL + busy_timeout（减少写锁冲突）
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA busy_timeout=30000;")  # 毫秒

    return conn


def ensure_curated_tables():
    """确保基于底层数据库的派生表与统计缓存保持最新。"""
    with CURATED_REFRESH_LOCK:
        conn = get_db_connection()
        try:
            return ensure_integrated_content_current(conn)
        finally:
            conn.close()


def curated_data_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        ensure_curated_tables()
        return view_func(*args, **kwargs)

    return wrapped


def allowed_file(filename: str) -> bool:
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS

def _now_ts() -> int:
    return int(time.time())

def issue_admin_jwt(admin_row: sqlite3.Row) -> str:
    """签发管理员 JWT"""
    exp = datetime.utcnow() + timedelta(hours=app.config["JWT_EXPIRES_HOURS"])
    payload = {
        "sub": str(admin_row["id"]),
        "username": admin_row["username"],
        "role": admin_row["role"],
        "token_version": int(admin_row["token_version"]),
        "iat": _now_ts(),
        "exp": int(exp.timestamp()),
        "type": "admin",
    }
    return jwt.encode(payload, app.config["SECRET_KEY"], algorithm="HS256")



def execute_query(query, params=()):
    """执行查询并返回结果"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query, params)

        if query.strip().upper().startswith('SELECT'):
            results = cursor.fetchall()
            return [dict(row) for row in results]
        else:
            conn.commit()
            return cursor.lastrowid
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

@app.route('/')
def home():
    frontend_url = os.environ.get("MLGUTDB_FRONTEND_URL", "http://127.0.0.1:8080").strip()
    api_url = request.host_url.rstrip("/")
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>MLGutDB API 服务器</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }
            .container { max-width: 800px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
            h1 { color: #333; border-bottom: 2px solid #667eea; padding-bottom: 10px; }
            .api-list { list-style: none; padding: 0; }
            .api-list li { margin: 15px 0; padding: 15px; background: #f8f9fa; border-radius: 5px; border-left: 4px solid #667eea; }
            .api-list a { color: #667eea; text-decoration: none; font-weight: bold; }
            .api-list a:hover { text-decoration: underline; }
            .description { color: #666; font-size: 14px; margin-top: 5px; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🧬 MLGutDB API 服务器</h1>
            <p>阿尔茨海默病相关微生物数据库后端服务</p>

            <h2>🔗 可用的 API 端点：</h2>
            <ul class="api-list">
                <li>
                    <a href="/api/health" target="_blank">/api/health</a>
                    <div class="description">健康检查 - 验证服务器和数据库连接状态</div>
                </li>
                <li>
                    <a href="/api/database/info" target="_blank">/api/database/info</a>
                    <div class="description">数据库信息 - 查看数据库结构和表信息</div>
                </li>
                <li>
                    <a href="/api/microorganisms" target="_blank">/api/microorganisms</a>
                    <div class="description">微生物数据 - 获取所有微生物记录（支持分页和筛选）</div>
                </li>
                <li>
                    <a href="/api/search/microorganisms?q=bacteroides" target="_blank">/api/search/microorganisms?q=bacteroides</a>
                    <div class="description">搜索功能 - 按关键词搜索微生物记录</div>
                </li>
            </ul>

            <h2>🌐 访问说明：</h2>
            <p>其他设备可以通过以下地址访问：</p>
            <ul>
                <li>前端应用: """ + frontend_url + """</li>
                <li>API服务: """ + api_url + """</li>
            </ul>

            <h2>📚 API 文档：</h2>
            <p>所有 API 都返回 JSON 格式数据，支持 GET、POST、PUT、DELETE 方法</p>
        </div>
    </body>
    </html>
    """

# 健康检查路由
@app.route('/api/health', methods=['GET'])
def health_check():
    """健康检查端点"""
    try:
        conn = get_db_connection()
        # 测试查询 microorganism_alzheimer 表
        conn.execute('SELECT 1 FROM microorganism_alzheimer LIMIT 1')
        conn.close()
        return jsonify({
            'status': 'healthy',
            'database': 'connected',
            'database_file': 'mlgut.db',
            'table': 'microorganism_alzheimer accessible',
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'database': 'disconnected',
            'error': str(e)
        }), 500

# 数据库信息路由
@app.route('/api/database/info', methods=['GET'])
def get_database_info():
    """获取数据库信息"""
    try:
        conn = get_db_connection()

        # 获取表结构信息
        tables = conn.execute("""
            SELECT name FROM sqlite_master
            WHERE type='table' AND name NOT LIKE 'sqlite_%'
        """).fetchall()

        # 获取 microorganism_alzheimer 表的列信息
        columns = conn.execute("PRAGMA table_info(microorganism_alzheimer)").fetchall()

        # 获取记录数
        record_count = conn.execute("SELECT COUNT(*) as count FROM microorganism_alzheimer").fetchone()['count']

        conn.close()

        return jsonify({
            'success': True,
            'data': {
                'database_name': 'main',
                'database_file': 'mlgut.db',
                'tables': [table['name'] for table in tables],
                'columns': [{'name': col['name'], 'type': col['type']} for col in columns],
                'total_records': record_count,
                'file_exists': os.path.exists(DATABASE_PATH),
                'file_size': os.path.getsize(DATABASE_PATH) if os.path.exists(DATABASE_PATH) else 0
            }
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/microorganisms', methods=['GET', 'POST'])
@check_maintenance_mode
def microorganisms():
    """获取微生物列表或创建新记录"""
    if request.method == 'GET':
        return get_microorganisms()
    elif request.method == 'POST':
        return create_microorganism()

def get_microorganisms():
    """获取微生物数据列表"""
    try:
        # 获取查询参数
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 20, type=int)
        microorganism = request.args.get('microorganism', '')
        change_direction = request.args.get('relative_abundance_change', '')
        significance = request.args.get('significance_level', '')
        evidence = request.args.get('experimental_evidence', '')
        min_score = request.args.get('min_score', 0, type=float)
        sort_by = request.args.get('sort_by', 'relevance_score')
        sort_order = request.args.get('sort_order', 'descending')

        allowed_sort_columns = {
            'microorganism': 'microorganism',
            'relevance_score': 'relevance_score',
            'relative_abundance_change': 'relative_abundance_change',
            'significance_level': 'significance_level',
            'created_at': 'created_at',
            'country': 'country',
        }
        order_sql = 'ASC' if sort_order == 'ascending' else 'DESC'
        sort_column = allowed_sort_columns.get(sort_by, 'relevance_score')

        # 构建基础查询
        base_query = """
        SELECT
            id, microorganism, microorganism_id, relative_abundance_change,
            pubmed_id, relevance_score, main_pathway, main_metabolite,
            experimental_evidence, significance_level, fold_change,
            p_value, created_at, doi_url,country
        FROM microorganism_alzheimer
        WHERE 1=1
        """

        params = []

        # 添加筛选条件
        if microorganism:
            base_query += " AND microorganism LIKE ?"
            params.append(f'%{microorganism}%')

        if change_direction:
            base_query += " AND relative_abundance_change = ?"
            params.append(change_direction)

        if significance:
            base_query += " AND significance_level = ?"
            params.append(significance)

        if evidence:
            base_query += " AND experimental_evidence = ?"
            params.append(evidence)

        if min_score > 0:
            base_query += " AND relevance_score >= ?"
            params.append(min_score)

        # 获取总数
        count_query = f"SELECT COUNT(*) as total FROM ({base_query})"
        conn = get_db_connection()
        total_result = conn.execute(count_query, params).fetchone()
        total = total_result['total'] if total_result else 0

        # 添加分页和排序
        if page_size <= 0:
            final_query = base_query + f" ORDER BY {sort_column} {order_sql}, id ASC"
        else:
            offset = (page - 1) * page_size
            final_query = base_query + f" ORDER BY {sort_column} {order_sql}, id ASC LIMIT ? OFFSET ?"
            params.extend([page_size, offset])

        # 执行查询
        microorganisms = conn.execute(final_query, params).fetchall()
        conn.close()

        result = [dict(row) for row in microorganisms]

        return jsonify({
            'success': True,
            'data': result,
            'pagination': {
                'total': total,
                'page': page,
                'page_size': page_size,
                'total_pages': 1 if page_size <= 0 else (total + page_size - 1) // page_size
            }
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/microorganisms/<int:id>', methods=['GET', 'PUT', 'DELETE'])
@check_maintenance_mode
def microorganism_detail(id):
    """获取、更新或删除单个微生物记录"""
    if request.method == 'GET':
        return get_microorganism_detail(id)
    elif request.method == 'PUT':
        return update_microorganism(id)
    elif request.method == 'DELETE':
        return delete_microorganism(id)

def get_microorganism_detail(id):
    """获取单个微生物的详细信息"""
    try:
        conn = get_db_connection()
        microorganism = conn.execute(
            'SELECT * FROM microorganism_alzheimer WHERE id = ?', (id,)
        ).fetchone()
        conn.close()

        if microorganism is None:
            return jsonify({
                'success': False,
                'error': '微生物记录不存在'
            }), 404

        return jsonify({
            'success': True,
            'data': dict(microorganism)
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/microorganisms/<int:id>/enrichment', methods=['GET'])
@check_maintenance_mode
@curated_data_required
def microorganism_enrichment(id):
    """获取单条记录对应的标准化索引和官方交集信息。"""
    try:
        conn = get_db_connection()
        ensure_integrated_schema(conn)
        row = conn.execute(
            'SELECT microorganism FROM microorganism_alzheimer WHERE id = ?',
            (id,)
        ).fetchone()
        if row:
            refresh_sequence_summary_for_original_name(conn, row['microorganism'])
        data = get_record_enrichment(conn, id)
        conn.close()

        if data is None:
            return jsonify({
                'success': False,
                'error': '微生物记录不存在'
            }), 404

        return jsonify(sanitize_for_json({
            'success': True,
            'data': data
        }))
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/microorganism-profile', methods=['GET'])
@check_maintenance_mode
@curated_data_required
def microorganism_profile():
    """按微生物名称获取标准化详情、特征档案和支持记录。"""
    try:
        original_name = (request.args.get('name') or '').strip()
        if not original_name:
            return jsonify({
                'success': False,
                'error': '缺少微生物名称参数'
            }), 400

        conn = get_db_connection()
        ensure_integrated_schema(conn)
        refresh_sequence_summary_for_original_name(conn, original_name)
        data = get_microorganism_profile(conn, original_name)
        conn.close()

        if not data.get('profile') and not data.get('index'):
            return jsonify({
                'success': False,
                'error': '未找到该微生物的详情档案'
            }), 404

        return jsonify(sanitize_for_json({
            'success': True,
            'data': data
        }))
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

def create_microorganism():
    """创建新的微生物记录"""
    try:
        data = request.get_json()
        # 定义所有允许的字段，包括 doi_url
        allowed_fields = [
            'microorganism', 'microorganism_id', 'relative_abundance_change',
            'pubmed_id', 'relevance_score', 'main_pathway', 'main_metabolite',
            'experimental_evidence', 'significance_level', 'fold_change',
            'p_value', 'doi_url','country'
        ]
        required_fields = ['microorganism', 'microorganism_id', 'relative_abundance_change']
        for field in required_fields:
            if field not in data or not data[field]:
                return jsonify({
                    'success': False,
                    'error': f'缺少必填字段: {field}'
                }), 400

        conn = get_db_connection()
        cursor = conn.cursor()

        # 构建插入语句
        fields = []
        values = []
        placeholders = []

        for field, value in data.items():
            fields.append(field)
            values.append(value)
            placeholders.append('?')

        query = f"INSERT INTO microorganism_alzheimer ({', '.join(fields)}) VALUES ({', '.join(placeholders)})"

        cursor.execute(query, values)
        mark_integrated_content_stale(conn, 'microorganism_record_created')
        conn.commit()
        new_id = cursor.lastrowid
        conn.close()

        return jsonify({
            'success': True,
            'data': {'id': new_id},
            'message': '记录创建成功'
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

def update_microorganism(id):
    """更新微生物记录"""
    try:
        data = request.get_json()

        conn = get_db_connection()

        # 检查记录是否存在
        existing = conn.execute(
            'SELECT id FROM microorganism_alzheimer WHERE id = ?', (id,)
        ).fetchone()

        if not existing:
            conn.close()
            return jsonify({
                'success': False,
                'error': '记录不存在'
            }), 404

        # 构建更新语句
        updates = []
        values = []

        for field, value in data.items():
            if field != 'id':  # 不更新ID
                updates.append(f"{field} = ?")
                values.append(value)

        values.append(id)  # WHERE 条件

        query = f"UPDATE microorganism_alzheimer SET {', '.join(updates)} WHERE id = ?"

        conn.execute(query, values)
        mark_integrated_content_stale(conn, 'microorganism_record_updated')
        conn.commit()
        conn.close()

        return jsonify({
            'success': True,
            'message': '记录更新成功'
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

def delete_microorganism(id):
    """删除微生物记录"""
    try:
        conn = get_db_connection()

        # 检查记录是否存在
        existing = conn.execute(
            'SELECT id FROM microorganism_alzheimer WHERE id = ?', (id,)
        ).fetchone()

        if not existing:
            conn.close()
            return jsonify({
                'success': False,
                'error': '记录不存在'
            }), 404

        conn.execute('DELETE FROM microorganism_alzheimer WHERE id = ?', (id,))
        mark_integrated_content_stale(conn, 'microorganism_record_deleted')
        conn.commit()
        conn.close()

        return jsonify({
            'success': True,
            'message': '记录删除成功'
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# 批量操作
@app.route('/api/microorganisms/batch', methods=['POST', 'DELETE'])
@check_maintenance_mode
def batch_operations():
    """批量操作"""
    if request.method == 'POST':
        return batch_create()
    elif request.method == 'DELETE':
        return batch_delete()

def batch_create():
    """批量创建记录"""
    try:
        data = request.get_json()
        records = data.get('records', [])

        if not records:
            return jsonify({
                'success': False,
                'error': '没有提供记录数据'
            }), 400

        conn = get_db_connection()
        cursor = conn.cursor()

        success_count = 0
        errors = []

        for i, record in enumerate(records):
            try:
                required_fields = ['microorganism', 'microorganism_id', 'relative_abundance_change']
                for field in required_fields:
                    if field not in record or not record[field]:
                        errors.append(f'记录 {i+1}: 缺少必填字段 {field}')
                        continue

                fields = list(record.keys())
                values = list(record.values())
                placeholders = ['?' for _ in fields]

                query = f"INSERT INTO microorganism_alzheimer ({', '.join(fields)}) VALUES ({', '.join(placeholders)})"
                cursor.execute(query, values)
                success_count += 1

            except Exception as e:
                errors.append(f'记录 {i+1}: {str(e)}')

        if success_count > 0:
            mark_integrated_content_stale(conn, 'microorganism_batch_created')
        conn.commit()
        conn.close()

        return jsonify({
            'success': True,
            'data': {
                'success_count': success_count,
                'error_count': len(errors),
                'errors': errors
            },
            'message': f'成功创建 {success_count} 条记录，失败 {len(errors)} 条'
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

def batch_delete():
    """批量删除记录"""
    try:
        data = request.get_json()
        ids = data.get('ids', [])

        if not ids:
            return jsonify({
                'success': False,
                'error': '没有提供要删除的ID'
            }), 400

        conn = get_db_connection()

        # 使用 IN 语句批量删除
        placeholders = ','.join('?' for _ in ids)
        query = f"DELETE FROM microorganism_alzheimer WHERE id IN ({placeholders})"

        result = conn.execute(query, ids)
        if result.rowcount:
            mark_integrated_content_stale(conn, 'microorganism_batch_deleted')
        conn.commit()
        conn.close()

        return jsonify({
            'success': True,
            'data': {
                'deleted_count': result.rowcount
            },
            'message': f'成功删除 {result.rowcount} 条记录'
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/search/microorganisms', methods=['GET'])
@check_maintenance_mode
def search_microorganisms():
    """专门为搜索页面提供的搜索接口"""
    try:
        # 获取查询参数
        query = request.args.get('q', '')  # 搜索关键词
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 20, type=int)

        print(f"搜索请求 - 关键词: {query}, 页码: {page}, 页大小: {page_size}")

        # 构建基础查询 - 搜索多个字段
        base_query = """
        SELECT
            id, microorganism, microorganism_id, relative_abundance_change,
            pubmed_id, relevance_score, main_pathway, main_metabolite,
            experimental_evidence, significance_level, fold_change,
            p_value, created_at, doi_url,country
        FROM microorganism_alzheimer
        WHERE 1=1
        """

        params = []

        # 添加搜索条件 - 搜索多个字段
        if query:
            base_query += """
                AND (microorganism LIKE ?
                     OR microorganism_id LIKE ?
                     OR main_pathway LIKE ?
                     OR main_metabolite LIKE ?)
            """
            search_pattern = f'%{query}%'
            params.extend([search_pattern, search_pattern, search_pattern, search_pattern])
            print(f"搜索模式: {search_pattern}")

        # 获取总数
        count_query = f"SELECT COUNT(*) as total FROM ({base_query})"
        conn = get_db_connection()
        total_result = conn.execute(count_query, params).fetchone()
        total = total_result['total'] if total_result else 0

        print(f"搜索到总记录数: {total}")

        # 添加分页和排序
        offset = (page - 1) * page_size
        final_query = base_query + " ORDER BY relevance_score DESC LIMIT ? OFFSET ?"
        params.extend([page_size, offset])

        # 执行查询
        microorganisms = conn.execute(final_query, params).fetchall()
        conn.close()

        result = [dict(row) for row in microorganisms]
        print(f"返回搜索结果条数: {len(result)}")

        return jsonify({
            'success': True,
            'data': result,
            'pagination': {
                'total': total,
                'page': page,
                'page_size': page_size,
                'total_pages': (total + page_size - 1) // page_size
            }
        })

    except Exception as e:
        print(f"搜索错误: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

def get_local_ip():
    """获取本机IP地址"""
    try:
        # 方法1: 通过连接外部服务获取IP
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        try:
            # 方法2: 获取主机名
            hostname = socket.gethostname()
            ip = socket.gethostbyname(hostname)
            return ip
        except:
            return "无法获取IP"
def ensure_column(conn, table: str, col: str, col_ddl: str):
    """如果列不存在则添加。SQLite 用 PRAGMA table_info 检查。"""
    cols = conn.execute(f"PRAGMA table_info({table})").fetchall()
    colnames = {c["name"] for c in cols}
    if col not in colnames:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {col_ddl}")

def maybe_hash_plaintext_passwords(conn):
    """把历史明文密码升级为 hash（如果已经是 hash 则跳过）"""
    admins = conn.execute("SELECT id, password FROM admins").fetchall()
    for a in admins:
        pw = (a["password"] or "").strip()

        # ✅ 只要是 werkzeug 的 hash 前缀，就认为已经是 hash，不再二次加密
        if pw.startswith(("pbkdf2:", "scrypt:", "argon2:")):
            continue

        # 否则视为明文，升级为 hash
        conn.execute(
            "UPDATE admins SET password = ? WHERE id = ?",
            (generate_password_hash(pw), a["id"])
        )

# 添加管理员表
def init_admin_table():
    """初始化/迁移管理员表"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,              -- 存 hash（兼容原字段名）
            email TEXT NOT NULL,
            name TEXT,
            role TEXT DEFAULT 'assistant_admin', -- super_admin / assistant_admin
            is_active INTEGER DEFAULT 1,         -- 1启用 0禁用
            token_version INTEGER DEFAULT 0,      -- 用于强制失效旧 token
            last_login_at DATETIME,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 迁移：老表可能缺列，补齐
    ensure_column(conn, "admins", "role", "TEXT DEFAULT 'assistant_admin'")
    ensure_column(conn, "admins", "is_active", "INTEGER DEFAULT 1")
    ensure_column(conn, "admins", "token_version", "INTEGER DEFAULT 0")
    ensure_column(conn, "admins", "last_login_at", "DATETIME")

    # 把历史明文密码升级成 hash
    maybe_hash_plaintext_passwords(conn)

    # 1) 如果已经有 admin，就不要再插入；必要时把它升级成 super_admin
    admin_row = conn.execute(
        "SELECT id, role FROM admins WHERE username = ?",
        ("admin",)
    ).fetchone()

    if admin_row:
        if admin_row["role"] != "super_admin":
            conn.execute(
                "UPDATE admins SET role='super_admin', is_active=1 WHERE id=?",
                (admin_row["id"],)
            )
            print("✅ 已存在 admin，已升级为 super_admin")
    else:
        # 2) 没有 admin 才创建默认管理员
        conn.execute('''
            INSERT INTO admins (username, password, email, name, role, is_active, token_version)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            "admin",
            generate_password_hash("admin123"),
            "admin@mlgutdb.com",
            "系统管理员",
            "super_admin",
            1,
            0
        ))
        print("✅ 创建默认总管理员: admin/admin123（已哈希存储）")


    conn.commit()
    conn.close()

# 管理员登录API
@app.route('/api/admin/login', methods=['POST'])
def admin_login():
    try:
        data = request.get_json() or {}
        username = (data.get('username') or "").strip()
        password = data.get('password') or ""

        if not username or not password:
            return jsonify({"success": False, "error": "用户名或密码不能为空"}), 400

        conn = get_db_connection()
        admin = conn.execute(
            'SELECT * FROM admins WHERE username = ?', (username,)
        ).fetchone()

        if not admin:
            conn.close()
            return jsonify({"success": False, "error": "管理员不存在"}), 401

        if int(admin["is_active"]) != 1:
            conn.close()
            return jsonify({"success": False, "error": "账号已禁用"}), 403

        # password 字段现在存 hash
        if not check_password_hash(admin["password"], password):
            conn.close()
            return jsonify({"success": False, "error": "密码错误"}), 401

        # 更新登录时间
        conn.execute(
            "UPDATE admins SET last_login_at = CURRENT_TIMESTAMP WHERE id = ?",
            (admin["id"],)
        )
        conn.commit()
        conn.close()

        token = issue_admin_jwt(admin)

        return jsonify({
            'success': True,
            'data': {
                'token': token,
                'admin': {
                    'id': admin['id'],
                    'username': admin['username'],
                    'name': admin['name'],
                    'email': admin['email'],
                    'role': admin['role']
                }
            }
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route("/api/admin/me", methods=["GET"])
@admin_required
def admin_me():
    a = request.current_admin
    return jsonify({
        "success": True,
        "data": {
            "id": a["id"],
            "username": a["username"],
            "name": a["name"],
            "email": a["email"],
            "role": a["role"],
            "last_login_at": a["last_login_at"],
            "created_at": a["created_at"],
        }
    })

@app.route("/api/admin/logout", methods=["POST"])
@admin_required
def admin_logout():
    """登出：token_version +1，强制当前 token 失效"""
    a = request.current_admin
    conn = get_db_connection()
    conn.execute("UPDATE admins SET token_version = token_version + 1 WHERE id = ?", (a["id"],))
    conn.commit()
    conn.close()
    return jsonify({"success": True, "message": "已登出"})

@app.route("/api/admin/me/password", methods=["PUT"])
@admin_required
def change_my_password():
    """管理员修改自己的密码（总管理员/辅助管理员都可）"""
    a = request.current_admin
    data = request.get_json() or {}
    old_password = data.get("old_password") or ""
    new_password = data.get("new_password") or ""

    if not old_password or not new_password:
        return jsonify({"success": False, "error": "旧密码和新密码不能为空"}), 400
    if len(new_password) < 8:
        return jsonify({"success": False, "error": "新密码至少 8 位"}), 400

    # 校验旧密码
    if not check_password_hash(a["password"], old_password):
        return jsonify({"success": False, "error": "旧密码不正确"}), 400

    conn = get_db_connection()
    conn.execute(
        "UPDATE admins SET password = ?, token_version = token_version + 1 WHERE id = ?",
        (generate_password_hash(new_password), a["id"])
    )
    conn.commit()
    conn.close()

    return jsonify({"success": True, "message": "密码修改成功，请重新登录"})

# 提交数据API
@app.route('/api/submissions', methods=['POST'])
@check_maintenance_mode
def create_submission():
    try:
        data = request.get_json() or {}

        # 基本校验（最小必要）
        submitter_name = (data.get('submitterName') or '').strip()
        submitter_email = (data.get('submitterEmail') or '').strip()
        institution = (data.get('institution') or '').strip()
        data_source = (data.get('dataSource') or '').strip()
        notes = data.get('notes', '')
        data_file_path = data.get('dataFilePath')  # ✅ 前端传来的 uploadedFilename

        if not submitter_name or not submitter_email or not institution or not data_source:
            return jsonify({'success': False, 'error': '缺少必填字段'}), 400

        # ✅ 关键：必须要求先上传成功
        if not data_file_path:
            return jsonify({'success': False, 'error': '缺少 dataFilePath（请先上传文件）'}), 400

        # ✅ 额外保护：确认文件确实存在（避免伪造 filename）
        uploads_dir = os.path.join(app.root_path, 'uploads')
        abs_path = os.path.join(uploads_dir, data_file_path)
        if not os.path.exists(abs_path):
            return jsonify({'success': False, 'error': '上传文件不存在或已丢失，请重新上传'}), 400

        conn = get_db_connection()
        cursor = conn.cursor()

        # ✅ 注意：字段列表要包含 data_file_path，并且 values 数量一致
        cursor.execute('''
            INSERT INTO submissions
            (submitter_name, submitter_email, institution, data_source, notes, data_file_path)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            submitter_name,
            submitter_email,
            institution,
            data_source,
            notes,
            data_file_path
        ))

        submission_id = cursor.lastrowid
        conn.commit()
        conn.close()

        print("📧 新的数据提交通知（开发环境控制台打印）:")
        print(f"   提交ID: {submission_id}")
        print(f"   提交者: {submitter_name}")
        print(f"   邮箱: {submitter_email}")
        print(f"   机构: {institution}")
        print(f"   文件: {data_file_path}")
        print("   请登录管理后台查看详情")

        return jsonify({
            'success': True,
            'id': submission_id,
            'message': '提交成功，等待审核',
            'email_note': '审核结果将通过邮件通知，请关注您的邮箱'
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# 获取待审核的提交
@app.route('/api/admin/submissions/pending', methods=['GET'])
@admin_required
def get_pending_submissions():
    try:

        conn = get_db_connection()
        submissions = conn.execute('''
            SELECT * FROM submissions
            WHERE status = 'pending'
            ORDER BY submit_time DESC
        ''').fetchall()
        conn.close()

        return jsonify({
            'success': True,
            'data': [dict(row) for row in submissions]
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# 审核提交
@app.route('/api/admin/submissions/<int:id>/review', methods=['POST'])
@admin_required
def review_submission(id):
    try:
        data = request.get_json() or {}
        action = data.get('action')  # 'approve' 或 'reject'
        notes = data.get('notes', '')

        if action not in ['approve', 'reject']:
            return jsonify({'success': False, 'error': '无效操作'}), 400

        status = 'approved' if action == 'approve' else 'rejected'

        # 1) 先更新 submissions（一次事务），立刻提交并关闭连接，释放写锁
        conn = get_db_connection()
        cursor = conn.execute('''
            UPDATE submissions
            SET status = ?, review_time = CURRENT_TIMESTAMP, review_notes = ?
            WHERE id = ?
        ''', (status, notes, id))

        if cursor.rowcount == 0:
            conn.close()
            return jsonify({'success': False, 'error': '提交不存在'}), 404

        conn.commit()
        conn.close()

        # 2) approve 才导入（导入用自己的连接也没关系，因为上面已释放锁）
        if action == 'approve':
            try:
                import_submission_to_database(id)
            except Exception as e:
                # 导入失败：把状态打回 pending，并写入失败原因
                conn2 = get_db_connection()
                conn2.execute('''
                    UPDATE submissions
                    SET status = 'pending',
                        review_time = CURRENT_TIMESTAMP,
                        review_notes = ?
                    WHERE id = ?
                ''', (f"导入失败：{str(e)}", id))
                conn2.commit()
                conn2.close()
                return jsonify({'success': False, 'error': f'导入失败：{str(e)}'}), 500

        return jsonify({'success': True, 'message': f'已{status}该提交'})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/admin/submissions/<int:id>/file-preview', methods=['GET'])
@admin_required
def admin_submission_file_preview(id):
    """管理员查看提交文件预览"""
    try:
        limit = request.args.get('limit', 20, type=int)

        conn = get_db_connection()
        row = conn.execute(
            "SELECT id, data_file_path FROM submissions WHERE id = ?",
            (id,)
        ).fetchone()
        conn.close()

        if not row:
            return jsonify({"success": False, "error": "提交不存在"}), 404
        if not row["data_file_path"]:
            return jsonify({"success": False, "error": "该提交没有关联上传文件"}), 400

        upload_folder = os.path.join(app.root_path, 'uploads')
        filepath = os.path.join(upload_folder, row["data_file_path"])
        if not os.path.exists(filepath):
            return jsonify({"success": False, "error": "上传文件丢失或已删除"}), 404

        data = parse_data_file(filepath)  # ✅ 你已经修好中文/编码/xlsx解析了
        headers = list(data[0].keys()) if data else []

        return jsonify({
            "success": True,
            "data": {
                "filename": row["data_file_path"],
                "headers": headers,
                "preview": data[:limit],
                "total_rows": len(data)
            }
        })

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/admin/submissions/<int:id>/download', methods=['GET'])
@admin_required
def admin_submission_download(id):
    """管理员下载提交文件"""
    try:
        conn = get_db_connection()
        row = conn.execute(
            "SELECT id, data_file_path FROM submissions WHERE id = ?",
            (id,)
        ).fetchone()
        conn.close()

        if not row:
            return jsonify({"success": False, "error": "提交不存在"}), 404
        if not row["data_file_path"]:
            return jsonify({"success": False, "error": "该提交没有关联上传文件"}), 400

        upload_folder = os.path.join(app.root_path, 'uploads')
        filename = row["data_file_path"]
        filepath = os.path.join(upload_folder, filename)
        if not os.path.exists(filepath):
            return jsonify({"success": False, "error": "上传文件丢失或已删除"}), 404

        # ✅ send_from_directory 会做更安全的路径处理
        return send_from_directory(upload_folder, filename, as_attachment=True)

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/submissions/upload', methods=['POST'])
@check_maintenance_mode
def upload_submission_file():
    """上传数据文件"""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': '没有文件'}), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'error': '未选择文件'}), 400

        ext = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else ''
        if ext not in ['csv', 'xlsx', 'xls']:
            return jsonify({'success': False, 'error': '不支持的文件类型，仅允许 csv/xlsx/xls'}), 400


        # 生成唯一文件名
        filename = secure_filename(file.filename)
        unique_filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{filename}"

        # 保存文件
        upload_folder = os.path.join(app.root_path, 'uploads')
        os.makedirs(upload_folder, exist_ok=True)

        filepath = os.path.join(upload_folder, unique_filename)
        file.save(filepath)

        # 解析文件内容用于预览
        preview_data = parse_data_file(filepath)

        return jsonify({
            'success': True,
            'filename': unique_filename,
            'preview': preview_data[:5],  # 只返回前5行预览
            'headers': list(preview_data[0].keys()) if preview_data else []
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/analysis/custom/upload', methods=['POST'])
@check_maintenance_mode
def upload_custom_analysis_file():
    """上传并完整解析自定义分析文件，返回全量行数据供前端分析使用。"""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': '没有文件'}), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'error': '未选择文件'}), 400

        ext = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else ''
        if ext not in ['csv', 'xlsx', 'xls']:
            return jsonify({'success': False, 'error': '不支持的文件类型，仅允许 csv/xlsx/xls'}), 400

        filename = secure_filename(file.filename)
        unique_filename = f"custom_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{filename}"

        upload_folder = os.path.join(app.root_path, 'uploads', 'custom_analysis')
        os.makedirs(upload_folder, exist_ok=True)

        filepath = os.path.join(upload_folder, unique_filename)
        file.save(filepath)

        full_data = parse_data_file(filepath)

        return jsonify({
            'success': True,
            'filename': unique_filename,
            'headers': list(full_data[0].keys()) if full_data else [],
            'preview': full_data[:10],
            'rows': full_data,
            'total_rows': len(full_data)
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/submissions/send-email', methods=['POST'])
def send_submission_email():
    """发送提交确认邮件"""
    try:
        data = request.get_json()

        # 这里需要配置邮件服务器
        # 可以使用 flask_mail 或第三方服务

        return jsonify({
            'success': True,
            'message': '邮件已发送'
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

def parse_data_file(filepath):
    """解析数据文件（兼容 UTF-8 / Excel(Gbk/Ansi)）"""
    if filepath.endswith(".csv"):
        import csv

        # Excel/Windows 常见：gbk/gb18030；UTF-8 带 BOM：utf-8-sig
        encodings_to_try = ["utf-8-sig", "utf-8", "gb18030", "gbk", "gb2312"]

        last_err = None
        for enc in encodings_to_try:
            try:
                with open(filepath, "r", encoding=enc, newline="") as f:
                    reader = csv.DictReader(f)
                    data = list(reader)
                # ✅ 成功就直接返回
                return data
            except UnicodeDecodeError as e:
                last_err = e
                continue

        # 都失败了才抛错，方便你看到真实原因
        raise last_err

    elif filepath.endswith((".xlsx", ".xls")):
        import pandas as pd

        # xlsx 用 openpyxl 最稳；xls 视环境而定（一般 pandas 会处理）
        if filepath.endswith(".xlsx"):
            df = pd.read_excel(filepath, engine="openpyxl")
        else:
            df = pd.read_excel(filepath)

        # 避免 NaN 进 JSON
        df = df.fillna("")
        return df.to_dict("records")

    return []

def import_submission_to_database(submission_id):
    conn = get_db_connection()
    cursor = conn.cursor()

    submission = conn.execute(
        'SELECT data_file_path FROM submissions WHERE id = ?',
        (submission_id,)
    ).fetchone()

    if not submission or not submission['data_file_path']:
        conn.close()
        raise ValueError("该提交没有关联上传文件（data_file_path 为空）")

    filepath = os.path.join(app.root_path, 'uploads', submission['data_file_path'])
    if not os.path.exists(filepath):
        conn.close()
        raise FileNotFoundError(f"找不到上传文件: {filepath}")

    data = parse_data_file(filepath)

    # 导入到主表
    for item in data:
        cursor.execute('''
            INSERT OR IGNORE INTO microorganism_alzheimer
            (microorganism, microorganism_id, relative_abundance_change,
             pubmed_id, relevance_score, main_pathway, main_metabolite,
             experimental_evidence, significance_level, fold_change, p_value,doi_url,country)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            item.get('微生物名称', ''),
            item.get('微生物ID', ''),
            item.get('丰度变化', ''),
            item.get('PubMed ID', ''),
            int(item.get('相关性评分', 0)) if item.get('相关性评分') else 0,
            item.get('主要代谢通路', ''),
            item.get('主要代谢产物', ''),
            item.get('实验依据', 'no'),
            item.get('显著性水平', 'unknown'),
            item.get('倍数变化', ''),
            item.get('P值', ''),
            item.get('DOI链接', item.get('doi_url', '')),
            item.get('国家', item.get('country', ''))
        ))

    if data:
        mark_integrated_content_stale(conn, 'submission_imported_into_source_table')
    conn.commit()
    conn.close()

@app.route('/api/analysis/network', methods=['GET'])
@check_maintenance_mode
@curated_data_required
def network_analysis():
    """网络分析API"""
    try:
        analysis_type = request.args.get('type', 'comprehensive')
        threshold = request.args.get('threshold', 0.5, type=float)
        scope = request.args.get('scope', 'full').strip() or 'full'

        conn = get_db_connection()
        data = run_network_analysis(
            conn,
            dimension=analysis_type,
            threshold=max(0.0, min(1.0, threshold)),
            scope=scope,
        )
        conn.close()

        return jsonify(sanitize_for_json({
            'success': True,
            'data': data
        }))

    except Exception as e:
        print(f"网络分析错误: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/analysis/correlation', methods=['GET'])
@check_maintenance_mode
def correlation_analysis():
    """相关性分析API"""
    try:
        microorganism = request.args.get('microorganism', '')

        print(f"相关性分析请求 - 微生物: {microorganism}")

        return jsonify({
            'success': True,
            'data': {
                'correlations': [],
                'message': '相关性分析功能开发中'
            }
        })

    except Exception as e:
        print(f"相关性分析错误: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/analysis/enrichment', methods=['GET'])
@check_maintenance_mode
@curated_data_required
def enrichment_analysis():
    """富集分析API"""
    try:
        target_group = request.args.get('target_group', 'increase').strip() or 'increase'
        scope = request.args.get('scope', 'full').strip() or 'full'
        min_term_support = request.args.get('min_term_support', 5, type=int)

        conn = get_db_connection()
        data = run_enrichment_analysis(
            conn,
            target_group=target_group,
            scope=scope,
            min_term_support=max(3, min(min_term_support, 20)),
        )
        conn.close()
        return jsonify(sanitize_for_json({
            'success': True,
            'data': data
        }))

    except Exception as e:
        print(f"富集分析错误: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/analysis/profile-dataset', methods=['GET'])
@check_maintenance_mode
@curated_data_required
def analysis_profile_dataset():
    """获取分析模块统一使用的微生物画像数据。"""
    try:
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 20, type=int)
        microorganism = request.args.get('microorganism', '').strip()
        significance_level = request.args.get('significance_level', '').strip()
        scope = request.args.get('scope', 'full').strip() or 'full'

        conn = get_db_connection()
        dataset = list_profile_dataset(
            conn,
            page=max(1, page),
            page_size=page_size,
            microorganism=microorganism,
            significance_level=significance_level,
            scope=scope,
        )
        conn.close()

        total_pages = 1 if page_size <= 0 else (dataset['total'] + page_size - 1) // page_size
        return jsonify(sanitize_for_json({
            'success': True,
            'data': dataset['rows'],
            'pagination': {
                'total': dataset['total'],
                'page': page,
                'page_size': page_size,
                'total_pages': total_pages
            },
            'meta': {
                'scope': dataset['scope'],
                'scope_description': dataset['scope_description']
            }
        }))
    except Exception as e:
        print(f"画像数据获取错误: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/analysis/classification/train', methods=['POST'])
@check_maintenance_mode
@curated_data_required
def classification_train():
    """训练数据库范围微生物方向性风险签名模型。"""
    try:
        payload = request.get_json(silent=True) or {}
        model_name = str(payload.get('model', 'random_forest')).strip() or 'random_forest'
        feature_selection = str(payload.get('feature_selection', 'top10')).strip() or 'top10'
        test_size = float(payload.get('test_size', 0.2) or 0.2)
        scope = str(payload.get('scope', 'full')).strip() or 'full'

        conn = get_db_connection()
        result = train_signature_classifier(
            conn,
            model_name=model_name,
            feature_selection=feature_selection,
            test_size=test_size,
            scope=scope,
        )
        conn.close()

        return jsonify(sanitize_for_json({
            'success': True,
            'data': result
        }))
    except Exception as e:
        print(f"分类训练错误: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/analysis/classification/predict', methods=['POST'])
@check_maintenance_mode
@curated_data_required
def classification_predict():
    """计算用户选择微生物集合的 AD 风险签名方向。"""
    try:
        payload = request.get_json(silent=True) or {}
        selected_features = payload.get('selected_features') or []
        model_name = str(payload.get('model', 'random_forest')).strip() or 'random_forest'
        feature_selection = str(payload.get('feature_selection', 'top10')).strip() or 'top10'
        scope = str(payload.get('scope', 'full')).strip() or 'full'

        conn = get_db_connection()
        result = predict_signature_score(
            conn,
            selected_features=selected_features,
            model_name=model_name,
            feature_selection=feature_selection,
            scope=scope,
        )
        conn.close()

        return jsonify(sanitize_for_json({
            'success': True,
            'data': result
        }))
    except Exception as e:
        print(f"分类预测错误: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/analysis/clustering', methods=['POST'])
@check_maintenance_mode
@curated_data_required
def clustering_analysis():
    """数据库范围微生物聚类分析 API。"""
    try:
        payload = request.get_json(silent=True) or {}
        method = str(payload.get('method', 'kmeans')).strip() or 'kmeans'
        feature_type = str(payload.get('feature_type', 'relevance')).strip() or 'relevance'
        n_clusters = int(payload.get('n_clusters', 3) or 3)
        scope = str(payload.get('scope', 'full')).strip() or 'full'
        selected_names = payload.get('selected_names') or None

        conn = get_db_connection()
        result = run_clustering_analysis(
            conn,
            method=method,
            n_clusters=max(2, min(n_clusters, 10)),
            feature_type=feature_type,
            selected_names=selected_names,
            scope=scope,
        )
        conn.close()

        return jsonify(sanitize_for_json({
            'success': True,
            'data': result
        }))
    except Exception as e:
        print(f"聚类分析错误: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

def init_submissions_table():
    """初始化提交表 submissions"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            submitter_name TEXT NOT NULL,
            submitter_email TEXT NOT NULL,
            institution TEXT NOT NULL,
            data_source TEXT NOT NULL,
            notes TEXT,
            status TEXT DEFAULT 'pending',
            submit_time DATETIME DEFAULT CURRENT_TIMESTAMP,
            review_time DATETIME,
            review_notes TEXT,
            data_file_path TEXT,
            doi_url TEXT,
            country TEXT
        )
    ''')
    conn.commit()
    conn.close()

def init_settings_table():
    """初始化系统设置表"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            key TEXT UNIQUE NOT NULL,
            value TEXT,
            category TEXT DEFAULT 'general',
            description TEXT,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 插入默认设置
    default_settings = [
        ('site_name', 'MLGutDB', 'basic', '网站名称'),
        ('site_description', '阿尔茨海默病相关肠道微生物数据库', 'basic', '网站描述'),
        ('contact_email', 'admin@mlgutdb.com', 'basic', '联系邮箱'),
        ('default_page_size', '20', 'data', '默认分页大小'),
        ('maintenance_mode', 'false', 'basic', '维护模式')
    ]

    for key, value, category, description in default_settings:
        cursor.execute('''
            INSERT OR IGNORE INTO settings (key, value, category, description)
            VALUES (?, ?, ?, ?)
        ''', (key, value, category, description))

    conn.commit()
    conn.close()
    print("✅ 系统设置表初始化完成")


@app.route('/api/curation/summary', methods=['GET'])
@check_maintenance_mode
@curated_data_required
def curation_summary():
    """返回当前数据库的科学审查摘要和来源版本信息。"""
    try:
        conn = get_db_connection()
        ensure_integrated_schema(conn)
        data = get_curation_summary(conn)
        conn.close()
        return jsonify({'success': True, 'data': data})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/curation/index', methods=['GET'])
@check_maintenance_mode
@curated_data_required
def curated_index():
    """返回标准化后的微生物索引。"""
    try:
        conn = get_db_connection()
        ensure_integrated_schema(conn)
        data = list_curated_microorganisms(
            conn,
            query=request.args.get('q', '').strip(),
            curation_status=request.args.get('curation_status', '').strip(),
            gut_relevance=request.args.get('gut_relevance', '').strip(),
            mapped_only=request.args.get('mapped_only', 'false').lower() == 'true',
            food_use_only=request.args.get('food_use_only', 'false').lower() == 'true',
            page=request.args.get('page', 1, type=int),
            page_size=request.args.get('page_size', 20, type=int),
        )
        conn.close()
        return jsonify({'success': True, **data})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/curation/food-intersections', methods=['GET'])
@check_maintenance_mode
@curated_data_required
def curation_food_intersections():
    """返回 AD 微生物与官方食品/安全目录的严格交集。"""
    try:
        conn = get_db_connection()
        ensure_integrated_schema(conn)
        data = list_food_intersections(
            conn,
            query=request.args.get('q', '').strip(),
            source_key=request.args.get('source_key', '').strip(),
            application_scope=request.args.get('application_scope', '').strip(),
            curation_status=request.args.get('curation_status', '').strip(),
            page=request.args.get('page', 1, type=int),
            page_size=request.args.get('page_size', 20, type=int),
        )
        conn.close()
        return jsonify({'success': True, **data})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/rag/health', methods=['GET'])
@check_maintenance_mode
def rag_health():
    try:
        return jsonify({'success': True, 'data': sanitize_for_json(rag_manager.health())})
    except Exception as e:
        return jsonify({'success': False, 'error': f'RAG health check failed: {e}'}), 500


@app.route('/api/rag/ask', methods=['POST'])
@check_maintenance_mode
def rag_ask():
    try:
        payload = request.get_json(silent=True) or {}
        question = (payload.get('question') or '').strip()
        use_llm = bool(payload.get('use_llm', True))

        if not question:
            return json_error_response('question is required', 400)

        result = rag_manager.ask(question=question, use_llm=use_llm)
        return jsonify({'success': True, 'data': sanitize_for_json(result)})
    except Exception as e:
        return jsonify({'success': False, 'error': f'RAG ask failed: {e}'}), 500


@app.route('/api/rag/debug', methods=['POST'])
@check_maintenance_mode
def rag_debug():
    try:
        payload = request.get_json(silent=True) or {}
        question = (payload.get('question') or '').strip()
        use_llm = bool(payload.get('use_llm', True))

        if not question:
            return json_error_response('question is required', 400)

        result = rag_manager.debug(question=question, use_llm=use_llm)
        return jsonify({'success': True, 'data': sanitize_for_json(result)})
    except Exception as e:
        return jsonify({'success': False, 'error': f'RAG debug failed: {e}'}), 500


@app.route('/api/rag/advice', methods=['GET', 'POST'])
@check_maintenance_mode
def rag_advice():
    try:
        payload = request.get_json(silent=True) if request.method == 'POST' else {}
        name = (payload or {}).get('name') or request.args.get('name', '')
        name = name.strip()

        if not name:
            return json_error_response('name is required', 400)

        result = rag_manager.advice(name=name)
        status_code = 200 if result.get('ok') else 404
        return jsonify({'success': result.get('ok', False), 'data': sanitize_for_json(result)}), status_code
    except Exception as e:
        return jsonify({'success': False, 'error': f'RAG advice failed: {e}'}), 500

def initialize_application():
    os.makedirs(os.path.join(BASE_DIR, "data"), exist_ok=True)
    init_admin_table()
    init_submissions_table()
    init_settings_table()
    ensure_curated_tables()
    ensure_country_column()


def run_startup_checks(server_port: int):
    if not app.config.get("DEBUG"):
        return

    print("🔧 测试地图API路由...")
    with app.test_client() as client:
        test_urls = ['/api/map/global-summary', '/api/map/country-stats']
        if app.config.get("ENABLE_DEV_ENDPOINTS"):
            test_urls.insert(0, '/api/map/test')
        for url in test_urls:
            try:
                response = client.get(url)
                print(f"  {url}: {response.status_code}")
            except Exception as e:
                print(f"  {url}: ERROR - {e}")

    local_ip = get_local_ip()
    print(f"数据库路径: {DATABASE_PATH}")
    print(f"数据库文件存在: {os.path.exists(DATABASE_PATH)}")

    if os.path.exists(DATABASE_PATH):
        print(f"数据库文件大小: {os.path.getsize(DATABASE_PATH)} bytes")
        try:
            conn = get_db_connection()
            tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            print(f"数据库中的表: {[table['name'] for table in tables]}")
            conn.close()
        except Exception as e:
            print(f"❌ 数据库测试错误: {e}")

    print("\n" + "=" * 60)
    print("🚀 后端服务启动成功！")
    print("=" * 60)
    print("📱 其他设备访问地址：")
    print(f"   你的本地 IP: http://{local_ip}:{server_port}")
    print("\n🔗 API 测试链接：")
    print(f"   健康检查: http://{local_ip}:{server_port}/api/health")
    print(f"   数据库信息: http://{local_ip}:{server_port}/api/database/info")
    print(f"   微生物数据: http://{local_ip}:{server_port}/api/microorganisms")
    print(f"   搜索测试: http://{local_ip}:{server_port}/api/search/microorganisms?q=bacteroides")
    print(f"   全球摘要: http://{local_ip}:{server_port}/api/map/global-summary")
    print(f"   国家统计: http://{local_ip}:{server_port}/api/map/country-stats")
    if app.config.get("ENABLE_DEV_ENDPOINTS"):
        print(f"   地图API测试: http://{local_ip}:{server_port}/api/map/test")
        print(f"   添加模拟国家数据: POST http://{local_ip}:{server_port}/api/map/add-mock-data")
    print("=" * 60)
    print(f"⚠️  确保防火墙已开放 {server_port} 和 8080 端口")
    print("按 Ctrl+C 停止服务")
    print("=" * 60 + "\n")


initialize_application()


if __name__ == "__main__":
    server_port = int(os.environ.get("PORT", "5001"))
    run_startup_checks(server_port)
    app.run(host="0.0.0.0", port=server_port, debug=app.config["DEBUG"], use_reloader=False)
