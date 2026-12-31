# nginx for running QCP-Eval locally. It uses the droplet's Ubuntu release, so nginx and
# OpenSSL 3.5 match the droplet even if your own computer runs an older Ubuntu.
# curl and openssl are here for check-tls.
FROM ubuntu:26.04

RUN apt-get -o Acquire::Retries=5 update \
 && apt-get -o Acquire::Retries=5 install -y --no-install-recommends ca-certificates curl nginx openssl \
 && rm -rf /var/lib/apt/lists/* /etc/nginx/sites-enabled/default \
 && ln -sf /dev/stdout /var/log/nginx/access.log \
 && ln -sf /dev/stderr /var/log/nginx/error.log

EXPOSE 443
STOPSIGNAL SIGQUIT
HEALTHCHECK --interval=30s --timeout=3s --start-period=15s --start-interval=1s \
  CMD ["curl", "--silent", "--fail", "--cacert", "/etc/nginx/certs/localhost.crt", "--output", "/dev/null", "https://localhost/healthz"]
CMD ["nginx", "-g", "daemon off;"]
