[app]

title = Beachcomber Android POC
package.name = beachcomberpoc
package.domain = org.beachcomber
source.dir = .
source.include_exts = py
version = 0.1.0
requirements = python3==3.10.22,hostpython3==3.10.22,pygame
orientation = landscape
fullscreen = 1
android.archs = arm64-v8a
android.api = 36
android.skip_update = True
p4a.bootstrap = sdl2
p4a.branch = v2026.05.09
p4a.commit = 58d21141f17c889bf8585f5665921d72028f8831

[buildozer]
log_level = 2
warn_on_root = 1
