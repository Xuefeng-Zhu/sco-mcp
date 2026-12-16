# Single-container image for InterSystems Developer Cloud (online demo).
# Local Docker Compose setup (setup.sh, compose.yaml) does not use this file.
#   IRIS init method: SC:##class(Rush.DevCloud).Init()
#   Web port: 52773 (bundled web server). Dashboard: /rush/  (/ redirects there)
ARG SCO_IMAGE=containers.intersystems.com/intersystems/supplychainorchestrator-community:2026.1-1.7.3
FROM ${SCO_IMAGE}

ARG DATA_COMMIT=90f15b90705043aab2cd79092db925acc3604a62
ARG ZPM_SHA256=dd992e92e0958c5cbcb304d7cb73abece561a1b35e76bf1e83746e5fdc070908

# WEATHER_URL=builtin: humidity series computed in-process (no weather container).
# RUSH_PUBLIC=1: /rush opens without login. RUSH_READ_ONLY=1: create_issue returns 403.
ENV SNAPSHOT_DATE=2026-12-11 \
    HUMIDITY_THRESHOLD=75 \
    WEATHER_URL=builtin \
    RUSH_PUBLIC=1 \
    RUSH_READ_ONLY=1

USER root
COPY module.xml /rush/module.xml
COPY src /rush/src
COPY devcloud/build.script /tmp/build.script
COPY devcloud/httpd-local.conf /usr/irissys/httpd/conf/httpd-local.conf
RUN mkdir -p /data /dataset \
    && curl -fsSL --retry 3 "https://github.com/isc-chlangle/sc-developer-contest-setup/archive/${DATA_COMMIT}.tar.gz" \
       | tar xz -C /dataset --strip-components=2 "sc-developer-contest-setup-${DATA_COMMIT}/dataset" \
    && curl -fsSL --retry 3 https://pm.community.intersystems.com/packages/zpm/0.10.11/installer -o /tmp/zpm.xml \
    && echo "${ZPM_SHA256}  /tmp/zpm.xml" | sha256sum -c - \
    && chown -R irisowner:irisowner /data /dataset /rush /tmp/zpm.xml /tmp/build.script \
       /usr/irissys/httpd/conf/httpd-local.conf

USER irisowner
# Install the IPM module in SC, import the 17 organizer CSVs, build the cubes and attach
# the weather poller, all at build time. The dataset is dropped afterwards (it lives in SC).
RUN iris start IRIS quietly \
    && for i in $(seq 1 180); do \
         echo 'write ##class(Ens.Director).IsProductionRunning()_"ready" halt' | iris session IRIS -U SC 2>/dev/null | grep -q 1ready && break; \
         sleep 2; done \
    && iris session IRIS -U %SYS < /tmp/build.script | tee /tmp/build.log \
    && iris stop IRIS quietly \
    && grep -q 'RUSH IMAGE READY' /tmp/build.log \
    && rm -rf /dataset/* /tmp/zpm.xml /tmp/build.script /tmp/build.log

EXPOSE 52773

LABEL org.opencontainers.image.source="https://github.com/Xuefeng-Zhu/sco-mcp" \
      org.opencontainers.image.version="1.1.0"
