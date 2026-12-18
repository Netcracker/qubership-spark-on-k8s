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
    apt-get update; \
    apt-get install -y --no-install-recommends software-properties-common; \
    add-apt-repository -y ppa:deadsnakes/ppa; \
    apt-get install -y --no-install-recommends python3.14 python3.14-venv mailcap mime-support; \
    python3.14 -m ensurepip --upgrade; \
    apt-get purge -y software-properties-common; \
    apt-get autoremove -y --purge; \
    rm -f /etc/apt/sources.list.d/deadsnakes-ubuntu-ppa-jammy.list \
        /etc/apt/trusted.gpg.d/deadsnakes-ubuntu-ppa.gpg* \
        /etc/apt/apt.conf.d/99default-release; \
    rm -rf /var/lib/apt/lists/*; \
    ln -sf python3.14 /usr/bin/python3

USER spark
