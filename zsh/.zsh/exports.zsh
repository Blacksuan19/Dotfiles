export GEM_HOME="$(ruby -e 'puts Gem.user_dir')"

# PATH changes
export PATH=$HOME/.local/bin:$PATH                      # user binaries
export PATH=$HOME/.yarn/bin:$PATH                       # yarn executables
export PATH=$HOME/.pub-cache/bin:$PATH                  # flutter executables
export PATH=$GEM_HOME/bin:$PATH                         # ruby gems
export PATH=$HOME/.pyenv/bin:$PATH                      # pyenv executables

# fix gpg
export GPG_TTY=$TTY

# determines search program for fzf
export FZF_DEFAULT_COMMAND='rg --files --hidden""'

# autostart a tmux session
[[ "$TERM_PROGRAM" != "vscode" ]] && export ZSH_TMUX_AUTOSTART=true

# disable python env prompt
export VIRTUAL_ENV_DISABLE_PROMPT=1

# Use the SOCKS5 proxy only on hosts where its user service is running.
if [[ -z ${all_proxy:-${ALL_PROXY:-}} ]] && systemctl --user is-active --quiet socks-fallback-proxy.service 2>/dev/null; then
    export all_proxy=socks5h://127.0.0.1:1080
    export ALL_PROXY="$all_proxy"
    export no_proxy="${no_proxy:-${NO_PROXY:-localhost,127.0.0.0/8,::1,.local,10.0.0.0/8,172.16.0.0/12,192.168.0.0/16}}"
    export NO_PROXY="$no_proxy"
fi