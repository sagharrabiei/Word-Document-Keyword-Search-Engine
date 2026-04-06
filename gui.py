import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import os
import subprocess
import platform
from word_parser import WordParser
from database import DatabaseManager
import sqlite3
from datetime import datetime


class WordKeywordSearchApp:
    def __init__(self, root):
        self.root = root
        self.root.title("جستجوگر کلمات کلیدی")

        # تنظیم سایز مناسب برای سیستم‌های قدیمی
        self.root.geometry("950x680")
        self.root.minsize(850, 600)

        # تنظیم فونت
        try:
            self.root.option_add('*Font', 'Tahoma 9')
        except:
            pass

        # مدیریت دیتابیس و پارسر
        self.db_manager = DatabaseManager()
        self.word_parser = WordParser()

        # متغیرهای کنترلی
        self.processing_files = False
        self.current_search_results = []
        self.selected_file_id = None

        # دیکشنری برای نگهداری ID فایل‌ها
        self.file_id_mapping = {}

        self.setup_ui()
        # نمایش پیش‌فرض همه فایل‌ها
        self.load_all_files()


    def setup_ui(self):
        """ایجاد رابط کاربری"""
        # فریم اصلی
        main_frame = ttk.Frame(self.root, padding="8")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # تنظیم responsive
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(2, weight=1)  # فضای اصلی برای لیست
        main_frame.rowconfigure(3, weight=0)  # فضای کم برای دکمه‌ها

        # بخش بالا - عنوان و کنترل‌ها
        self.setup_header(main_frame)

        # بخش جستجو
        self.setup_search_section(main_frame)

        # بخش لیست فایل‌ها
        self.setup_files_list(main_frame)

        # بخش دکمه‌های عمل (پایین)
        self.setup_action_buttons(main_frame)

        # نوار وضعیت
        self.setup_status_bar(main_frame)

    def setup_header(self, parent):
        """بخش هدر"""
        header_frame = ttk.Frame(parent)
        header_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 8))
        header_frame.columnconfigure(1, weight=1)

        # دکمه افزودن فایل - عرض بیشتر
        ttk.Button(header_frame, text="📁 افزودن فایل",
                   command=self.select_files, width=18).grid(row=0, column=0, padx=(0, 8))

        # عنوان
        title_label = ttk.Label(header_frame, text="جستجوگر کلمات کلیدی در فایل‌های ورد",
                                font=('Tahoma', 11, 'bold'))
        title_label.grid(row=0, column=1)

        # دکمه همه فایل‌ها - عرض بیشتر
        ttk.Button(header_frame, text="📋 نمایش همه",
                   command=self.show_all_files, width=18).grid(row=0, column=2)

    def setup_search_section(self, parent):
        """بخش جستجو"""
        search_frame = ttk.LabelFrame(parent, text="جستجو (جستجوی جزئی پشتیبانی می‌شود - کلمات کلیدی و کد نمونه)", padding="6")
        search_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 8))
        search_frame.columnconfigure(0, weight=1)

        # فریم جستجو
        search_entry_frame = ttk.Frame(search_frame)
        search_entry_frame.grid(row=0, column=0, sticky=(tk.W, tk.E))
        search_entry_frame.columnconfigure(0, weight=1)

        # جعبه جستجو
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(search_entry_frame, textvariable=self.search_var, font=('Tahoma', 10))
        search_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 8))
        search_entry.bind('<Return>', lambda e: self.search_keywords())
        search_entry.bind('<KeyRelease>', self.on_search_change)
        # منوی راست‌کلیک برای Paste
        search_menu = tk.Menu(search_entry, tearoff=0)
        search_menu.add_command(label="جایگذاری (Paste)", command=lambda: search_entry.event_generate('<<Paste>>'))
        def show_search_menu(event):
            search_menu.tk_popup(event.x_root, event.y_root)
        search_entry.bind('<Button-3>', show_search_menu)

        # دکمه جستجو
        ttk.Button(search_entry_frame, text="🔍 جستجو",
                   command=self.search_keywords, width=12).grid(row=0, column=1)

        # برچسب تعداد نتایج
        self.results_count_label = ttk.Label(search_frame, text="", font=('Tahoma', 9))
        self.results_count_label.grid(row=1, column=0, sticky=tk.W, pady=(5, 0))

    def setup_files_list(self, parent):
        """بخش لیست فایل‌ها"""
        list_frame = ttk.LabelFrame(parent, text="نتایج", padding="5")
        list_frame.grid(row=2, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 8))
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)

        # جدول فایل‌ها
        columns = ('نام فایل', 'کلمات کلیدی', 'تعداد', 'کد نمونه')
        self.file_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=16)

        # تنظیم ستون‌ها
        self.file_tree.heading('نام فایل', text='نام فایل')
        self.file_tree.heading('کلمات کلیدی', text='کلمات کلیدی (نمونه)')
        self.file_tree.heading('تعداد', text='تعداد')
        self.file_tree.heading('کد نمونه', text='کد نمونه')
        self.file_tree.column('کد نمونه', width=150)

        self.file_tree.column('نام فایل', width=220, minwidth=180)
        self.file_tree.column('کلمات کلیدی', width=450, minwidth=350)
        self.file_tree.column('تعداد', width=70, minwidth=60, anchor=tk.CENTER)

        # اسکرول بار
        scrollbar_v = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.file_tree.yview)
        self.file_tree.configure(yscrollcommand=scrollbar_v.set)

        scrollbar_h = ttk.Scrollbar(list_frame, orient=tk.HORIZONTAL, command=self.file_tree.xview)
        self.file_tree.configure(xscrollcommand=scrollbar_h.set)

        # چیدمان
        self.file_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar_v.grid(row=0, column=1, sticky=(tk.N, tk.S))
        scrollbar_h.grid(row=1, column=0, sticky=(tk.W, tk.E))

        # رفتار انتخاب
        self.file_tree.bind('<Double-1>', self.on_file_double_click)
        self.file_tree.bind('<<TreeviewSelect>>', self.on_file_select)
        # منوی راست‌کلیک برای نتایج
        tree_menu = tk.Menu(self.file_tree, tearoff=0)
        tree_menu.add_command(label="📋 نمایش کلمات کلیدی", command=self.show_keywords_details)
        tree_menu.add_command(label="📂 باز کردن فایل", command=self.open_selected_file)
        tree_menu.add_command(label="🗑️ حذف فایل", command=self.delete_selected_file)
        tree_menu.add_command(label="📋 کپی مسیر فایل", command=lambda: self.copy_selected_file_path())
        def show_tree_menu(event):
            item = self.file_tree.identify_row(event.y)
            if item:
                self.file_tree.selection_set(item)
                tree_menu.tk_popup(event.x_root, event.y_root)
        self.file_tree.bind('<Button-3>', show_tree_menu)

    def setup_action_buttons(self, parent):
        """دکمه‌های عمل"""
        buttons_frame = ttk.Frame(parent)
        buttons_frame.grid(row=3, column=0, pady=(8, 0))

        # دکمه‌ها با عرض مناسب
        ttk.Button(buttons_frame, text="📂 باز کردن فایل",
                   command=self.open_selected_file, width=20).pack(side=tk.LEFT, padx=5)

        ttk.Button(buttons_frame, text="📋 نمایش کلمات کلیدی",
                   command=self.show_keywords_details, width=25).pack(side=tk.LEFT, padx=5)

        ttk.Button(buttons_frame, text="🗑️ حذف فایل",
                   command=self.delete_selected_file, width=15).pack(side=tk.LEFT, padx=5)

        ttk.Button(buttons_frame, text="🔄 بروزرسانی",
                   command=self.refresh_list, width=15).pack(side=tk.LEFT, padx=5)

        ttk.Button(buttons_frame, text="🔄 بارگذاری کلمات کلیدی",
                   command=self.update_keywords_and_refresh, width=22).pack(side=tk.LEFT, padx=5)

    def setup_status_bar(self, parent):
        """نوار وضعیت"""
        self.status_var = tk.StringVar()
        self.status_var.set("آماده")

        status_frame = ttk.Frame(parent)
        status_frame.grid(row=4, column=0, sticky=(tk.W, tk.E), pady=(8, 0))

        ttk.Label(status_frame, textvariable=self.status_var,
                  relief=tk.SUNKEN, anchor=tk.W).pack(fill=tk.X)

        # progress bar
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(status_frame, variable=self.progress_var, mode='determinate')

    def select_files(self):
        """انتخاب فایل‌ها برای پردازش"""
        if self.processing_files:
            messagebox.showwarning("هشدار", "در حال پردازش فایل‌ها... لطفا صبر کنید")
            return

        file_paths = filedialog.askopenfilenames(
            title="انتخاب فایل‌های ورد",
            filetypes=[("فایل‌های ورد", "*.docx"), ("همه فایل‌ها", "*.*")]
        )

        if file_paths:
            # فیلتر فایل‌هایی که قبلاً اضافه نشده‌اند
            new_files = []
            existing_files = []

            for file_path in file_paths:
                if self.db_manager.file_exists(file_path):
                    existing_files.append(os.path.basename(file_path))
                else:
                    new_files.append(file_path)

            # نمایش فایل‌های تکراری
            if existing_files:
                message = f"فایل‌های زیر قبلاً اضافه شده‌اند:\n\n"
                for file_name in existing_files[:5]:  # نمایش ۵ فایل اول
                    message += f"• {file_name}\n"
                if len(existing_files) > 5:
                    message += f"و {len(existing_files) - 5} فایل دیگر..."

                messagebox.showinfo("فایل‌های تکراری", message)

            # پردازش فایل‌های جدید
            if new_files:
                self.process_files_with_progress(new_files)
            elif not new_files and existing_files:
                messagebox.showinfo("اطلاعات", "همه فایل‌های انتخابی قبلاً اضافه شده‌اند")

    def process_files_with_progress(self, file_paths):
        """پردازش فایل‌ها با ذخیره کد نمونه"""
        successful = 0
        failed = 0
        failed_files = []
        
        for file_path in file_paths:
            try:
                keywords, sample_codes = self.word_parser.extract_keywords_from_docx(file_path)
                # ذخیره اولین کد نمونه (در صورت وجود)
                if self.db_manager.add_file_with_keywords(file_path, keywords, sample_codes):
                    successful += 1
                else:
                    failed += 1
                    failed_files.append(os.path.basename(file_path))
            except Exception as e:
                failed += 1
                failed_files.append(os.path.basename(file_path))
                print(f"خطا در پردازش {file_path}: {e}")
        
        # نمایش نتایج
        self.show_processing_results(successful, failed, failed_files)

    def show_processing_results(self, successful, failed, failed_files):
        """نمایش نتایج پردازش"""
        message = f"نتایج پردازش:\n\n✅ موفق: {successful} فایل\n"

        if failed > 0:
            message += f"❌ ناموفق: {failed} فایل\n\n"
            message += "فایل‌های ناموفق:\n"
            for failed_file in failed_files[:10]:  # نمایش ۱۰ فایل اول
                message += f"• {failed_file}\n"
            if len(failed_files) > 10:
                message += f"و {len(failed_files) - 10} فایل دیگر..."

        messagebox.showinfo("نتایج پردازش", message)

        # بروزرسانی لیست
        self.load_all_files()
        self.ensure_up_to_date(file_id, file_path)


    def finish_processing(self):
        """پایان پردازش"""
        self.processing_files = False
        self.progress_bar.pack_forget()
        self.status_var.set("آماده")

    def update_keywords_for_all_files(self):
        """بررسی همه فایل‌های ورد و همگام‌سازی کلمات کلیدی دیتابیس با فایل ورد (افزودن و حذف)"""
        files = self.db_manager.get_all_files()
        for file_data in files:
            file_id = file_data['id']
            file_path = file_data['file_path']
            if os.path.exists(file_path):
                # بررسی تاریخ آخرین تغییر فایل
                last_modified = datetime.fromtimestamp(os.path.getmtime(file_path)).isoformat()
                db_keywords = set(self.db_manager.get_file_keywords(file_id))
                
                try:
                    # پردازش فایل ورد برای استخراج کلمات کلیدی جدید
                    doc_info = self.word_parser.process_document(file_path)
                    if doc_info:
                        new_keywords = set(doc_info['keywords'])
                        # افزودن کلمات جدید و حذف کلمات حذف‌شده
                        to_add = new_keywords - db_keywords
                        to_remove = db_keywords - new_keywords
                        
                        if to_add or to_remove:
                            with sqlite3.connect(self.db_manager.db_path) as conn:
                                cursor = conn.cursor()
                                # حذف همه کلمات قبلی
                                cursor.execute('DELETE FROM keywords WHERE file_id = ?', (file_id,))
                                # افزودن کلمات جدید
                                for keyword in new_keywords:
                                    cursor.execute('''INSERT INTO keywords (file_id, keyword) VALUES (?, ?)''', 
                                                 (file_id, keyword.strip()))
                                # بروزرسانی تاریخ آخرین تغییر
                                cursor.execute('''UPDATE files SET last_modified = ? WHERE id = ?''',
                                             (last_modified, file_id))
                                conn.commit()
                                print(f"✅ کلمات کلیدی بروز شدند برای: {file_data['file_name']}")
                                print(f"➕ اضافه شده: {len(to_add)}, ➖ حذف شده: {len(to_remove)}")
                except Exception as e:
                    print(f"❌ خطا در بروزرسانی کلمات کلیدی برای {file_data['file_name']}: {e}")

    def load_all_files(self):
        """بارگذاری همه فایل‌ها"""
        try:
            self.current_search_results = []
            self.file_id_mapping = {}  # پاک کردن mapping قبلی

            # پاکسازی جدول
            for item in self.file_tree.get_children():
                self.file_tree.delete(item)

            # دریافت همه فایل‌ها
            files = self.db_manager.get_all_files()

            for file_data in files:
                # تحضیر کلمات کلیدی برای نمایش
                keywords = file_data.get('all_keywords', '')
                if len(keywords) > 80:  # محدود کردن طول نمایش
                    keywords = keywords[:80] + "..."

                # اضافه کردن به جدول
                item_id = self.file_tree.insert('', 'end', values=(
                    file_data['file_name'],
                    keywords,
                    str(file_data['keyword_count']),
                    file_data.get('sample_code', '')  # ستون جدید
                ))

                # ذخیره ID فایل در mapping - این خط مهمه!
                self.file_id_mapping[item_id] = file_data['id']

            # بروزرسانی تعداد نتایج
            count = len(files)
            self.results_count_label.config(text=f"تعداد فایل‌ها: {count}")
            self.status_var.set(f"{count} فایل بارگذاری شد")

        except Exception as e:
            messagebox.showerror("خطا", f"خطا در بارگذاری فایل‌ها: {e}")

    def show_all_files(self):
        """نمایش همه فایل‌ها"""
        self.search_var.set("")  # پاک کردن جستجو
        self.load_all_files()

    def search_keywords(self):
        """جستجو در کلمات کلیدی و کد نمونه"""
        search_term = self.search_var.get().strip()
        search_term = self.word_parser.normalize_yeh(search_term)

        if not search_term:
            self.load_all_files()
            return

        try:
            self.file_id_mapping = {}
            self.file_tree.delete(*self.file_tree.get_children())

            # استفاده از جستجوی ترکیبی
            results = self.db_manager.search_combined(search_term)
            self.current_search_results = results

            for file_data in results:
                matching_keywords = file_data.get('matching_keywords', '')
                if len(matching_keywords) > 80:
                    matching_keywords = matching_keywords[:80] + "..."

                # نمایش تعداد تطبیق
                if 'match_count' in file_data and 'keyword_count' in file_data:
                    match_display = f"{file_data['match_count']}/{file_data['keyword_count']}"
                else:
                    match_display = "1"

                item_id = self.file_tree.insert('', 'end', values=(
                    file_data['file_name'],
                    matching_keywords,
                    match_display,
                    file_data.get('sample_code', '')  # نمایش کد نمونه
                ))

                self.file_id_mapping[item_id] = file_data['id']

            count = len(results)
            if count > 0:
                self.results_count_label.config(text=f"نتایج جستجو: {count} فایل")
                self.status_var.set(f"یافت شد: {count} فایل")
            else:
                self.results_count_label.config(text="نتیجه‌ای یافت نشد")
                self.status_var.set("نتیجه‌ای یافت نشد")

        except Exception as e:
            messagebox.showerror("خطا", f"خطا در جستجو: {e}")

    def on_search_change(self, event):
        """تغییر در جعبه جستجو"""
        # جستجوی لحظه‌ای (اختیاری)
        pass

    def on_file_select(self, event):
        """انتخاب فایل در جدول"""
        selection = self.file_tree.selection()
        if selection:
            item = selection[0]
            # استفاده از mapping به جای set/get که کار نمیکرد
            self.selected_file_id = self.file_id_mapping.get(item)

    def on_file_double_click(self, event):
        """کلیک دوبار روی فایل"""
        self.open_selected_file()

    def open_selected_file(self):
        """باز کردن فایل انتخابی"""
        if not self.selected_file_id:
            messagebox.showwarning("هشدار", "لطفا یک فایل انتخاب کنید")
            return

        try:
            # پیدا کردن مسیر فایل
            if self.current_search_results:
                # در حالت جستجو
                file_data = next((f for f in self.current_search_results
                                  if f['id'] == self.selected_file_id), None)
            else:
                # در حالت نمایش همه
                all_files = self.db_manager.get_all_files()
                file_data = next((f for f in all_files
                                  if f['id'] == self.selected_file_id), None)

            if not file_data:
                messagebox.showerror("خطا", "اطلاعات فایل یافت نشد")
                return

            file_path = file_data['file_path']

            # بررسی وجود فایل
            if not os.path.exists(file_path):
                response = messagebox.askyesno(
                    "فایل یافت نشد",
                    f"فایل در مسیر زیر یافت نشد:\n{file_path}\n\nآیا مایلید آن را از لیست حذف کنید؟"
                )
                if response:
                    self.delete_selected_file()
                return

            # باز کردن فایل
            if platform.system() == 'Darwin':  # macOS
                subprocess.call(('open', file_path))
            elif platform.system() == 'Windows':  # Windows
                os.startfile(file_path)
            else:  # Linux
                subprocess.call(('xdg-open', file_path))

            self.status_var.set(f"فایل باز شد: {file_data['file_name']}")

        except Exception as e:
            messagebox.showerror("خطا", f"خطا در باز کردن فایل: {e}")

    def show_keywords_details(self):
        """نمایش جزئیات کلمات کلیدی"""
        if not self.selected_file_id:
            messagebox.showwarning("هشدار", "لطفا یک فایل انتخاب کنید")
            return

        try:
            # دریافت کلمات کلیدی
            keywords = self.db_manager.get_file_keywords(self.selected_file_id)

            if not keywords:
                messagebox.showinfo("اطلاعات", "هیچ کلمه کلیدی برای این فایل یافت نشد")
                return

            # پیدا کردن نام فایل
            selection = self.file_tree.selection()
            if selection:
                file_name = self.file_tree.item(selection[0])['values'][0]
            else:
                file_name = "فایل انتخابی"

            # ایجاد پنجره جزئیات
            self.show_keywords_window(file_name, keywords)

        except Exception as e:
            messagebox.showerror("خطا", f"خطا در نمایش کلمات کلیدی: {e}")

    def show_keywords_window(self, file_name, keywords):
        """پنجره نمایش کلمات کلیدی"""
        detail_window = tk.Toplevel(self.root)
        detail_window.title(f"کلمات کلیدی: {file_name}")
        detail_window.geometry("600x500")
        detail_window.grab_set()  # modal

        # فریم اصلی
        main_frame = ttk.Frame(detail_window, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # عنوان
        title_label = ttk.Label(main_frame, text=f"کلمات کلیدی فایل: {file_name}",
                                font=('Tahoma', 10, 'bold'))
        title_label.pack(pady=(0, 10))

        # تعداد
        count_label = ttk.Label(main_frame, text=f"تعداد: {len(keywords)} کلمه")
        count_label.pack(pady=(0, 5))

        # لیست کلمات
        listbox_frame = ttk.Frame(main_frame)
        listbox_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        # Listbox + Scrollbar
        listbox = tk.Listbox(listbox_frame, font=('Tahoma', 9),
                             selectmode=tk.EXTENDED)  # امکان انتخاب چندگانه
        scrollbar_list = ttk.Scrollbar(listbox_frame, orient=tk.VERTICAL,
                                       command=listbox.yview)
        listbox.configure(yscrollcommand=scrollbar_list.set)

        # اضافه کردن کلمات
        for i, keyword in enumerate(keywords, 1):
            listbox.insert(tk.END, f"{i}. {keyword}")

        # چیدمان
        listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar_list.pack(side=tk.RIGHT, fill=tk.Y)

        # دکمه‌های عمل
        buttons_frame = ttk.Frame(main_frame)
        buttons_frame.pack(pady=5)

        def copy_to_clipboard():
            """کپی کردن همه کلمات"""
            text = "\n".join(keywords)
            detail_window.clipboard_clear()
            detail_window.clipboard_append(text)
            messagebox.showinfo("کپی شد", "همه کلمات کپی شدند")

        def copy_selected():
            """کپی کردن کلمات انتخابی"""
            selected = listbox.curselection()
            if selected:
                selected_keywords = [keywords[i] for i in selected]
                text = "\n".join(selected_keywords)
                detail_window.clipboard_clear()
                detail_window.clipboard_append(text)
                messagebox.showinfo("کپی شد", f"{len(selected_keywords)} کلمه کپی شد")
            else:
                messagebox.showwarning("هشدار", "لطفا کلماتی را انتخاب کنید")

        ttk.Button(buttons_frame, text="📋 کپی همه",
                   command=copy_to_clipboard, width=15).pack(side=tk.LEFT, padx=5)
        ttk.Button(buttons_frame, text="📋 کپی انتخابی",
                   command=copy_selected, width=18).pack(side=tk.LEFT, padx=5)
        ttk.Button(buttons_frame, text="✖️ بستن",
                   command=detail_window.destroy, width=12).pack(side=tk.LEFT, padx=5)

    def delete_selected_file(self):
        """حذف فایل انتخابی"""
        if not self.selected_file_id:
            messagebox.showwarning("هشدار", "لطفا یک فایل انتخاب کنید")
            return

        # پیدا کردن نام فایل
        selection = self.file_tree.selection()
        if selection:
            file_name = self.file_tree.item(selection[0])['values'][0]
        else:
            file_name = "فایل انتخابی"

        # تایید حذف
        response = messagebox.askyesno(
            "تایید حذف",
            f"آیا مطمئن هستید که می‌خواهید این فایل را از لیست حذف کنید؟\n\n{file_name}\n\n(فایل اصلی حذف نمی‌شود)"
        )

        if response:
            try:
                success = self.db_manager.delete_file(self.selected_file_id)
                if success:
                    messagebox.showinfo("حذف موفق", "فایل از لیست حذف شد")

                    # بروزرسانی نمایش
                    if self.search_var.get().strip():
                        self.search_keywords()  # اگر در حالت جستجو بود
                    else:
                        self.load_all_files()  # اگر در حالت نمایش همه بود

                    self.selected_file_id = None
                else:
                    messagebox.showerror("خطا", "خطا در حذف فایل")

            except Exception as e:
                messagebox.showerror("خطا", f"خطا در حذف فایل: {e}")

    def refresh_list(self):
        """بروزرسانی لیست"""
        if self.search_var.get().strip():
            self.search_keywords()
        else:
            self.load_all_files()

        self.status_var.set("لیست بروزرسانی شد")

    def copy_selected_file_path(self):
        """کپی مسیر فایل انتخابی به کلیپ‌بورد"""
        selection = self.file_tree.selection()
        if selection:
            file_id = self.file_id_mapping.get(selection[0])
            if file_id:
                files = self.db_manager.get_all_files()
                for file_data in files:
                    if file_data['id'] == file_id:
                        self.root.clipboard_clear()
                        self.root.clipboard_append(file_data['file_path'])
                        self.status_var.set("مسیر فایل کپی شد")
                        break
                    
    def ensure_up_to_date(self, file_id, file_path):
        """اگر فایل روی دیسک تغییر کرده، کلمات را دوباره بخوان."""
        # دریافت last_modified از DB
        with sqlite3.connect(self.db_manager.db_path) as conn:
            c = conn.cursor()
            c.execute("SELECT last_modified FROM files WHERE id=?", (file_id,))
            db_last = c.fetchone()[0]
        disk_last = datetime.fromtimestamp(os.path.getmtime(file_path)).isoformat()
        if disk_last != db_last:
            # پردازش مجدد
            info = self.word_parser.process_document(file_path)
            if info:
                self.db_manager.update_keywords_for_file(file_id, file_path, info['keywords'])

    def update_keywords_and_refresh(self):
        """همگام‌سازی کلمات کلیدی با فایل ورد و بروزرسانی لیست"""
        self.update_keywords_for_all_files()
        self.refresh_list()
        self.status_var.set("کلمات کلیدی با فایل ورد به‌روزرسانی شد")


# تست
if __name__ == "__main__":
    root = tk.Tk()
    app = WordKeywordSearchApp(root)
    root.mainloop()