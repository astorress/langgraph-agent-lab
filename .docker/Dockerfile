######## BASE IMAGE ########
FROM python:3.13-slim-bookworm AS python-base
FROM node:24-bookworm-slim AS img-base

# Arguments
ARG USER=agent
ARG USER_HOME=/home/$USER
ARG VOLUME=/app
ARG SHELL=/bin/bash

COPY --from=python-base /usr/local/ /usr/local/
RUN ldconfig
RUN pip3 install --upgrade pip

RUN apt-get update
RUN npm install -g npm

# Inital OS configuration
RUN apt-get install -y locales \
    && sed -i 's/^# *\(en_US.UTF-8\)/\1/' /etc/locale.gen \
    && locale-gen
RUN apt-get install -y sudo lsb-release git git-lfs curl zip unzip jq less openssh-client

# Install gitleaks (secret scanning)
RUN case "$(dpkg --print-architecture)" in \
        "amd64") GITLEAKS_ARCH="x64" ;; \
        "arm64"|"aarch64") GITLEAKS_ARCH="arm64" ;; \
        *) echo "Unsupported architecture" && exit 1 ;; \
    esac; \
    GITLEAKS_VERSION="8.30.1" \
    && curl -fsSL "https://github.com/gitleaks/gitleaks/releases/download/v${GITLEAKS_VERSION}/gitleaks_${GITLEAKS_VERSION}_linux_${GITLEAKS_ARCH}.tar.gz" \
        | tar -xz -C /usr/local/bin gitleaks \
    && gitleaks version

# Install Claude Code
RUN npm install -g @anthropic-ai/claude-code \
    && node "$(npm root -g)/@anthropic-ai/claude-code/install.cjs" \
    && claude --version

# Set up non root user
RUN echo "$USER ALL=(ALL) NOPASSWD: ALL" >> /etc/sudoers
RUN useradd -ms $SHELL $USER
RUN mkdir -p $VOLUME \
    && chown -R $USER:$USER $VOLUME

# Preserve bash history
RUN SNIPPET="export PROMPT_COMMAND='history -a' && export HISTFILE=/commandhistory/.bash_history" \
    && echo $SNIPPET >> "/root/.bashrc" \
    && mkdir /commandhistory \
    && touch /commandhistory/.bash_history \
    && chown -R $USER /commandhistory \
    && echo $SNIPPET >> "$USER_HOME/.bashrc"

# Lets the non-root user update global npm packages
RUN chown -R $USER:$USER /usr/local/lib/node_modules /usr/local/bin


######## DEV IMAGE ########
# Tools to develop: tests, linters, formatters, LangGraph CLI and the agent
# runtime dependencies (same requirements.txt as the runtime image).
FROM img-base AS img-dev

# Install OS utilities (libsqlite3: pytest-cov / coverage)
RUN apt-get install -y libsqlite3-0

# Install VSCode extensions dependencies
RUN pip3 install pylint yapf isort

# Install Test utilities
RUN pip3 install pytest pytest-cov pytest-env pytest-mock

COPY requirements.txt /tmp/requirements.txt
RUN pip3 install -r /tmp/requirements.txt

USER $USER


######## RUNTIME IMAGE ########
# Slim image that only runs the agent: `docker build -f .docker/Dockerfile
# --target img-app .` (build context: repository root, see .dockerignore).
FROM python:3.13-slim-bookworm AS img-app

RUN useradd -ms /bin/bash agent
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=agent:agent src ./src
COPY --chown=agent:agent data/sample_readings.csv ./data/sample_readings.csv
RUN mkdir -p data/local && chown -R agent:agent data

USER agent
CMD ["python", "-m", "src.agent.main"]
