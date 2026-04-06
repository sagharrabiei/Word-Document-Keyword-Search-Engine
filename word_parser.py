import docx
import os
import re


class WordParser:
    def __init__(self):
        """پارسر فایل‌های ورد"""
        # الگوهای مختلف برای شناسایی کلمات کلیدی
        self.keyword_patterns = [
            r'واژه[‌\s]*ها[‌\s]*ی[‌\s]*کلیدی\s*:(.+?)(?=\n\n|\n[^\s]|\n$|$)',  # تمام ترکیب‌های "واژه‌های کلیدی"
            r'کلمات?\s*کلیدی\s*:(.+?)(?=\n\n|\n[^\s]|\n$|$)',
            r'کلید\s*واژه\s*ها?\s*:(.+?)(?=\n\n|\n[^\s]|\n$|$)',
            r'Keywords?\s*:(.+?)(?=\n\n|\n[^\s]|\n$|$)',
            r'Key\s*words?\s*:(.+?)(?=\n\n|\n[^\s]|\n$|$)',
        ]

    def is_docx_file(self, file_path):
        """بررسی اینکه فایل docx است یا نه"""
        if not os.path.exists(file_path):
            print(f"❌ فایل وجود ندارد: {file_path}")
            return False

        if not file_path.lower().endswith('.docx'):
            print(f"❌ فرمت نامعتبر: {os.path.basename(file_path)}")
            return False

        # بررسی قابلیت خواندن فایل
        try:
            with open(file_path, 'rb') as f:
                header = f.read(8)
                # بررسی ZIP signature (فایل‌های docx در واقع ZIP هستند)
                if header[:4] != b'PK\x03\x04':
                    print(f"❌ فایل خراب: {os.path.basename(file_path)}")
                    return False
            return True
        except Exception as e:
            print(f"❌ خطا در بررسی فایل {os.path.basename(file_path)}: {e}")
            return False

    def extract_text_from_docx(self, file_path):
        """استخراج متن ساده از فایل docx"""
        try:
            doc = docx.Document(file_path)
            full_text = []
            for para in doc.paragraphs:
                full_text.append(para.text)
            return '\n'.join(full_text)
        except Exception as e:
            print(f"❌ خطا در خواندن فایل: {e}")
            return ''
    
    def extract_keywords_from_text(self, text):
        """استخراج کلمات کلیدی از متن با استفاده از الگوهای regex"""
        if not text:
            return []

        matches = []
        for pattern in self.keyword_patterns:
            found = re.findall(pattern, text, re.IGNORECASE | re.DOTALL)
            for m in found:
                if isinstance(m, str):
                    matches.append(m.strip())
                elif isinstance(m, tuple):
                    matches.append(m[0].strip())

        cleaned_keywords = []
        for raw in matches:
            cleaned_keywords += self.clean_keywords(raw)

        return cleaned_keywords

    def normalize_sample_code(self, code: str) -> str:
        """نرمال‌سازی واحد برای کد نمونه:
           - حذف فاصله، نیم‌فاصله، و نقطه (.) بعد از عدد
           - یکدست کردن dash
           - uppercase کردن
        """
        if not code:
            return ''
        # بزرگ‌نویسی
        code = code.upper()
        # حذف فاصله‌ها، نیم‌فاصله‌ها و نقاط
        code = re.sub(r'[\s\u200c\u00A0\xa0\.]+', '', code)
        # یکسان‌سازی انواع dash
        code = code.replace('–', '-').replace('—', '-').replace('−', '-')
        # حذف نقطه بعد از شماره در ابتدای رشته
        code = re.sub(r'^(\d+)\.', r'\1', code)
        return code

    def extract_sample_codes_from_text(self, text: str) -> list:
        text = self.normalize_yeh(text)
        if not text:
            return []

        # ابتدا dashها و نیم‌فاصله‌ها را به فاصله ساده/dash یکسان تبدیل می‌کنیم
        text = re.sub(r'[\u200c\u00A0\xa0]', ' ', text)
        text = text.replace('–', '-').replace('—', '-').replace('−', '-')

        # یک الگوی واحد: (اختیاری شماره)+ (اختیاری نقطه)+ فاصله یا نیم‌فاصله* + حرف + 4 رقم + dash + 4 رقم
        pattern = r'(\d*\.?\s*[A-Za-z]\s*\d{2}\s*\d{2}\s*-\s*\d{4})'

        found = re.findall(pattern, text, flags=re.IGNORECASE)
        codes = set()
        for raw in found:
            # حذف فاصله‌های داخلی و نقطه‌ها
            cleaned = self.normalize_sample_code(raw)
            # فقط کدهای معتبر (حداقل طول 6-7 کاراکتر) را نگه داریم
            if len(cleaned) >= 6:
                codes.add(cleaned)
        return list(codes)
    
    def normalize_yeh(self, text):
        """نرمال‌سازی کامل متن برای جستجوی بهتر"""
        if not text:
            return text
            
        # تبدیل ی عربی (U+064A) و ی عربی با دو نقطه (U+06D2) به ی فارسی (U+06CC)
        text = text.replace('\u064A', '\u06CC').replace('\u06D2', '\u06CC')
        
        # تبدیل ک عربی به ک فارسی
        text = text.replace('\u0643', '\u06A9')
        
        # نرمال‌سازی فاصله‌ها
        text = text.replace('\u200c', ' ')  # نیم‌فاصله به فاصله
        text = text.replace('\u00A0', ' ')  # فاصله غیرشکن به فاصله
        text = text.replace('\xa0', ' ')    # فاصله غیرشکن دیگر
        
        # نرمال‌سازی خط فاصله‌ها
        text = text.replace('–', '-').replace('—', '-').replace('−', '-')
        
        return text

    def clean_keywords(self, keywords_text):
        """تمیز کردن و تقسیم کلمات کلیدی با نرمال‌سازی ی و جلوگیری از جدا شدن ترکیبات شیمیایی"""
        if not keywords_text:
            return []

        # حذف کاراکترهای اضافی از ابتدا و انتها
        keywords_text = keywords_text.strip()

        # جایگزینی کاراکترهای جداکننده مختلف با کاما
        # فقط اگر قبل و بعد جداکننده فاصله باشد یا انتهای جمله باشد جدا کن
        # این باعث می‌شود ترکیباتی مثل "اکسید آهن" به اشتباه جدا نشوند
        # جداکننده‌هایی که فقط بین کلمات مستقل هستند
        keywords_text = re.sub(r'([،;؛\n\r]+)(?=\s|$)', ',', keywords_text)
        keywords_text = re.sub(r'[.。]+$', '', keywords_text)  # حذف نقطه از انتها

        # تقسیم بر اساس کاما
        keywords = [k for k in keywords_text.split(',') if k.strip()]

        # تمیز کردن هر کلمه و نرمال‌سازی ی
        cleaned = []
        for keyword in keywords:
            keyword = keyword.strip()
            # حذف کاراکترهای اضافی
            keyword = re.sub(r'^[-\s.•*]+|[-\s.•*]+$', '', keyword)
            keyword = re.sub(r'\s+', ' ', keyword)  # کاهش فاصله‌های متعدد
            # نرمال‌سازی ی
            keyword = self.normalize_yeh(keyword)
            # بررسی معتبر بودن کلمه
            if keyword and len(keyword.strip()) > 1:
                cleaned.append(keyword.strip())

        return cleaned

    def extract_keywords_from_docx(self, file_path):
        """استخراج کلمات کلیدی و کدهای نمونه از فایل docx"""
        try:
            print(f"\n{'=' * 50}")
            print(f"🔍 پردازش فایل: {os.path.basename(file_path)}")

            if not self.is_docx_file(file_path):
                print(f"❌ فایل معتبر نیست")
                return [], []

            text = self.extract_text_from_docx(file_path)
            print(f"📄 طول متن استخراج شده: {len(text)} کاراکتر")
            
            if not text:
                print(f"❌ هیچ متنی در فایل یافت نشد")
                return [], []

            # استخراج جداگانه
            keywords = self.extract_keywords_from_text(text)
            sample_codes = self.extract_sample_codes_from_text(text)
            
            print(f"🔍 کدهای نمونه یافت شده: {sample_codes}")
            
            if keywords or sample_codes:
                print(f"✅ موفق: {len(keywords)} کلمه کلیدی و {len(sample_codes)} کد نمونه یافت شد")
                if keywords:
                    preview_keywords = keywords[:3]
                    print(f"📋 نمونه کلمات: {', '.join(preview_keywords)}")
                if sample_codes:
                    print(f"📋 نمونه کدها: {', '.join(sample_codes[:3])}")
            else:
                print(f"❌ هیچ کلمه کلیدی یا کد نمونه یافت نشد")

            return keywords, sample_codes
            
        except Exception as e:
            print(f"❌ خطای پردازش: {e}")
            return [], []

    def process_document(self, file_path: str) -> dict:
        """خواندن docx و استخراج متن، کلمات کلیدی و کد نمونه"""
        text = self.extract_text_from_docx(file_path)
        if not text:
            return {}
        keywords = self.extract_keywords_from_text(text)
        sample_codes = self.extract_sample_codes_from_text(text)
        return {
            'text': text,
            'keywords': keywords,
            'sample_codes': sample_codes,
    'chars': len(text),
    'pars': text.count('\n') + 1
}
    
    