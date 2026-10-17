#!/bin/bash
# Runs on the host before the dev container is created (initializeCommand).

COLOR_GREEN=$(tput setaf 2)
COLOR_YELLOW=$(tput setaf 3)
COLOR_BLUE=$(tput setaf 4)
COLOR_MAGENTA=$(tput setaf 5)
COLOR_DEFAULT=$(tput sgr0)

EXEC_PATH=$(dirname $(readlink -f "$0"))
HOME_PATH=$EXEC_PATH/..
ENVS_PATH=$HOME_PATH/.envs
STEP=1
STEP_COUNT=1

if [ ! -f "$ENVS_PATH/config.env" ]; then
  echo "${COLOR_YELLOW}WARNING: ${COLOR_BLUE}.envs/config.env${COLOR_YELLOW} does not exist: copy ${COLOR_BLUE}.envs/config.env.example${COLOR_YELLOW} and set ANTHROPIC_API_KEY.${COLOR_DEFAULT}"
fi
echo "${COLOR_MAGENTA}${STEP}/$STEP_COUNT:${COLOR_GREEN} Checked ${COLOR_BLUE}.envs${COLOR_GREEN} files.${COLOR_DEFAULT}"
