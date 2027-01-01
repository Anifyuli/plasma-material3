# SPDX-License-Identifier: GPL-3.0-or-later
_plasma_material3() {
    local words="--apply --gtk --lockscreen --login --full --list --remove"
    ((COMP_CWORD == 1)) || words="auto dark light still animated keep $(plasma-material3 --list 2>/dev/null)"
    [[ $COMP_CWORD == 1 || ${COMP_WORDS[1]} != --@(list|remove) ]] || words=
    COMPREPLY=($(compgen -W "$words" -- "${COMP_WORDS[COMP_CWORD]}"))
}
complete -F _plasma_material3 plasma-material3
