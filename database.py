import sqlite3
import os
import re
from datetime import datetime


class DatabaseManager:
    def __init__(self, db_path="word_keywords.db"):
        self.db_path = db_path
        self.init_database()

    def init_database(self):
        """Create the database and tables if they don't exist."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # فایل‌ها
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS files (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    file_path TEXT UNIQUE NOT NULL,
                    file_name TEXT NOT NULL,
                    file_size INTEGER,
                    added_date TEXT,
                    last_modified TEXT
                )
            ''')

            # کلمات کلیدی
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS keywords (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    file_id INTEGER,
                    keyword TEXT NOT NULL,
                    FOREIGN KEY (file_id) REFERENCES files (id) ON DELETE CASCADE
                )
            ''')

            # ایندکس برای تسریع جستجو
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_keyword ON keywords (keyword)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_file_id ON keywords (file_id)')
            
            # اضافه کردن ستون sample_code در صورت عدم وجود
            try:
                cursor.execute("ALTER TABLE files ADD COLUMN sample_code TEXT")
            except sqlite3.OperationalError:
                pass  # ستون از قبل وجود دارد
            conn.commit()

    def file_exists(self, file_path):
        """Check if a file exists in the database."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM files WHERE file_path = ?", (file_path,))
            return cursor.fetchone()[0] > 0

    def add_file_with_keywords(self, file_path, keywords, sample_code=None):
        """Add a file along with its keywords and sample code."""
        try:
            if not os.path.exists(file_path):
                return False

            file_name = os.path.basename(file_path)
            file_size = os.path.getsize(file_path)
            added_date = datetime.now().isoformat()
            last_modified = datetime.fromtimestamp(os.path.getmtime(file_path)).isoformat()

            # انتخاب اولین کد نمونه (در صورت وجود)، یا None
            sample_code_str = sample_code[0] if sample_code else None
            # نرمال‌سازی کد نمونه برای ذخیره‌سازی
            if sample_code_str:
                sample_code_str = self.normalize_sample_code(sample_code_str)

            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                # افزودن فایل با ستون sample_code
                cursor.execute('''
                    INSERT INTO files (file_path, file_name, file_size, added_date, last_modified, sample_code)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (file_path, file_name, file_size, added_date, last_modified, sample_code_str))

                file_id = cursor.lastrowid

                # افزودن کلمات کلیدی
                for keyword in keywords:
                    if keyword.strip():
                        cursor.execute('''
                            INSERT INTO keywords (file_id, keyword)
                            VALUES (?, ?)
                        ''', (file_id, keyword.strip()))

                conn.commit()
                return True

        except Exception as e:
            print(f"خطا در افزودن فایل: {e}")
            return False

    def search_files_by_keyword(self, search_term):
        """Search for files by keyword, displaying sample code in the results."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            search_pattern = f"%{search_term}%"

            cursor.execute('''
                SELECT 
                    f.id,
                    f.file_path,
                    f.file_name,
                    f.sample_code,
                    COUNT(k.keyword) as match_count,
                    GROUP_CONCAT(k.keyword) as matching_keywords,
                    (SELECT COUNT(*) FROM keywords WHERE file_id = f.id) as total_keywords
                FROM files f
                JOIN keywords k ON f.id = k.file_id
                WHERE k.keyword LIKE ?
                GROUP BY f.id, f.file_path, f.file_name, f.sample_code
                ORDER BY match_count DESC
            ''', (search_pattern,))

            results = []
            for row in cursor.fetchall():
                keywords_list = row[5].split(',') if row[5] else []
                matching_keywords = '، '.join(sorted(set(keywords_list)))
                results.append({
                    'id': row[0],
                    'file_path': row[1],
                    'file_name': row[2],
                    'sample_code': row[3],
                    'match_count': row[4],
                    'matching_keywords': matching_keywords,
                    'keyword_count': row[6]
                })

            return results

    def normalize_search_text(self, text):
        """نرمال‌سازی پیشرفته متن برای جستجو"""
        if not text:
            return text
        
        # حذف فاصله‌های اضافی از ابتدا و انتها
        text = text.strip()
        
        # تبدیل انواع مختلف فاصله‌ها
        text = text.replace('\u200c', ' ')  # نیم‌فاصله به فاصله
        text = text.replace('\u00A0', ' ')  # فاصله غیرشکن به فاصله
        text = text.replace('\xa0', ' ')    # فاصله غیرشکن دیگر
        
        # تبدیل انواع مختلف خط فاصله
        text = text.replace('–', '-').replace('—', '-').replace('−', '-')
        
        # نرمال‌سازی فاصله‌های متعدد
        text = re.sub(r'\s+', ' ', text)
        
        return text

    def search_combined(self, search_term):
        """جستجوی ترکیبی در کلمات کلیدی و کد نمونه"""
        print(f"🔍 جستجوی ترکیبی برای: '{search_term}'")
        
        keyword_results = self.search_files_by_keyword(search_term)
        code_results = self.search_by_sample_code(search_term)
        
        print(f"📋 نتایج کلمات کلیدی: {len(keyword_results)}")
        print(f"📋 نتایج کد نمونه: {len(code_results)}")
        
        # ترکیب نتایج و حذف تکراری‌ها
        combined_results = {}
        
        # افزودن نتایج کلمات کلیدی
        for result in keyword_results:
            combined_results[result['id']] = result
            
        # افزودن نتایج کد نمونه (اگر تکراری نباشد)
        for result in code_results:
            if result['id'] not in combined_results:
                # اطمینان از وجود فیلدهای مورد نیاز
                if 'matching_keywords' not in result:
                    result['matching_keywords'] = result.get('matching_keywords', '')
                if 'match_count' not in result:
                    result['match_count'] = 1
                combined_results[result['id']] = result
            else:
                # اگر فایل از طریق کلمات کلیدی هم پیدا شده، اولویت با کلمات کلیدی
                # اما اطلاعات کد نمونه را هم اضافه می‌کنیم
                existing = combined_results[result['id']]
                existing['sample_code'] = result.get('sample_code', existing.get('sample_code'))
                
        final_results = list(combined_results.values())
        print(f"🎯 مجموع نتایج ترکیبی: {len(final_results)}")
        
        return final_results

    def get_all_files(self):
        """دریافت تمام فایل‌ها همراه با تعداد کلمات"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            cursor.execute('''
                SELECT 
                    f.id,
                    f.file_path,
                    f.file_name,
                    f.sample_code,
                    COUNT(k.keyword) as keyword_count,
                    GROUP_CONCAT(k.keyword, '، ') as all_keywords
                FROM files f
                LEFT JOIN keywords k ON f.id = k.file_id
                GROUP BY f.id, f.file_path, f.file_name, f.sample_code
                ORDER BY f.file_name
            ''')
            
            results = []
            for row in cursor.fetchall():
                results.append({
                    'id': row[0],
                    'file_path': row[1],
                    'file_name': row[2],
                    'sample_code': row[3],
                    'keyword_count': row[4],
                    'all_keywords': row[5] or ''
                })

            return results

    def get_file_keywords(self, file_id):
        """دریافت تمام کلمات کلیدی یک فایل"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT keyword FROM keywords 
                WHERE file_id = ? 
                ORDER BY keyword
            ''', (file_id,))

            return [row[0] for row in cursor.fetchall()]

    def delete_file(self, file_id):
        """حذف فایل و کلمات کلیدی آن"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM files WHERE id = ?", (file_id,))
                conn.commit()
                return cursor.rowcount > 0
        except Exception as e:
            print(f"خطا در حذف فایل: {e}")
            return False

    def migrate_database(self):
        """به‌روزرسانی خودکار ساختار دیتابیس"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # بررسی وجود ستون sample_code
            cursor.execute("PRAGMA table_info(files)")
            columns = [col[1] for col in cursor.fetchall()]
            
            if 'sample_code' not in columns:
                cursor.execute("ALTER TABLE files ADD COLUMN sample_code TEXT")
                conn.commit()

    def normalize_sample_code(self, code):
        """Normalize sample code for search: remove spaces, half-spaces, and dot after number."""
        if not code:
            return ''
        # تبدیل به حروف بزرگ
        code = code.upper()
        # حذف همه فاصله‌ها و نیم‌فاصله‌ها
        code = re.sub(r'[\s\u200c\u00A0\xa0]+', '', code)
        # نرمال‌سازی خط فاصله‌ها
        code = code.replace('–', '-').replace('—', '-').replace('−', '-')
        # حذف نقطه بعد از عدد
        code = re.sub(r'^(\d+)\.', r'\1', code)
        return code

    def search_by_sample_code(self, code_search: str) -> list:
        norm_search = self.normalize_sample_code(code_search)
        with sqlite3.connect(self.db_path) as conn:
            c = conn.cursor()
            # فقط فایل‌هایی که sample_code نال نیست
            c.execute("SELECT id, file_path, file_name, sample_code FROM files WHERE sample_code IS NOT NULL")
            results = []
            for fid, path, name, db_code in c.fetchall():
                nd = self.normalize_sample_code(db_code)
                # هرجا عبارت نرمال‌شده کاربر در ابتدای یا انتهای db_code یا بین‌شان باشد
                if nd.startswith(norm_search) or nd.endswith(norm_search) or norm_search in nd:
                    results.append({
                        'id': fid,
                        'file_path': path,
                        'file_name': name,
                        'sample_code': db_code,
                        'keyword_count': 0,
                        'matching_keywords': '',  # پر نکنید یا در صورت نیاز پر کنید
                        'match_count': 1,
                        'match_type': 'sample_code'
                    })
            return results
    
    def update_keywords_for_file(self, file_id: int, file_path: str, new_keywords: list):
        """حذف و درج مجدد کلمات کلیدی برای یک فایل"""
        with sqlite3.connect(self.db_path) as conn:
            c = conn.cursor()
            c.execute("DELETE FROM keywords WHERE file_id=?", (file_id,))
            for kw in new_keywords:
                c.execute("INSERT INTO keywords (file_id, keyword) VALUES (?,?)", (file_id, kw.strip()))
            # آپدیت زمان last_modified
            last_mod = datetime.fromtimestamp(os.path.getmtime(file_path)).isoformat()
            c.execute("UPDATE files SET last_modified=? WHERE id=?", (last_mod, file_id))
            conn.commit()