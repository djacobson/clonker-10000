print("Hello World!")

# The Clonker 10000
# code.py
#
# CircuitPython application entry point.
#
# Clonker Designed by David Jacobson
# GitHub: https://github.com/djacobson/clonker-10000

# Establish TCP module initialization before the application
# import graph. Chapter 27 MI1 production qualification.
# See docs/TCP_GREMLIN_INVESTIGATION.md, Section 51.
from clonker.net import tcp

import boot_history

boot_history.record()

from clonker.main import main

main()

