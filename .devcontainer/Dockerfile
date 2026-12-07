# PHP 8.3.37 Bookworm multi-platform image index (immutable manifest digest).
FROM php:8.3.37-cli-bookworm@sha256:dcb6bd34ca43159ef201f6f4281d8a79d3bff468136000e9880b9c808cbf6bd4

USER root
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    ca-certificates curl git jq mariadb-client ripgrep shellcheck unzip zip sudo \
    libcurl4-openssl-dev libicu-dev libonig-dev libxml2-dev libzip-dev libpng-dev \
    && docker-php-ext-install dom \
    && docker-php-ext-install -j"$(nproc)" curl gd intl mbstring mysqli opcache pdo_mysql simplexml xml xmlwriter zip \
    && CFLAGS="-I/usr/src/php" docker-php-ext-install xmlreader \
    && useradd --create-home --shell /bin/bash vscode \
    && usermod -aG sudo vscode \
    && printf '%s\n' 'vscode ALL=(ALL) NOPASSWD:ALL' > /etc/sudoers.d/vscode \
    && chmod 0440 /etc/sudoers.d/vscode \
    && visudo -cf /etc/sudoers.d/vscode \
    && rm -rf /var/lib/apt/lists/*

# Composer 2.11.3 multi-platform image index (immutable manifest digest).
COPY --from=composer:2.11.3@sha256:0049ce90b432795bf413a738b073963ada1a689e1a8708104684baafe94586ec /usr/bin/composer /usr/local/bin/composer

USER vscode
WORKDIR /workspaces/stockland-erp-16.2.18-agent-workbench
CMD ["sleep", "infinity"]
