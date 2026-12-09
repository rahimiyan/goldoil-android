[app]
title = داشبورد طلا و نفت
package.name = goldoil
package.domain = ir.gapgpt

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf,txt,json
source.include_patterns = assets/*

version = 1.1.5

requirements = python3,kivy==2.3.0,requests,arabic-reshaper,python-bidi,urllib3,chardet,idna,certifi

orientation = portrait
fullscreen = 0

android.api = 33
android.minapi = 21
android.ndk = 25b
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
android.permissions = INTERNET, ACCESS_NETWORK_STATE, WRITE_EXTERNAL_STORAGE, READ_EXTERNAL_STORAGE
android.allow_backup = True
android.wakelock = True

icon.filename = %(source.dir)s/assets/icon.png
presplash.filename = %(source.dir)s/assets/splash.png

[buildozer]
log_level = 2
warn_on_root = 0
