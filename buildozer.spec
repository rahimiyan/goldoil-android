[app]
title = GoldOil
package.name = goldoil
package.domain = org.goldoil
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json
version = 0.1

# پایتون 3.11 قفل شده تا با کیوی کاملاً سازگار باشه
requirements = python3==3.11.9,kivy,kivymd,requests,urllib3,chardet,idna,certifi,arabic-reshaper,python-bidi

orientation = portrait
fullscreen = 0

# Android Permissions
android.permissions = INTERNET,ACCESS_NETWORK_STATE

# Target & Architecture
android.api = 33
android.minapi = 21

# پشتیبانی هم‌زمان از پردازنده‌های 32 بیتی v7 و 64 بیتی v8
android.archs = armeabi-v7a, arm64-v8a

android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
