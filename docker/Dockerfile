# TI-83 Plus toolchain for the EO demake: spasm-ng (assembler), TilEm 2.0 core (emulator), ffmpeg (video).
FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive
RUN sed -i 's/^Types: deb$/Types: deb deb-src/' /etc/apt/sources.list.d/ubuntu.sources \
 && apt-get update \
 && apt-get install -y --no-install-recommends build-essential git ca-certificates libgmp-dev libssl-dev \
      ffmpeg dpkg-dev pkg-config python3 \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /src
RUN git clone --depth 1 https://github.com/alberthdev/spasm-ng.git \
 && cd spasm-ng && make -j2 && cp spasm /usr/local/bin/spasm && cp -r inc /usr/local/share/spasm-inc
RUN apt-get update && apt-get source --download-only tilem && ls -la && rm -rf /var/lib/apt/lists/*
RUN dpkg-source -x tilem_*.dsc tilem-src && ls tilem-src
