ARG base_img=ghcr.io/netcracker/qubership-spark-customized:main

FROM $base_img

USER root

# Install Python 3.14 from the deadsnakes PPA via apt instead of downloading
# version-pinned .deb files. Launchpad removes superseded package versions from
# the pool, so pinned URLs start returning 404 as soon as a new patch release
# is published.
# The base image keeps Ubuntu noble sources only to upgrade curl; pin apt to
# jammy so Python and its dependencies are resolved from jammy and the PPA.
RUN set -ex; \
    export DEBIAN_FRONTEND=noninteractive; \
    echo 'APT::Default-Release "jammy";' > /etc/apt/apt.conf.d/99default-release; \
    mkdir -p /etc/apt/keyrings; \
    curl -fsSL --retry 3 \
        "https://keyserver.ubuntu.com/pks/lookup?op=get&search=0xF23C5A6CF475977595C89F51BA6932366A755776" \
        -o /etc/apt/keyrings/deadsnakes.asc; \
    echo "deb [signed-by=/etc/apt/keyrings/deadsnakes.asc] https://ppa.launchpadcontent.net/deadsnakes/ppa/ubuntu jammy main" \
        > /etc/apt/sources.list.d/deadsnakes.list; \
    apt-get -o Acquire::Retries=3 update; \
    apt-get install -y --no-install-recommends -o Acquire::Retries=3 python3.14 python3.14-venv mailcap mime-support; \
    python3.14 -m ensurepip --upgrade; \
    rm -f /etc/apt/sources.list.d/deadsnakes.list \
        /etc/apt/keyrings/deadsnakes.asc \
        /etc/apt/apt.conf.d/99default-release; \
    rm -rf /var/lib/apt/lists/*; \
    ln -sf python3.14 /usr/bin/python3

USER spark
