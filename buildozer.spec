[app]

title = Anzar
package.name = anzar
package.domain = org.anzar

source.dir = .
version = 1.0

source.include_exts = py,png,jpg,kv,atlas
requirements = python3,kivy==2.2.1
orientation = portrait
icon.filename = %(source.dir)s/photo_2020-04-16_22-07-39.jpg

# قبول رخصة الأندرويد تلقائياً وبناء المعمارية المناسبة
android.accept_sdk_license = True
android.api = 33
android.minapi = 21
android.ndk = 25b
android.archs = arm64-v8a

[buildozer]
log_level = 2
warn_on_root = 1
