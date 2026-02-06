# وارد کردن ماژول‌های مورد نیاز
from flask import Flask, render_template, request, redirect, url_for, g, session  # وارد کردن ماژول‌های Flask برای ساخت اپ و مدیریت درخواست‌ها
import sqlite3  # وارد کردن ماژول SQLite برای دیتابیس
from datetime import datetime # وارد کردن ماژول تاریخ برای زمان‌بندی
from zoneinfo import ZoneInfo # وارد کردن ماژول منظقه‌های زمانی برای تنظیم منطقه زمانی به ایران
import jdatetime # وارد کردن ماژول تاریخ جلالی برای تبدیل تاریخ میلادی به جلالی (شمسی)

# ایجاد اپلیکیشن Flask
app = Flask(__name__)  # ساخت شیء اپلیکیشن Flask
app.secret_key = 'your_secret_key'  # تنظیم کلید مخفی برای مدیریت سشن

# تعریف دسته‌بندی‌ها
CATEGORIES = ['کار', 'تحصیل', 'شخصی', 'دانشگاه']  # تعریف لیست دسته‌بندی‌های وظایف

# تابع راه‌اندازی دیتابیس
def init_db():
    """این تابع دیتابیس را ایجاد یا به‌روزرسانی می‌کند."""
    conn = sqlite3.connect('tasks.db') # اتصال به دیتابیس tasks.db
    cursor = conn.cursor() # ایجاد کورسور برای اجرای کوئری‌ها
    # ایجاد جدول کاربران
    cursor.execute('''CREATE TABLE IF NOT EXISTS users
                     (id INTEGER PRIMARY KEY AUTOINCREMENT,
                      username TEXT UNIQUE NOT NULL,
                      password TEXT NOT NULL,
                      email TEXT)''') # ساخت جدول users با ستون‌های id, username, password, email
    # ایجاد جدول وظایف با تاریخ ایجاد
    cursor.execute('''CREATE TABLE IF NOT EXISTS tasks
                     (id INTEGER PRIMARY KEY AUTOINCREMENT,
                      task TEXT NOT NULL,
                      due_date TEXT,
                      category TEXT,
                      completed BOOLEAN NOT NULL,
                      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')  # ساخت جدول tasks با ستون‌های id, task, due_date, category, completed, created_at
    conn.commit() # ذخیره تغییرات دیتابیس

# تابع عملیات دیتابیس
def db_operation(query, params):
    """عملیات‌های دیتابیس (درج، به‌روزرسانی، حذف) را انجام می‌دهد."""
    conn = sqlite3.connect('tasks.db') # اتصال به دیتابیس
    cursor = conn.cursor()  # ایجاد کورسور
    cursor.execute(query, params)  # اجرای کوئری با پارامترها
    conn.commit()  # ذخیره تغییرات
    return cursor.lastrowid if 'INSERT' in query else None  # برگردوندن آخرین id اگه درج باشه

# تابع گرفتن وظایف
def get_tasks(filter_type='all', category_filter=None, search_query=None):
    """وظایف را با فیلترهای مختلف از دیتابیس برمی‌گرداند."""
    query = 'SELECT * FROM tasks'  # کوئری پایه برای انتخاب همه وظایف
    params = []  # لیست پارامترها
    conditions = []  # لیست شرایط فیلتر
    if filter_type == 'completed':  # اگه فیلتر انجام‌شده باشه
        conditions.append('completed = ?')  # اضافه کردن شرط completed
        params.append(True)  # مقدار True برای completed
    elif filter_type == 'pending':  # اگه فیلتر در انتظار باشه
        conditions.append('completed = ?')  # اضافه کردن شرط completed
        params.append(False)  # مقدار False برای completed
    if category_filter:  # اگه دسته‌بندی فیلتر باشه
        conditions.append('category = ?')  # اضافه کردن شرط category
        params.append(category_filter)  # مقدار دسته‌بندی
    if search_query:  # اگه جستجو باشه
        conditions.append('task LIKE ?')  # اضافه کردن شرط جستجو
        params.append(f'%{search_query}%')  # مقدار جستجو با wildcard
    if conditions:  # اگه شرطی وجود داشت
        query += ' WHERE ' + ' AND '.join(conditions)  # اضافه کردن WHERE به کوئری
    conn = sqlite3.connect('tasks.db') # اتصال به دیتابیس
    conn.row_factory = sqlite3.Row  # تنظیم ردیف‌ها به فرمت دیکشنری
    cursor = conn.cursor()  # ایجاد کورسور
    cursor.execute(query, params)  # اجرای کوئری    
    return [dict(row) for row in cursor.fetchall()]  # برگردوندن لیست وظایف به‌صورت دیکشنری

# قبل از هر درخواست، کاربر را چک می‌کند
@app.before_request
def load_user():
    """کاربر واردشده را از سشن بارگذاری می‌کند."""
    if 'user_id' in session:  # اگه user_id تو سشن باشه
        conn = sqlite3.connect('tasks.db') # اتصال به دیتابیس
        cursor = conn.cursor()  # ایجاد کورسور
        cursor.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],))  # انتخاب کاربر با id
        g.user = cursor.fetchone()  # ذخیره کاربر تو متغیر سراسری g

# فیلتر جینجا برای تبدیل تاریخ میلادی به شمسی
@app.template_filter("to_jalali")
def to_jalali(value):
    if not value:
        return ""
    # تبدیل تاریخ و ساعت به datetime
    dt = datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
    # تبدیل آبجکت datetime به تاریخ جلالی
    j = jdatetime.datetime.fromgregorian(datetime=dt)
    return j.strftime("%Y/%m/%d %H:%M")

# صفحه ثبت‌نام
@app.route('/register', methods=['GET', 'POST'])
def register():
    """صفحه ثبت‌نام کاربر را مدیریت می‌کند و اطلاعات را به دیتابیس اضافه می‌کند."""
    if request.method == 'POST':  # اگه درخواست POST باشه
        username = request.form.get('username')  # گرفتن نام کاربری از فرم
        password = request.form.get('password')  # گرفتن رمز از فرم
        email = request.form.get('email')  # گرفتن ایمیل از فرم
        if not username or not password or not email:  # اگه یکی خالی باشه
            return render_template('register.html', error='همه فیلدها الزامی هستند') # برگشت با خطا
        conn = sqlite3.connect('tasks.db') # اتصال به دیتابیس
        c = conn.cursor()  # ایجاد کورسور
        c.execute('SELECT * FROM users WHERE username = ?', (username,))  # چک کردن نام کاربری تکراری
        if c.fetchone():  # اگه کاربر پیدا شد
            return render_template('register.html', error='نام کاربری قبلاً استفاده شده است')  # برگشت با خطا
        db_operation('INSERT INTO users (username, password, email) VALUES (?, ?, ?)', (username, password, email))  # درج کاربر جدید
        return redirect(url_for('login'))  # هدایت به صفحه ورود
    return render_template('register.html')  # رندر صفحه ثبت‌نام

# صفحه ورود
@app.route('/login', methods=['GET', 'POST'])
def login():
    """صفحه ورود کاربر را مدیریت می‌کند."""
    if request.method == 'POST':  # اگه درخواست POST باشه
        username = request.form.get('username')  # گرفتن نام کاربری از فرم
        password = request.form.get('password')  # گرفتن رمز از فرم
        conn = sqlite3.connect('tasks.db') # اتصال به دیتابیس
        conn.row_factory = sqlite3.Row #تنظیم ردیف هابه فرمت دیکشنری 
        c = conn.cursor()  # ایجاد کورسور
        c.execute('SELECT * FROM users WHERE username = ? AND password = ?', (username, password))  # انتخاب کاربر
        user = c.fetchone()  # گرفتن اولین ردیف
        if user:  # اگه کاربر پیدا شد
            session['user_id'] = user['id']  # ست کردن id کاربر تو سشن
            return redirect(url_for('index'))  # هدایت به صفحه اصلی
        else:  # اگه کاربر پیدا نشد
            return render_template('login.html', error='نام کاربری یا رمز اشتباه است')  # برگشت با خطا
    return render_template('login.html')  # رندر صفحه ورود

# صفحه اصلی
@app.route('/', methods=['GET', 'POST'])
def index():
    """صفحه اصلی با لیست وظایف و فیلترها را نمایش می‌دهد."""
    if not hasattr(g, 'user'):  # اگه کاربر وارد نشده باشه
        return redirect(url_for('login'))  # هدایت به صفحه ورود
    error = request.args.get('error')
    if request.method == 'POST': # اگر متد POST باشه: اضافه‌کردن وظیفه
        task = request.form.get('task')  # گرفتن متن وظیفه
        due_date = request.form.get('due_date')  # گرفتن تاریخ
        category = request.form.get('category')  # گرفتن دسته‌بندی
        if task and category in CATEGORIES:  # اگه وظیفه و دسته‌بندی معتبر باشه
            now = datetime.now(ZoneInfo('Asia/Tehran')).strftime('%Y-%m-%d %H:%M:%S') # گرفتن تاریخ و ساعت فعلی با منطقه زمانی ایران
            db_operation('INSERT INTO tasks (task, due_date, category, completed, created_at) VALUES (?, ?, ?, ?, ?)', (task, due_date, category, False, now))  # درج وظیفه جدید
        else:
            error = 'وظیفه یا دسته‌بندی نامعتبر است'

    filter_type = request.args.get('filter', 'all')  # گرفتن نوع فیلتر
    category_filter = request.args.get('category')  # گرفتن دسته‌بندی فیلتر
    search_query = request.args.get('search', '')  # گرفتن عبارت جستجو
    tasks = get_tasks(filter_type, category_filter, search_query)  # گرفتن وظایف با فیلترها
    return render_template('index.html', tasks=tasks, filter_type=filter_type, category_filter=category_filter, categories=CATEGORIES, search_query=search_query, error=error)  # رندر صفحه اصلی

# حذف وظیفه
@app.route('/delete/<int:task_id>')
def delete_task(task_id):
    """وظیفه را با شناسه مشخص حذف می‌کند."""
    if not hasattr(g, 'user'):  # اگه کاربر وارد نشده باشه
        return redirect(url_for('login'))  # هدایت به صفحه ورود
    db_operation('DELETE FROM tasks WHERE id = ?', (task_id,))  # حذف وظیفه با id
    return redirect(url_for('index'))  # هدایت به صفحه اصلی

# علامت‌گذاری وظیفه
@app.route('/complete/<int:task_id>')
def complete_task(task_id):
    """وضعیت وظیفه را به انجام‌شده تغییر می‌دهد."""
    if not hasattr(g, 'user'):  # اگه کاربر وارد نشده باشه
        return redirect(url_for('login'))  # هدایت به صفحه ورود
    db_operation('UPDATE tasks SET completed = ? WHERE id = ?', (True, task_id))  # به‌روزرسانی به انجام‌شده
    return redirect(url_for('index'))  # هدایت به صفحه اصلی

# ویرایش وظیفه
@app.route('/edit/<int:task_id>', methods=['GET', 'POST'])
def edit_task(task_id):
    """وظیفه را برای ویرایش لود یا به‌روزرسانی می‌کند."""
    if not hasattr(g, 'user'):  # اگه کاربر وارد نشده باشه
        return redirect(url_for('login'))  # هدایت به صفحه ورود
    if request.method == 'POST':  # اگه درخواست POST باشه
        task = request.form.get('task')  # گرفتن متن وظیفه
        due_date = request.form.get('due_date')  # گرفتن تاریخ
        category = request.form.get('category')  # گرفتن دسته‌بندی
        if task and category in CATEGORIES:  # اگه معتبر باشه
            db_operation('UPDATE tasks SET task = ?, due_date = ?, category = ? WHERE id = ?', (task, due_date, category, task_id))  # به‌روزرسانی وظیفه
            return redirect(url_for('index'))  # هدایت به صفحه اصلی
    tasks = get_tasks()  # گرفتن همه وظایف
    task = next((t for t in tasks if t['id'] == task_id), None)  # پیدا کردن وظیفه با id
    return render_template('edit.html', task=task, categories=CATEGORIES)  # رندر صفحه ویرایش

# صفحه پروفایل
@app.route('/profile', methods=['GET', 'POST'])
def profile():
    """صفحه پروفایل برای تغییر رمز و ایمیل را مدیریت می‌کند."""
    if not hasattr(g, 'user'):  # اگه کاربر وارد نشده باشه
        return redirect(url_for('login'))  # هدایت به صفحه ورود
    if request.method == 'POST':  # اگه درخواست POST باشه
        new_password = request.form.get('password')  # گرفتن رمز جدید
        new_email = request.form.get('email')  # گرفتن ایمیل جدید
        db_operation('UPDATE users SET password = ?, email = ? WHERE id = ?', (new_password, new_email, g.user['id']))  # به‌روزرسانی پروفایل
    return render_template('profile.html', user=g.user)  # رندر صفحه پروفایل

@app.route('/logout')
def logout():
    """خروج از حساب کاربری"""
    session.clear() # پاک‌سازی سشن
    return redirect(url_for('login')) # هدایت به صفحه ورود

# اجرای برنامه
init_db()  # راه‌اندازی دیتابیس
app.run(debug=True, host='127.0.0.1', port='5000')  # اجرای اپ با حالت دیباگ
