# generate_portable_zip.py - يولد ملف ZIP كاملاً للتطبيق
import os
import zipfile
import sys

def generate_zip():
    # قائمة الملفات المطلوبة
    files_structure = {
        "": [
            "main.py",
            "requirements.txt",
            "buildozer.spec",
        ],
        "screens": [
            "login_screen.py",
            "scanner_screen.py",
            "admin_screen.py",
            "add_product_screen.py",
            "reports_screen.py",
            "__init__.py"
        ],
        "models": [
            "database.py",
            "sync_manager.py",
            "__init__.py"
        ],
        "utils": [
            "excel_export.py",
            "barcode_scanner.py",
            "validators.py",
            "__init__.py"
        ],
        "assets": []
    }
    
    # محتوى كل ملف
    file_contents = {
        "main.py": '''
import os
from kivymd.app import MDApp
from kivy.core.window import Window
from kivy.uix.screenmanager import ScreenManager, NoTransition
from screens.login_screen import LoginScreen
from screens.scanner_screen import ScannerScreen
from screens.admin_screen import AdminScreen
from screens.add_product_screen import AddProductScreen
from screens.reports_screen import ReportsScreen
from models.database import init_db

Window.size = (360, 640)
Window.softinput_mode = 'below_target'

class InventoryApp(MDApp):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.user_id = None
        self.user_role = None
        self.user_branch = None
    
    def build(self):
        self.title = "نظام المخزون المتعدد"
        self.theme_cls.theme_style = "Light"
        self.theme_cls.primary_palette = "Blue"
        
        init_db()
        
        sm = ScreenManager(transition=NoTransition())
        sm.add_widget(LoginScreen(name='login'))
        sm.add_widget(ScannerScreen(name='scanner'))
        sm.add_widget(AdminScreen(name='admin'))
        sm.add_widget(AddProductScreen(name='add_product'))
        sm.add_widget(ReportsScreen(name='reports'))
        
        return sm
    
    def on_start(self):
        try:
            from android.permissions import request_permissions, Permission
            request_permissions([Permission.CAMERA, Permission.WRITE_EXTERNAL_STORAGE, Permission.READ_EXTERNAL_STORAGE])
        except:
            pass

if __name__ == '__main__':
    InventoryApp().run()
''',

        "requirements.txt": '''
kivy
kivymd
SQLAlchemy>=2.0.23
pandas>=2.1.3
openpyxl>=3.1.2
Pillow>=10.1.0
python-barcode>=0.15.1
opencv-python>=4.8.1.78
pyzbar>=0.1.9
''',

        "buildozer.spec": '''
[app]
title = نظام المخزون المتعدد
package.name = inventoryapp
package.domain = org.inventory
source.dir = .
source.include_exts = py,png,jpg,jpeg,ttf,db
version = 1.0
requirements = python3==3.11,kivy==2.3.0,kivymd==1.1.1,SQLAlchemy==2.0.23,pandas==2.1.3,openpyxl==3.1.2,opencv-python==4.8.1.78,pyzbar==0.1.9,Pillow==10.1.0,python-barcode==0.15.1
orientation = portrait
fullscreen = 0
android.permissions = CAMERA,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE
android.api = 31
android.minapi = 21
android.ndk = 25b
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
''',

        "screens/login_screen.py": '''
from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.textfield import MDTextField
from kivymd.uix.button import MDRaisedButton
from kivymd.uix.label import MDLabel
from kivymd.uix.dialog import MDDialog
from models.database import get_session, User
from kivy.metrics import dp

class LoginScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.build_ui()
    
    def build_ui(self):
        layout = MDBoxLayout(orientation='vertical', padding=dp(20), spacing=dp(20), pos_hint={'center_y': 0.5})
        
        layout.add_widget(MDLabel(text="📦 نظام المخزون", halign="center", font_style="H4", theme_text_color="Primary", size_hint_y=0.2))
        
        self.username = MDTextField(hint_text="اسم المستخدم", mode="fill", size_hint_x=0.9, pos_hint={'center_x': 0.5})
        layout.add_widget(self.username)
        
        self.password = MDTextField(hint_text="كلمة المرور", password=True, mode="fill", size_hint_x=0.9, pos_hint={'center_x': 0.5})
        layout.add_widget(self.password)
        
        login_btn = MDRaisedButton(text="دخول", size_hint_x=0.6, pos_hint={'center_x': 0.5}, on_release=self.do_login)
        layout.add_widget(login_btn)
        
        self.add_widget(layout)
    
    def do_login(self, *args):
        session = get_session()
        user = session.query(User).filter_by(username=self.username.text, password=self.password.text).first()
        session.close()
        
        if user:
            self.manager.user_id = user.id
            self.manager.user_role = user.role
            self.manager.user_branch = user.branch
            
            if user.role == 'admin':
                self.manager.current = 'admin'
            else:
                self.manager.current = 'scanner'
        else:
            self.show_error("اسم المستخدم أو كلمة المرور غير صحيحة")
    
    def show_error(self, text):
        dialog = MDDialog(title="خطأ", text=text, buttons=[MDRaisedButton(text="حسناً", on_release=lambda x: dialog.dismiss())])
        dialog.open()
''',

        "screens/scanner_screen.py": '''
from kivymd.uix.screen import MDScreen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.camera import Camera
from kivy.clock import Clock
from kivymd.uix.textfield import MDTextField
from kivymd.uix.button import MDRaisedButton
from kivymd.uix.label import MDLabel
from kivymd.uix.dialog import MDDialog
from utils.barcode_scanner import scan_barcode_from_camera
from models.database import get_session, Product, Transaction
from models.sync_manager import sync_manager
from kivy.metrics import dp

class ScannerScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.current_product = None
        self.scanning = False
        self.build_ui()
    
    def build_ui(self):
        layout = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        
        layout.add_widget(MDLabel(text="📷 مسح الباركود", halign="center", font_style="H5", size_hint_y=0.1))
        
        self.camera = Camera(resolution=(640, 480), play=True, size_hint_y=0.5)
        layout.add_widget(self.camera)
        
        self.product_info = MDLabel(text="وجه الكاميرا للبارкود", halign="center", font_style="Body1", size_hint_y=0.15)
        layout.add_widget(self.product_info)
        
        self.quantity_field = MDTextField(hint_text="الكمية المضافة", mode="fill", disabled=True, input_filter="float", size_hint_x=0.9, pos_hint={'center_x': 0.5})
        layout.add_widget(self.quantity_field)
        
        btn_layout = BoxLayout(size_hint_y=0.15, spacing=dp(10), padding=dp(10))
        
        self.save_btn = MDRaisedButton(text="💾 حفظ", disabled=True, on_release=self.save_quantity)
        btn_layout.add_widget(self.save_btn)
        
        self.clear_btn = MDRaisedButton(text="🔄 مسح", on_release=self.clear_form)
        btn_layout.add_widget(self.clear_btn)
        
        layout.add_widget(btn_layout)
        self.add_widget(layout)
        
        Clock.schedule_interval(self.scan_frame, 0.5)
    
    def scan_frame(self, dt):
        if not self.scanning and self.camera.texture:
            barcode = scan_barcode_from_camera(self.camera.texture)
            if barcode:
                self.on_barcode_found(barcode)
    
    def on_barcode_found(self, barcode):
        self.scanning = True
        session = get_session()
        product = session.query(Product).filter((Product.barcode == barcode) | (Product.code1 == barcode) | (Product.code2 == barcode)).first()
        session.close()
        
        if product:
            self.current_product = product
            self.product_info.text = f"📦 {product.name}\\n💰 سعر البيع: {product.sell_price} جنيه\\n📊 الكمية الحالية: {product.quantity}"
            self.quantity_field.disabled = False
            self.save_btn.disabled = False
            self.quantity_field.focus = True
            self.quantity_field.text = ""
        else:
            self.show_error("⚠️ المنتج غير موجود في قاعدة البيانات")
        
        Clock.schedule_once(lambda x: setattr(self, 'scanning', False), 1)
    
    def save_quantity(self, instance):
        if not self.current_product:
            return
        
        try:
            qty = float(self.quantity_field.text or 0)
            if qty <= 0:
                self.show_error("الرجاء إدخال كمية صحيحة")
                return
            
            sync_manager.add_operation('add_quantity', self.current_product.id, {'barcode': self.current_product.barcode, 'quantity_added': qty, 'new_quantity': self.current_product.quantity + qty}, self.manager.user_id, self.manager.user_branch, self.current_product.barcode)
            
            session = get_session()
            product = session.query(Product).get(self.current_product.id)
            product.quantity += qty
            product.total_buy = product.quantity * product.buy_price
            
            transaction = Transaction(product_id=product.id, user_id=self.manager.user_id, quantity_added=qty, branch=self.manager.user_branch)
            session.add(transaction)
            session.commit()
            session.close()
            
            self.show_success(f"✅ تمت إضافة {qty} إلى {product.name}")
            self.clear_form()
            
        except ValueError:
            self.show_error("الرجاء إدخال رقم صحيح")
    
    def clear_form(self, instance=None):
        self.current_product = None
        self.product_info.text = "وجه الكاميرا للباركود"
        self.quantity_field.text = ""
        self.quantity_field.disabled = True
        self.save_btn.disabled = True
        self.scanning = False
    
    def show_error(self, text):
        dialog = MDDialog(title="خطأ", text=text)
        dialog.open()
        Clock.schedule_once(lambda x: dialog.dismiss(), 2)
    
    def show_success(self, text):
        dialog = MDDialog(title="نجاح", text=text)
        dialog.open()
        Clock.schedule_once(lambda x: dialog.dismiss(), 2)
''',

        "screens/admin_screen.py": '''
from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDRaisedButton
from kivymd.uix.label import MDLabel
from kivymd.uix.dialog import MDDialog
from utils.excel_export import clear_all_quantities, export_master_file
from models.sync_manager import sync_manager
from kivy.metrics import dp
from kivy.clock import Clock

class AdminScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.build_ui()
    
    def build_ui(self):
        layout = MDBoxLayout(orientation='vertical', padding=dp(20), spacing=dp(20))
        
        layout.add_widget(MDLabel(text="🔧 لوحة المسؤول", halign="center", font_style="H4", size_hint_y=0.2))
        
        actions = [("➕ إضافة منتج جديد", self.add_product), ("📊 التقارير", self.show_reports), ("📥 تصدير Excel", self.export_excel), ("🗑️ مسح كل الكميات", self.clear_quantities), ("🔄 مزامنة يدوية", self.manual_sync), ("❌ تسجيل الخروج", self.logout)]
        
        for text, callback in actions:
            btn = MDRaisedButton(text=text, size_hint=(0.8, None), height=dp(50), pos_hint={'center_x': 0.5}, on_release=callback)
            layout.add_widget(btn)
        
        self.sync_info = MDLabel(text="جاري تحميل حالة المزامنة...", halign="center", size_hint_y=0.3)
        layout.add_widget(self.sync_info)
        
        self.add_widget(layout)
        Clock.schedule_interval(self.update_sync_status, 5)
    
    def update_sync_status(self, dt):
        status = sync_manager.get_status()
        self.sync_info.text = f"""📶 الحالة: {status['status']}
⏳ عمليات معلقة: {status['pending']}
🕐 آخر مزامنة: {status['last_sync']}"""
    
    def add_product(self, instance):
        self.manager.current = 'add_product'
    
    def show_reports(self, instance):
        self.manager.current = 'reports'
    
    def export_excel(self, instance):
        file_path = export_master_file()
        if file_path:
            self.show_dialog("نجاح", f"تم تصدير الملف:\\n{file_path}")
        else:
            self.show_dialog("خطأ", "لم يتم العثور على ملف رئيسي")
    
    def clear_quantities(self, instance):
        dialog = MDDialog(title="⚠️ تأكيد", text="هل أنت متأكد من مسح جميع الكميات؟", buttons=[MDRaisedButton(text="نعم", on_release=lambda x: self._confirm_clear()), MDRaisedButton(text="لا", on_release=lambda x: dialog.dismiss())])
        dialog.open()
    
    def _confirm_clear(self):
        clear_all_quantities()
        self.show_dialog("تم", "تم مسح جميع الكميات بنجاح")
    
    def manual_sync(self, instance):
        if sync_manager.force_sync():
            self.show_dialog("مزامنة", "تم بدء المزامنة اليدوية")
        else:
            self.show_dialog("خطأ", "لا يوجد اتصال بالإنترنت")
    
    def logout(self, instance):
        self.manager.user_id = None
        self.manager.user_role = None
        self.manager.current = 'login'
    
    def show_dialog(self, title, text):
        dialog = MDDialog(title=title, text=text)
        dialog.open()
        Clock.schedule_once(lambda x: dialog.dismiss(), 2)
''',

        "screens/add_product_screen.py": '''
from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.textfield import MDTextField
from kivymd.uix.button import MDRaisedButton
from kivymd.uix.label import MDLabel
from kivymd.uix.dialog import MDDialog
from models.database import get_session, Product
from models.sync_manager import sync_manager
from kivy.clock import Clock
from kivy.metrics import dp

class AddProductScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.build_ui()
    
    def build_ui(self):
        layout = MDBoxLayout(orientation='vertical', padding=dp(20), spacing=dp(15))
        
        layout.add_widget(MDLabel(text="➕ إضافة منتج جديد", halign="center", font_style="H5"))
        
        fields = [('name', "اسم المنتج*"), ('barcode', "الباركود*"), ('code1', "كود الصنف 1"), ('code2', "كود الصنف 2"), ('buy_price', "سعر الشراء*"), ('sell_price', "سعر البيع"), ('quantity', "الكمية الأولية*"), ('other_codes', "أكواد أخرى (مفصولة بفواصل)")]
        
        self.field_widgets = {}
        
        for key, hint in fields:
            field = MDTextField(hint_text=hint, mode="fill")
            if 'price' in key or 'quantity' in key:
                field.input_filter = 'float'
            self.field_widgets[key] = field
            layout.add_widget(field)
        
        layout.add_widget(MDLabel(text="* حقول مطلوبة", halign="right", font_style="Caption"))
        
        btn_layout = MDBoxLayout(size_hint_y=0.2, spacing=dp(10))
        
        btn_layout.add_widget(MDRaisedButton(text="💾 حفظ", on_release=self.save_product))
        btn_layout.add_widget(MDRaisedButton(text="❌ إغلاق", on_release=lambda x: setattr(self.manager, 'current', 'admin')))
        
        layout.add_widget(btn_layout)
        self.add_widget(layout)
    
    def save_product(self, instance):
        required = ['name', 'barcode', 'buy_price', 'quantity']
        for key in required:
            if not self.field_widgets[key].text.strip():
                self.show_error(f"الحقل {self.field_widgets[key].hint_text} مطلوب")
                return
        
        try:
            data = {
                'name': self.field_widgets['name'].text,
                'barcode': self.field_widgets['barcode'].text,
                'code1': self.field_widgets['code1'].text,
                'code2': self.field_widgets['code2'].text,
                'buy_price': float(self.field_widgets['buy_price'].text or 0),
                'sell_price': float(self.field_widgets['sell_price'].text or 0),
                'quantity': float(self.field_widgets['quantity'].text or 0),
                'other_codes': self.field_widgets['other_codes'].text,
                'created_by': self.manager.user_id,
                'branch': self.manager.user_branch
            }
            
            session = get_session()
            product = Product(**data)
            session.add(product)
            session.commit()
            
            sync_manager.add_operation('add_product', product.id, data, self.manager.user_id, self.manager.user_branch, barcode=data['barcode'])
            
            session.close()
            
            self.show_success("تم إضافة المنتج بنجاح")
            self.clear_fields()
            
        except ValueError:
            self.show_error("الرجاء إدخال أرقام صحيحة في حقول السعر والكمية")
    
    def clear_fields(self):
        for field in self.field_widgets.values():
            field.text = ""
    
    def show_error(self, text):
        dialog = MDDialog(title="خطأ", text=text)
        dialog.open()
        Clock.schedule_once(lambda x: dialog.dismiss(), 2)
    
    def show_success(self, text):
        dialog = MDDialog(title="نجاح", text=text)
        dialog.open()
        Clock.schedule_once(lambda x: dialog.dismiss(), 2)
''',

        "screens/reports_screen.py": '''
from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from kivymd.uix.button import MDRaisedButton
from kivymd.uix.scrollview import ScrollView
from models.database import get_session, Transaction, Product, User
from datetime import datetime
from kivy.metrics import dp

class ReportsScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.build_ui()
    
    def build_ui(self):
        layout = MDBoxLayout(orientation='vertical', padding=dp(10))
        
        layout.add_widget(MDLabel(text="📊 التقارير والإشعارات", halign="center", font_style="H5"))
        
        btn_layout = MDBoxLayout(size_hint_y=0.2, spacing=dp(5))
        
        btn_layout.add_widget(MDRaisedButton(text="📋 كل العمليات", on_release=self.show_all_transactions))
        btn_layout.add_widget(MDRaisedButton(text="🔔 إشعارات المنتجات الجديدة", on_release=self.show_new_products))
        
        layout.add_widget(btn_layout)
        
        self.content = ScrollView()
        self.content_label = MDLabel(text="اختر تقرير من الأعلى", halign="center", size_hint_y=None, height=dp(400))
        self.content.add_widget(self.content_label)
        layout.add_widget(self.content)
        
        layout.add_widget(MDRaisedButton(text="رجوع", size_hint_y=0.1, on_release=lambda x: setattr(self.manager, 'current', 'admin')))
        
        self.add_widget(layout)
    
    def show_all_transactions(self, instance):
        session = get_session()
        transactions = session.query(Transaction).order_by(Transaction.timestamp.desc()).limit(50).all()
        
        text = "📋 آخر 50 عملية:\\n\\n"
        for t in transactions:
            text += f"• {t.product.name[:30]} - {t.quantity_added} قطعة\\n"
            text += f"  بواسطة: {t.user.username} | الفرع: {t.branch}\\n"
            text += f"  {t.timestamp.strftime('%Y-%m-%d %H:%M')}\\n\\n"
        
        self.content_label.text = text
        session.close()
    
    def show_new_products(self, instance):
        session = get_session()
        today_start = datetime.now().replace(hour=0, minute=0, second=0)
        
        new_products = session.query(Product).filter(Product.created_at >= today_start).all()
        
        text = f"🔔 منتجات مضافة اليوم ({len(new_products)}):\\n\\n"
        for p in new_products:
            text += f"• {p.name}\\n"
            text += f"  باركود: {p.barcode} | الكمية: {p.quantity}\\n"
            text += f"  بواسطة: {p.created_by}\\n\\n"
        
        self.content_label.text = text
        session.close()
''',

        "models/__init__.py": '',
        "screens/__init__.py": '',
        "utils/__init__.py": '',
    }

    # محتوى الملفات الأخرى
    file_contents.update({
        "models/database.py": '''
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime

Base = declarative_base()
engine = create_engine('sqlite:///inventory.db', echo=False)
Session = sessionmaker(bind=engine)

class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True)
    username = Column(String(80), unique=True, nullable=False)
    password = Column(String(120), nullable=False)
    role = Column(String(20), default='normal')
    branch = Column(String(50), default='الرئيسي')

class Product(Base):
    __tablename__ = 'products'
    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)
    barcode = Column(String(100), index=True)
    code1 = Column(String(100))
    code2 = Column(String(100))
    other_codes = Column(Text)
    buy_price = Column(Float, default=0)
    sell_price = Column(Float, default=0)
    quantity = Column(Float, default=0)
    total_buy = Column(Float, default=0)
    created_by = Column(Integer, ForeignKey('users.id'))
    created_at = Column(DateTime, default=datetime.utcnow)
    transactions = relationship("Transaction", back_populates="product")

class Transaction(Base):
    __tablename__ = 'transactions'
    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey('products.id'))
    user_id = Column(Integer, ForeignKey('users.id'))
    quantity_added = Column(Float, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    branch = Column(String(50))
    product = relationship("Product", back_populates="transactions")
    user = relationship("User")

def init_db():
    Base.metadata.create_all(engine)
    session = Session()
    if not session.query(User).first():
        admin = User(username='admin', password='0000', role='admin', branch='الرئيسي')
        session.add(admin)
        session.commit()
    session.close()

def get_session():
    return Session()
''',

        "models/sync_manager.py": '''
import json
import threading
import time
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Boolean, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from contextlib import contextmanager

Base = declarative_base()
engine = create_engine('sqlite:///inventory.db', echo=False)
Session = sessionmaker(bind=engine)

class SyncRecord(Base):
    __tablename__ = 'sync_records'
    id = Column(Integer, primary_key=True)
    operation = Column(String(50))
    product_id = Column(Integer)
    product_barcode = Column(String(100))
    data = Column(Text)
    user_id = Column(Integer)
    branch = Column(String(50))
    timestamp = Column(DateTime, default=datetime.utcnow)
    is_synced = Column(Boolean, default=False)
    retry_count = Column(Integer, default=0)
    conflict_resolved = Column(Boolean, default=False)

class SyncManager:
    def __init__(self, db_path='inventory.db'):
        self.engine = create_engine(f'sqlite:///{db_path}', echo=False)
        self.Session = sessionmaker(bind=self.engine)
        Base.metadata.create_all(self.engine)
        self.lock = threading.Lock()
        self.is_online = True
        threading.Thread(target=self._auto_sync, daemon=True).start()
    
    @contextmanager
    def get_session(self):
        session = self.Session()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
    
    def add_operation(self, operation, product_id, data, user_id, branch, barcode=None):
        with self.lock:
            with self.get_session() as session:
                record = SyncRecord(operation=operation, product_id=product_id, product_barcode=barcode, data=json.dumps(data, ensure_ascii=False), user_id=user_id, branch=branch)
                session.add(record)
        threading.Thread(target=self.sync_now, daemon=True).start()
    
    def sync_now(self):
        with self.lock:
            with self.get_session() as session:
                pending = session.query(SyncRecord).filter_by(is_synced=False).all()
                for record in pending:
                    try:
                        self._apply_to_master_file(record)
                        record.is_synced = True
                        record.retry_count = 0
                    except Exception as e:
                        record.retry_count += 1
                        print(f"فشل المزامنة: {e}")
                    time.sleep(0.1)
    
    def _apply_to_master_file(self, record):
        from utils.excel_export import apply_sync_to_excel
        data = json.loads(record.data)
        apply_sync_to_excel(record.operation, data, record.branch)
    
    def get_status(self):
        with self.get_session() as session:
            pending = session.query(SyncRecord).filter_by(is_synced=False).count()
            return {'pending': pending, 'status': 'متصل' if self.is_online else 'غير متصل', 'last_sync': datetime.now().isoformat()}
    
    def force_sync(self):
        if self.is_online:
            threading.Thread(target=self.sync_now, daemon=True).start()
            return True
        return False
    
    def _auto_sync(self):
        while True:
            time.sleep(120)
            if self.is_online:
                self.sync_now()

sync_manager = SyncManager()
''',

        "utils/excel_export.py": '''
import pandas as pd
import os
from datetime import datetime

MASTER_FILE = "master_inventory.xlsx"
BACKUP_FOLDER = "backups"

def ensure_master_file():
    if not os.path.exists(MASTER_FILE):
        df = pd.DataFrame(columns=['الرقم', 'اسم المنتج', 'باركود', 'كود الصنف 1', 'كود الصنف 2', 'أكواد أخرى', 'سعر الشراء', 'سعر البيع', 'الكمية', 'اجمالي شراء', 'أنشئ بواسطة', 'الفرع', 'آخر تعديل'])
        df.to_excel(MASTER_FILE, index=False)

def apply_sync_to_excel(operation, data, branch):
    ensure_master_file()
    try:
        df = pd.read_excel(MASTER_FILE)
    except:
        df = pd.DataFrame(columns=['الرقم', 'اسم المنتج', 'باركود', 'كود الصنف 1', 'كود الصنف 2', 'أكواد أخرى', 'سعر الشراء', 'سعر البيع', 'الكمية', 'اجمالي شراء', 'أنشئ بواسطة', 'الفرع', 'آخر تعديل'])
    
    if df.empty:
        df = pd.DataFrame(columns=['الرقم', 'اسم المنتج', 'باركود', 'كود الصنف 1', 'كود الصنف 2', 'أكواد أخرى', 'سعر الشراء', 'سعر البيع', 'الكمية', 'اجمالي شراء', 'أنشئ بواسطة', 'الفرع', 'آخر تعديل'])
    
    if operation == 'add_quantity':
        barcode = data.get('barcode')
        mask = df['باركود'] == barcode
        
        if mask.any():
            idx = df[mask].index[0]
            df.at[idx, 'الكمية'] += data['quantity_added']
            df.at[idx, 'اجمالي شراء'] = df.at[idx, 'الكمية'] * df.at[idx, 'سعر الشراء']
            df.at[idx, 'آخر تعديل'] = f"{branch} - {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        else:
            print(f"تحذير: منتج {barcode} غير موجود في الملف الرئيسي")
    
    elif operation == 'add_product':
        new_row = {'الرقم': len(df) + 1, 'اسم المنتج': data['name'], 'باركود': data['barcode'], 'كود الصنف 1': data['code1'], 'كود الصنف 2': data['code2'], 'أكواد أخرى': data['other_codes'], 'سعر الشراء': data['buy_price'], 'سعر البيع': data['sell_price'], 'الكمية': data['quantity'], 'اجمالي شراء': data['buy_price'] * data['quantity'], 'أنشئ بواسطة': data['created_by'], 'الفرع': branch, 'آخر تعديل': datetime.now().strftime('%Y-%m-%d %H:%M')}
        df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
    
    os.makedirs(BACKUP_FOLDER, exist_ok=True)
    backup_file = os.path.join(BACKUP_FOLDER, f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx")
    df.to_excel(backup_file, index=False)
    
    import tempfile
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp:
            temp_path = tmp.name
        df.to_excel(temp_path, index=False)
        os.replace(temp_path, MASTER_FILE)
        print(f"✅ تم تحديث الملف الرئيسي: {MASTER_FILE}")
    except Exception as e:
        print(f"❌ خطأ في كتابة الملف: {e}")

def export_master_file():
    if os.path.exists(MASTER_FILE):
        output_file = f"inventory_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        import shutil
        shutil.copy2(MASTER_FILE, output_file)
        return output_file
    return None

def clear_all_quantities():
    ensure_master_file()
    df = pd.read_excel(MASTER_FILE)
    df['الكمية'] = 0
    df['اجمالي شراء'] = 0
    df.to_excel(MASTER_FILE, index=False)
    print("🗑️ تم مسح جميع الكميات")
''',

        "utils/barcode_scanner.py": '''
import cv2
import numpy as np
from pyzbar.pyzbar import decode

def scan_barcode_from_camera(texture):
    try:
        pixels = texture.pixels
        size = texture.size
        frame = np.frombuffer(pixels, dtype='uint8')
        frame = frame.reshape(size[1], size[0], 4)
        frame = cv2.cvtColor(frame, cv2.COLOR_RGBA2BGR)
        barcodes = decode(frame)
        if barcodes:
            return barcodes[0].data.decode('utf-8')
        return None
    except Exception as e:
        print(f"خطأ في مسح الباركود: {e}")
        return None

def scan_barcode_from_image(image_path):
    try:
        img = cv2.imread(image_path)
        barcodes = decode(img)
        if barcodes:
            return barcodes[0].data.decode('utf-8')
        return None
    except:
        return None
''',

        "utils/validators.py": '''
def validate_float(value):
    try:
        return float(value or 0)
    except (ValueError, TypeError):
        return 0.0

def validate_int(value):
    try:
        return int(float(value or 0))
    except (ValueError, TypeError):
        return 0

def format_currency(amount):
    return f"{amount:,.2f} جنيه"
''',
    })

    # إنشاء مجلد المشروع المؤقت
    temp_dir = "temp_inventory_app"
    if os.path.exists(temp_dir):
        import shutil
        shutil.rmtree(temp_dir)
    os.makedirs(temp_dir)
    
    # إنشاء الملفات
    for folder, files in files_structure.items():
        folder_path = os.path.join(temp_dir, folder) if folder else temp_dir
        if folder and not os.path.exists(folder_path):
            os.makedirs(folder_path)
        
        for file_name in files:
            # Normalize key to use forward slashes so lookups work on all platforms
            key = os.path.join(folder, file_name) if folder else file_name
            key = key.replace(os.sep, '/')
            content = file_contents.get(key)
            if content is not None:
                file_path = os.path.join(folder_path, file_name)
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
    
    # إنشاء ملف ZIP
    zip_filename = "inventory-app-complete.zip"
    with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(temp_dir):
            for file in files:
                file_path = os.path.join(root, file)
                arcname = os.path.relpath(file_path, temp_dir)
                zipf.write(file_path, arcname)
    
    # تنظيف المجلد المؤقت
    import shutil
    shutil.rmtree(temp_dir)
    
    print(f"✅ تم إنشاء ملف ZIP: {zip_filename}")
    print("📦 يحتوي على كل الملفات المصححة وجاهزة للتشغيل!")
    return zip_filename

if __name__ == "__main__":
    try:
        zip_file = generate_zip()
        print(f"\n💡 للتشغيل:")
        print(f"1. فك ضغط {zip_file}")
        print(f"2. cd inventory-app-complete")
        print(f"3. pip install -r requirements.txt")
        print(f"4. python main.py")
        print(f"\n🎉 ملف الـ Excel الرئيسي سينشأ تلقائياً master_inventory.xlsx")
    except Exception as e:
        print(f"❌ خطأ: {e}")
        sys.exit(1)