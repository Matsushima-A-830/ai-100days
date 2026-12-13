FROM hanhainebula/search-engine-bench-egress:1.0.0
COPY gateway.py /opt/searchswe/gateway.py
LABEL org.search-swe.egress.source-sha256=<sha256 of patched gateway.py>
