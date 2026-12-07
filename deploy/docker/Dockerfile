# Stockland ERP full-stack container: WordPress + PHP 8.3 + WP-CLI. No external service is required at runtime.
FROM wordpress:6-php8.3-apache

ARG WP_CLI_VERSION=2.12.0
RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends unzip curl ca-certificates mariadb-client; \
    rm -rf /var/lib/apt/lists/*; \
    curl --fail --silent --show-error --location \
      "https://github.com/wp-cli/wp-cli/releases/download/v${WP_CLI_VERSION}/wp-cli-${WP_CLI_VERSION}.phar" \
      --output /usr/local/bin/wp; \
    chmod +x /usr/local/bin/wp; \
    wp --info --allow-root >/dev/null

COPY php-stockland.ini /usr/local/etc/php/conf.d/zz-stockland.ini
COPY bootstrap.sh worker.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/bootstrap.sh /usr/local/bin/worker.sh
