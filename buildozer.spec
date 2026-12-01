[app]
title = Android Plugin Loader
package.name = pluginloader
package.domain = org.anish
source.dir = .
source.include_exts = py,json,md
version = 1.0
requirements = python3,kivy
orientation = portrait
fullscreen = 0
android.api = 35
android.minapi = 24
android.archs = arm64-v8a, armeabi-v7a

[buildozer]
log_level = 2
warn_on_root = 1
android.accept_sdk_license = True
