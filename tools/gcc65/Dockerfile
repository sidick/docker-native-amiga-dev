# Build bebbo's GCC 6.5 for the Amiga itself (the "native" package) from source.
#
#   docker build -f tools/gcc65/Dockerfile -o type=local,dest=out tools/gcc65
#
# The result in out/ is GCC6.5.0b-Native.lha, its Aminet readme, and
# MANIFEST.txt: the exact commit of amiga-gcc and of every module it built
# from, so the binary can be tied to published source. The build compiles a
# cross toolchain first (the native one is built by it), then the native one.
#
# Reproducible: AMIGA_GCC_REF is a commit of franke.ms/git/bebbo/amiga-gcc and
# pins.txt names the commit of each module. To move to newer source, empty
# pins.txt, build once (the module branches' current heads are used and
# MANIFEST.txt records them), and write the new commits back into pins.txt.
FROM ubuntu:26.04 AS build
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates make wget git gcc g++ lhasa libgmp-dev libmpfr-dev libmpc-dev \
        flex bison gettext texinfo ncurses-dev autoconf automake rsync libreadline-dev \
        python3 gperf patch perl libssl-dev curl xz-utils \
    && rm -rf /var/lib/apt/lists/*

ARG AMIGA_GCC_URL=https://franke.ms/git/bebbo/amiga-gcc
ARG AMIGA_GCC_REF=80301e3c11a2ba9a7db7ad1c08a7d899af86417f
WORKDIR /src
RUN git clone "$AMIGA_GCC_URL" amiga-gcc && git -C amiga-gcc checkout "$AMIGA_GCC_REF"
WORKDIR /src/amiga-gcc

# The package builder reads these from git config when not given.
RUN git config --global user.email "build@example.invalid" && git config --global user.name "native build" \
    && git config --global --add safe.directory '*'

# Fetch every module (default-repos), then pin each to PINS if given.
COPY pins.txt /pins.txt
RUN make update -j4 || true
RUN while read -r name url commit; do \
        case "$name" in ''|'#'*) continue ;; esac; \
        [ -d "projects/$name/.git" ] || { echo "pin for unknown module $name"; exit 1; }; \
        git -C "projects/$name" fetch --quiet origin "$commit" 2>/dev/null || true; \
        git -C "projects/$name" checkout --quiet "$commit"; \
    done < /pins.txt

# 1. the cross toolchain, 2. the native one it compiles, 3. the package.
# Only what the native compiler needs: the compiler, binutils, the C libraries
# and the NDK headers. `make all` also builds libSDL12 and the AHI/CGX SDKs from
# aminet.net, which is often down and which the native package does not use.
# A download can still fail now and then; make resumes where it stopped, so
# retry a few times before giving up.
RUN ok=0; for i in 1 2 3 4 5 6; do \
        if make min ndk ndk13 PREFIX=/opt/amiga -j"$(nproc)"; then ok=1; break; fi; \
        echo "make failed (attempt $i); retrying in 30 s"; sleep 30; \
    done; [ "$ok" = 1 ]
# The native step unpacks gmp, mpfr and mpc sources; mpfr is a .tar.bz2. (A separate
# layer, so adding a missing tool does not rebuild the cross toolchain above.)
RUN apt-get update && apt-get install -y --no-install-recommends bzip2 lbzip2 unzip \
    && rm -rf /var/lib/apt/lists/*
RUN make native PREFIX=/opt/amiga -j"$(nproc)"
# The package script writes the Workbench icons with xxd.
RUN apt-get update && apt-get install -y --no-install-recommends xxd \
    && rm -rf /var/lib/apt/lists/*
RUN make native-package PREFIX=/opt/amiga \
        NATIVE_AMINET_UPLOADER="build@example.invalid (native build)"

# What was built from: this repository and every module, by commit.
RUN { echo "amiga-gcc $AMIGA_GCC_URL $(git rev-parse HEAD)"; \
      for d in projects/*/; do \
        [ -e "$d/.git" ] || continue; \
        echo "$(basename "$d") $(git -C "$d" remote get-url origin) $(git -C "$d" rev-parse HEAD)"; \
      done; \
      echo "# downloaded SDK archives (sha256, file)"; \
      (cd download 2>/dev/null && sha256sum * | sed 's/^/download /') || true; } > /MANIFEST.txt

# The corresponding source: one archive per module, at the commits above.
RUN mkdir /sources && git archive --format=tar --prefix=amiga-gcc/ HEAD | xz -T0 > /sources/amiga-gcc.tar.xz \
    && for d in projects/*/; do \
        [ -e "$d/.git" ] || continue; n=$(basename "$d"); \
        git -C "$d" archive --format=tar --prefix="$n/" HEAD | xz -T0 > "/sources/$n.tar.xz"; \
    done

FROM scratch AS out
COPY --from=build /src/amiga-gcc/build-*/native/pkg/*.lha /
COPY --from=build /src/amiga-gcc/build-*/native/pkg/*.readme /
COPY --from=build /MANIFEST.txt /
COPY --from=build /sources/ /sources/
