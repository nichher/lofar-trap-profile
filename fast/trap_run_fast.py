#!/usr/bin/env python3
"""trap-run with the vectorised variability update installed."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import varmetrics_vec
varmetrics_vec.install()
from trap.cli import run_batch
sys.exit(run_batch())
