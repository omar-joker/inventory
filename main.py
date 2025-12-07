# main.py - نقطة البداية للتطبيق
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

# ضبط حجم النافذة للهاتف
Window.size = (360, 640)
Window.softinput_mode = 'below_target'

class InventoryApp(MDApp):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.user_id = None
        self.user_role = None
        self.user_branch = None
        self.sync_manager = None
    
    def build(self):
        self.title = "نظام المخزون المتعدد"
        self.theme_cls.theme_style = "Light"
        self.theme_cls.primary_palette = "Blue"
        self.theme_cls.accent_palette = "Green"
        
        # تهيئة قاعدة البيانات
        init_db()
        
        # إدارة الشاشات
        sm = ScreenManager(transition=NoTransition())
        sm.add_widget(LoginScreen(name='login'))
        sm.add_widget(ScannerScreen(name='scanner'))
        sm.add_widget(AdminScreen(name='admin'))
        sm.add_widget(AddProductScreen(name='add_product'))
        sm.add_widget(ReportsScreen(name='reports'))
        
        return sm
    
    def on_start(self):
        # إعطاء الصلاحيات في الأندرويد
        if self.is_android():
            from android.permissions import request_permissions, Permission
            request_permissions([Permission.CAMERA, Permission.WRITE_EXTERNAL_STORAGE, Permission.READ_EXTERNAL_STORAGE])
    
    def is_android(self):
        try:
            from android import activity
            return True
        except:
            return False

if __name__ == '__main__':
    InventoryApp().run()