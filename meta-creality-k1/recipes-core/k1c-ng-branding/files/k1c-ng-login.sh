# shellcheck shell=sh
# K1C-NG at an SSH login: what the printer is doing (the motd scripts),
# then the prompt. Sourced by /etc/profile from /etc/profile.d.
if [ -n "${SSH_CONNECTION-}" ] && [ -z "${K1C_NG_MOTD_SHOWN-}" ] && [ -t 1 ]; then
    export K1C_NG_MOTD_SHOWN=1
    for m in /usr/lib/k1c-ng/motd/*; do [ -x "$m" ] && "$m"; done
fi
[ -r /usr/lib/k1c-ng/prompt.sh ] && . /usr/lib/k1c-ng/prompt.sh
