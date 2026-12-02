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
5e7a8b1d6b7242919ec858f570e945f488590074dddd48f74e58505376bbd589  besley.css
73a48cdbaf76baff055a844441ff893cee49ebf9f23c3fbbdf81e9faca61da53  specimen.html
9276de391a2e4fc667adb36766a265ec77af43a92df2938c52a62bd7e2beea15  OFL.txt
```

`besley.css` and `OFL.txt` are byte-identical. The WOFF2 files differ because
the newer Python/fontTools combination compresses to different bytes.
Verification still reports the same 270 codepoints, feature set and hints. The
specimen differs because it records the generation date and output sizes, and
its title punctuation and licence link changed.

Before the timestamp fix, repeated builds also embedded a fresh `head.modified`
value, so even the same toolchain produced different WOFF2 bytes. Rebuilds are
now deterministic.
