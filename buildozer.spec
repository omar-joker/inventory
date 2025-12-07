[app]
title = نظام المخزون المتعدد
package.name = inventorymulti
package.domain = org.inventory
source.dir = .
source.include_exts = py,png,jpg,jpeg,ttf,db,json
version = 1.0
requirements = python3==3.11,kivy==2.3.0,kivymd==1.1.1,SQLAlchemy==2.0.23,pandas==2.1.3,openpyxl==3.1.2,opencv-python==4.8.1.78,pyzbar==0.1.9,Pillow==10.1.0,python-barcode==0.15.1,cython==0.29.36
orientation = portrait
fullscreen = 0
android.permissions = CAMERA,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE,INTERNET
android.api = 31
android.minapi = 21
android.ndk = 25b
android.accept_sdk_license = True
android.archs = arm64-v8a,armeabi-v7a
android.logcat_filters = *:S python:D
ios.kivy_ios_url = https://github.com/kivy/kivy-ios
ios.kivy_ios_branch = master
[buildozer]
log_level = 2
warn_on_root = 1