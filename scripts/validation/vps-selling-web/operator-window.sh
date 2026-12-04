#!/usr/bin/env bash
if [[ "$ATS_WI005_MODE" == holder ]]; then
  exec /usr/bin/ssh-agent "$ATS_WI005_PY" -I -B "$ATS_WI005_OP" agent-holder
fi
"$ATS_WI005_PY" -I -B "$ATS_WI005_OP" key-window
code=$?
if ((code != 0)); then
  printf 'ATStudio secure input stopped (exit %d). Press Enter to close.\n' "$code"
  read -r
fi
exit "$code"
