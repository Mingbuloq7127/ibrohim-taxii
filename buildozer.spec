[app]

title = IBROHIM TAXI
package.name = ibrohimtaxi
package.domain = uz.ibrohim

source.dir = .
source.include_exts = py,mp3,json,txt,png,jpg,kv

version = 1.0

requirements = python3,kivy

orientation = portrait
fullscreen = 0

android.permissions = CALL_PHONE
android.api = 35
android.minapi = 23
android.skip_update = True
android.archs = arm64-v8a
android.accept_sdk_license = True

p4a.branch = develop

[buildozer]

log_level = 2
warn_on_root = 1
