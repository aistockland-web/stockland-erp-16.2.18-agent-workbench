# Stockland ERP full-stack container: WordPress + PHP 8.3 + WP-CLI. No external service is required at runtime.
FROM wordpress:6-php8.3-apache

# WP-CLI comes from the official wordpress:cli image; nothing is downloaded from a third-party host at build time.
COPY --from=wordpress:cli /usr/local/bin/wp /usr/local/bin/wp
RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends unzip curl ca-certificates mariadb-client; \
    rm -rf /var/lib/apt/lists/*; \
    wp --info --allow-root >/dev/null

COPY php-stockland.ini /usr/local/etc/php/conf.d/zz-stockland.ini
COPY bootstrap.sh worker.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/bootstrap.sh /usr/local/bin/worker.sh
