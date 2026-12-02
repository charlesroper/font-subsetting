# Besley move baseline

Recorded when the Besley project moved under the shared workspace. Hashes are
SHA-256; compare the same toolchain when checking reproducibility.

## Before the move (27 November 2026)

```text
301b4cc169ef37b6deb514fd03506ab9c31e1e26b7a24bf59cb6ba0cb1121d61  Besley-Roman-subset.woff2
e6e7702f8a3bc281ae22091d2729d3392cc9520611c59d980fd81af004b7d5dd  Besley-Italic-subset.woff2
5e7a8b1d6b7242919ec858f570e945f488590074dddd48f74e58505376bbd589  besley.css
698723e9bbafef4ad5b6e20e59aaa94d5c0ad863de4d0a573ccd11a18074c443  specimen.html
9276de391a2e4fc667adb36766a265ec77af43a92df2938c52a62bd7e2beea15  OFL.txt
```

## After the move (2 December 2026)

Built with Python 3.14.10 and fontTools 4.69.1. Timestamps are fixed:

```text
b4712fd2992a6f53845f1a5a8d56b9269171b3917edb682cd2532ebd2819144a  Besley-Roman-subset.woff2
b5624f18f82d9394bed9b61273fb214c009c1f6971b4cf5ae4e887475dd96e26  Besley-Italic-subset.woff2
49374f677ee7ba5ed7d44f77392ce12f0c935f62c40dd1719e8cc8258e1fe01b  preview/besley.css
9b68242a59d59f664853312e9846115464b5981eb77da73ec6c199bc4a976dad  preview/specimen.html
9276de391a2e4fc667adb36766a265ec77af43a92df2938c52a62bd7e2beea15  OFL.txt
```

`OFL.txt` is byte-identical. The WOFF2 files differ because the newer
Python/fontTools combination compresses to different bytes. Verification still
reports the same 270 codepoints, feature set and hints. The CSS and specimen
moved to `preview/`; the CSS now uses `../dist/` URLs, so its bytes changed. The
specimen also records the generation date, output sizes, title punctuation and
licence link.

Before the timestamp fix, repeated builds also embedded a fresh `head.modified`
value, so even the same toolchain produced different WOFF2 bytes. Rebuilds are
now deterministic.
