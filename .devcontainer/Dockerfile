FROM php:8.3-cli-bookworm
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    git unzip zip curl jq python3 python3-pip default-mysql-client libzip-dev libxml2-dev libicu-dev \
    && docker-php-ext-install mysqli pdo_mysql zip xmlreader intl \
    && rm -rf /var/lib/apt/lists/*
COPY --from=composer:2 /usr/bin/composer /usr/local/bin/composer
WORKDIR /workspaces/stockland-erp-16.2.18-agent-workbench
CMD ["sleep","infinity"]
