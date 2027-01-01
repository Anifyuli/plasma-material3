# SPDX-License-Identifier: GPL-3.0-or-later
set -l first 'test (count (commandline -xpc)) -eq 1'
set -l rest '__fish_seen_argument -l apply -l gtk -l lockscreen -l login -l full'
complete -c plasma-material3 -f
complete -c plasma-material3 -n $first -l apply -d 'Switch to the theme'
complete -c plasma-material3 -n $first -l gtk -d 'Style GTK applications'
complete -c plasma-material3 -n $first -l lockscreen -d 'Set the lock screen wallpaper'
complete -c plasma-material3 -n $first -l login -d 'Set the login screen wallpaper'
complete -c plasma-material3 -n $first -l full -d 'All of the above'
complete -c plasma-material3 -n $first -l list -d 'List the installed palettes'
complete -c plasma-material3 -n $first -l remove -d 'Go back to Breeze'
complete -c plasma-material3 -n $rest -a 'auto dark light' -d Mode
complete -c plasma-material3 -n $rest -a 'still animated keep' -d Wallpaper
complete -c plasma-material3 -n $rest -a '(plasma-material3 --list 2>/dev/null)' -d Palette
