# Vendored from AmigaPorts/m68k-amigaos-gcc

Verbatim copies, GPL-2.0 (see `COPYING`), at tag `v16.2-rc28`, commit
`e25e3fa31a7d08693ca1e6b087f60ef77732b86a` of https://github.com/AmigaPorts/m68k-amigaos-gcc:

- `scripts/sdk-install`, `sdk-download`, `sdk-patch`, `sdk-clean`: the installer that turns an
  SDK archive into headers, glue (`sfdc`, `fd2sfd`) and stub libraries
- `patches/<sdk>/`: the patches (`patch :` steps) that some descriptors apply to an SDK's headers
- `sdk/*.sdk`: the descriptors of the 19 SDKs this image's shared SDK tree is built from
  (the rest of AmigaPorts' 30 are not redistributable here; see `sdks.md`)

Vendored 21 Dec 2026. Not modified.
