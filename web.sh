#!/bin/bash

# >>> conda initialize >>>
# !! Contents within this block are managed by 'conda init' !!
__conda_setup="$('/home/nkd/miniconda3/bin/conda' 'shell.bash' 'hook' 2> /dev/null)"
if [ $? -eq 0 ]; then
    eval "$__conda_setup"
else
    if [ -f "/home/nkd/miniconda3/etc/profile.d/conda.sh" ]; then
        . "/home/nkd/miniconda3/etc/profile.d/conda.sh"
    else
        export PATH="/home/nkd/miniconda3/bin:$PATH"
    fi
fi
unset __conda_setup
# <<< conda initialize <<<

conda activate server_monitor

cd /home/nkd/server_monitor  # modify to your own path
uvicorn web:app --host 0.0.0.0 --port 18188
