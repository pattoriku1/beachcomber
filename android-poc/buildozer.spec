[app]

title = Beachcomber
package.name = beachcomber
package.domain = org.beachcomber
# The Android workflow runs Buildozer from android-poc/, so .. is the repo root.
source.dir = ..
source.include_exts = py,png
source.exclude_exts = pyc,pyo,tmp,temp,log,bak,swp,swo,orig,rej
source.exclude_dirs = .git,.github,.venv,venv,env,__pycache__,tests,tools,data,android-poc,Microsoft,.buildozer,.gradle,.pytest_cache,.mypy_cache,build,dist,bin,node_modules,assets/source_sheets
source.exclude_patterns = *.pyc,*.pyo,*.tmp,*.temp,*.log,*.bak,*.swp,*.swo,*.orig,*.rej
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
