print("Hello World!")

# The Clonker 10000
# code.py
#
# CircuitPython application entry point.
#
# Clonker Designed by David Jacobson
# GitHub: https://github.com/djacobson/clonker-10000

import boot_history

boot_history.record()

from clonker.main import main

main()

