[app]
title = داشبورد طلا و نفت
package.name = goldoil
package.domain = ir.gapgpt

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf,txt,json
source.include_patterns = assets/*

version = 1.1.5

requirements = python3,kivy==2.3.0,requests,urllib3,chardet,idna,certifi,arabic-reshaper,python-bidi

orientation = portrait
fullscreen = 0

android.api = 33
android.minapi = 24
android.archs = arm64-v8a
android.accept_sdk_license = True
android.permissions = INTERNET, ACCESS_NETWORK_STATE
android.allow_backup = True
android.wakelock = True

icon.filename = %(source.dir)s/assets/icon.png
presplash.filename = %(source.dir)s/assets/splash.png

p4a.branch = v2024.01.21
p4a.bootstrap = sdl2

[buildozer]
log_level = 2
warn_on_root = 0
