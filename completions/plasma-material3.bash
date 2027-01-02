# SPDX-License-Identifier: GPL-3.0-or-later
_plasma_material3() {
    local words="--apply --gtk --lockscreen --login --full --list --remove --look --new --edit --delete"
    local cur=${COMP_LINE:0:COMP_POINT}; cur=${cur##* }  # Bash itself splits at "="
    if ((COMP_CWORD > 1)); then
        case ${COMP_WORDS[1]} in
        --list | --remove | --new) words= ;;
        --look) words="panel= popup= panel-edge= panel-corner= popup-corner= window-corner= title=32 title=40 title=48 background=adaptive background=translucent background=opaque floating=on floating=off blur=on blur=off blur-strength= animations=off animations=fast animations=normal animations=slow accent=palette standard" ;;
        --edit | --delete) words=$(plasma-material3 --list 2>/dev/null | grep ^my) ;;
        *) words="auto dark light still animated keep $(plasma-material3 --list 2>/dev/null)" ;;
        esac
    fi
    COMPREPLY=($(compgen -W "$words" -- "$cur"))
    [[ $cur != *=* ]] || COMPREPLY=("${COMPREPLY[@]#"${cur%=*}="}")
    [[ ${COMPREPLY[*]} != *= ]] || compopt -o nospace 2>/dev/null
}
complete -F _plasma_material3 plasma-material3
