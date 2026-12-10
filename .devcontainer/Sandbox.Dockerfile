# Locked-down Stockland Agent Workbench execution image.
# Shared by the offline Codespaces sandbox and the ephemeral Developer Agent container.
FROM node:22-bookworm-slim AS node_runtime
FROM python:3.12-slim-bookworm AS python_runtime
FROM php:8.3-cli-bookworm
COPY --from=node_runtime /usr/local/ /usr/local/
COPY --from=python_runtime /usr/local/ /usr/local/

USER root
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    bash ca-certificates curl git jq mariadb-client ripgrep shellcheck tar unzip zip \
    libcurl4-openssl-dev libicu-dev libonig-dev libxml2-dev libzip-dev libpng-dev \
    libbz2-1.0 libexpat1 libffi8 libgdbm6 liblzma5 libncursesw6 libreadline8 \
    libsqlite3-0 libssl3 zlib1g \
    && docker-php-ext-install dom \
    && docker-php-ext-install -j"$(nproc)" curl gd intl mbstring mysqli opcache pdo_mysql simplexml xml xmlwriter zip \
    && CFLAGS="-I/usr/src/php" docker-php-ext-install xmlreader \
    && groupadd --gid 10001 sandbox \
    && useradd --uid 10001 --gid 10001 --create-home --shell /bin/bash sandbox \
    && mkdir -p /sandbox/workspace \
    && chown -R 10001:10001 /sandbox \
    && rm -rf /var/lib/apt/lists/*
COPY --from=composer:2 /usr/bin/composer /usr/local/bin/composer
ENV HOME=/tmp
ENV TMPDIR=/tmp
WORKDIR /sandbox/workspace
USER 10001:10001
CMD ["sleep", "infinity"]
