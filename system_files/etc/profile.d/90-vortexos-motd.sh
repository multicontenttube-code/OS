# VortexOS 2.0 ("Aether Tactile") Interactive Shell Banner
if [ -t 1 ] && [ ! -f "${HOME}/.config/vortexos/no-motd" ]; then
    _v_ver="$(cat /etc/vortexos/version 2>/dev/null || echo '2.0')"
    _v_var="$(cat /etc/vortexos/variant 2>/dev/null || echo 'open')"
    printf '\n\033[1;36m  VORTEX OS %s (%s)\033[0m  \033[2m|  Windows + Linux + Android  |  Aether Tactile\033[0m\n' "${_v_ver}" "${_v_var}"
    printf '  \033[2mCommands:\033[0m vortex-launcher  |  vortex-mode status  |  vortex-gpu-probe  |  fastfetch\n\n'
    unset _v_ver _v_var
fi
