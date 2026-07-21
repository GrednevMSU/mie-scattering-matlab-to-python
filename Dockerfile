# Lean image that reproduces the Python side of the Mie verification against the
# committed MATLAB golden reference and writes report.html to a mounted volume.
# No MATLAB inside — the reference outputs are data (reference_outputs/).
FROM python:3.11-slim

WORKDIR /app
COPY . /app

# Install the port + the minimal report stack (numpy, scipy, pyyaml, matplotlib).
RUN pip install --no-cache-dir ".[report]"

# Mount a host directory here to collect the report.
VOLUME /out

# Re-run the port against the committed golden and render the report.
CMD ["python", "-m", "harness.compare", \
     "--ref-dir", "/app/reference_outputs", \
     "--html", "/out/report.html", \
     "--md", "/out/verification_report.md"]
