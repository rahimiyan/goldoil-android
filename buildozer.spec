[app]

# (str) Title of your application
title = GoldOil

# (str) Package name
package.name = goldoil

# (str) Package domain (needed for android packaging)
package.domain = org.goldoil

# (str) Source code where the main.py lives
source.dir = .

# (list) Source files to include
source.include_exts = py,png,jpg,kv,atlas,json

# (str) Application versioning
version = 0.1

# (list) Application requirements
requirements = python3,kivy,kivymd,requests,urllib3,chardet,idna,certifi,arabic-reshaper,python-bidi

# (str) Supported orientation
orientation = portrait

# (bool) Indicate if the application should be fullscreen
fullscreen = 0

#
# Android specific
#

# (list) Permissions
android.permissions = INTERNET,ACCESS_NETWORK_STATE

# (int) Target Android API
android.api = 33

# (int) Minimum API your APK will support
android.minapi = 21

# (str) The Android arch to build for
android.archs = arm64-v8a

# (bool) If True, then automatically accept all SDK license agreements
android.accept_sdk_license = True

[buildozer]

# (int) Log level
log_level = 2

# (int) Display warning if buildozer is run as root
warn_on_root = 1
