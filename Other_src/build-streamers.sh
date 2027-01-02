#!/bin/sh
# Builds the live view streamers in stream/ inside throwaway Ubuntu containers:
#   dhcap-aarch64, dhcap-armhf, dhcap-x86_64  static (any CFW's libc), Ubuntu 24.04's cross compilers
#   dhstream-aarch64                          links the device's libwayland-client and libz: built on Ubuntu 20.04
#                                             so it needs no glibc newer than 2.27 (its protocol code is generated there
#                                             from the .xml, for that older libwayland)
# Run from anywhere in WSL or Linux with docker:  sh Other_src/build-streamers.sh
set -e
ROOT=$(cd "$(dirname "$0")/.." && pwd)
docker run --rm -v "$ROOT:/src" -w /src ubuntu:24.04 sh -ec '
  export DEBIAN_FRONTEND=noninteractive
  apt-get -qq update >/dev/null
  apt-get -qq install -y gcc gcc-aarch64-linux-gnu gcc-arm-linux-gnueabihf >/dev/null
  sh Other_src/dhcap/build.sh
'
docker run --rm -v "$ROOT:/src" -w /src ubuntu:20.04 sh -ec '
  export DEBIAN_FRONTEND=noninteractive
  sed -i "s/^deb /deb [arch=amd64] /" /etc/apt/sources.list
  echo "deb [arch=arm64] http://ports.ubuntu.com/ubuntu-ports focal main universe" > /etc/apt/sources.list.d/ports.list
  echo "deb [arch=arm64] http://ports.ubuntu.com/ubuntu-ports focal-updates main universe" >> /etc/apt/sources.list.d/ports.list
  dpkg --add-architecture arm64
  apt-get -qq update >/dev/null
  apt-get -qq install -y gcc-aarch64-linux-gnu libwayland-bin libwayland-dev:arm64 zlib1g-dev:arm64 >/dev/null
  D=Other_src/dhstream; G=/tmp/gen; mkdir -p $G
  cp $D/dhstream.c $G/     # next to the generated header, which a quoted include finds first
  wayland-scanner client-header $D/screencopy-unstable-v1.xml $G/screencopy-unstable-v1.h
  wayland-scanner private-code $D/screencopy-unstable-v1.xml $G/screencopy-unstable-v1.c
  aarch64-linux-gnu-gcc -O2 -s -Wall -Wno-unused-function -I$G -I$D -I$D/libdeflate -o stream/dhstream-aarch64 \
      $G/dhstream.c $G/screencopy-unstable-v1.c $D/libdeflate/lib/deflate_compress.c $D/libdeflate/lib/zlib_compress.c \
      $D/libdeflate/lib/adler32.c $D/libdeflate/lib/utils.c $D/libdeflate/lib/arm/cpu_features.c -lwayland-client -lz
  echo "built stream/dhstream-aarch64 ($(wc -c < stream/dhstream-aarch64) bytes)"
'
