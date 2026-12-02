# Lab health, 2026-12-02 (extra check)

Python 3.13.18; stim 1.16.0; pymatching 2.4.0; qdk 1.34.0; cirq-core 1.7.0; cirq-google 1.7.0; qsimcirq 0.22.1; pandas 3.0.5.

pass: the lab ran and its headline numbers match the book. changed: the lab ran but a number differs from the book,
usually because a library changed its defaults; the book's conclusions should be rechecked. fail: the lab did not run.

| Lab | Status | Time (s) | Notes |
|---|---|---|---|
| Lab 3.6 second vendor's noise (extra packages) | pass | 11 | matches the book |
| Lab 7.5 surface code (extra packages) | pass | 179 | matches the book |
| Lab 7.6 resource estimate (extra packages) | pass | 4 | matches the book |
| Lab 8.4 data centres (extra packages; dated copy of the table) | pass | 0 | matches the book |
| Lab 11.3 post-quantum TLS (offline: the script starts; no server is contacted) | pass | 0 | matches the book |

Lab 11.3 contacts public test servers, so the check above only confirms that the script starts.
Its Parts A and B were run by hand on 2 December 2026. Part C needs the OpenSSL command-line tool,
version 3.5 or later, and has not been exercised with that version: the checking environment had OpenSSL 3.0.13,
on which Part C reported the classical handshake as designed.
