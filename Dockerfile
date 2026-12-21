# Amiga native development tools, run under volamos.
# Build with:  ./build.py image [--platform linux/amd64]
# The staged part tree (build/stage) is the same on every architecture: it is
# 68k code run by volamos. Only the volamos binary and the Alpine base differ.
ARG VOLAMOS_IMAGE=ghcr.io/sidick/volamos:latest

FROM --platform=$BUILDPLATFORM ${VOLAMOS_IMAGE} AS volamos-build
FROM ${VOLAMOS_IMAGE} AS volamos-target

# The clean-room Delete (vendor/os-replacement-wip, MIT) is built with the
# image's own GCC under volamos. The result is 68k code, identical for every
# target, so this stage runs on the build machine's own platform and a
# multi-platform build needs no emulation for it.
FROM --platform=$BUILDPLATFORM alpine:3.22 AS delete
COPY --from=volamos-build /usr/local/bin/volamos /usr/local/bin/volamos
COPY build/stage/ /
ENV PATH=/opt/amiga/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin
COPY vendor/os-replacement-wip/src/c /src
WORKDIR /src
RUN gcc -O2 -m68000 -I. delete.c -o Delete

FROM alpine:3.22
COPY --from=volamos-target /usr/local/bin/volamos /usr/local/bin/volamos
COPY build/stage/ /
COPY --from=delete /src/Delete /opt/amiga/shared/C/Delete
# Record whether this volamos can keep .uaem sidecar files off a volume
# (--no-sidecars, volamos 0.28 or later); amiga-run uses the flag only if so.
RUN volamos --help 2>&1 | grep -q -e '--no-sidecars' && touch /opt/amiga/shared/has-no-sidecars || true
ENV PATH=/opt/amiga/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin
WORKDIR /work
# No ENTRYPOINT: `docker run IMAGE gcc hello.c` runs the wrapper directly.
CMD ["native-parts"]
