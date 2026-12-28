# K1C-NG Tornado fixes for the image's Tornado 6.4.2:
#  1. web.py references httputil._ABNF, which the installed httputil.py lacks,
#     breaking every HTTP error response (503 during Klipper restarts, etc.).
#  2. The kernel is built without IPv6; tcpclient's Happy Eyeballs fallback
#     tries a secondary IPv6 address and raises EAFNOSUPPORT in the IOLoop.
FILESEXTRAPATHS:prepend := "${THISDIR}/files:"
SRC_URI += "file://0001-tornado-web-safe-reason-without-_ABNF.patch \
            file://0002-tornado-tcpclient-skip-unsupported-address-families.patch"
