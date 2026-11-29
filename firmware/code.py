print("Hello World!")

# The Clonker 10000
# code.py
#
# CircuitPython application entry point.
#
# Clonker Designed by David Jacobson
# GitHub: https://github.com/djacobson/clonker-10000

# EXPERIMENT LG-14K.3A: one-time startup soft reload.
import supervisor
import time

print("CP run reason:", supervisor.runtime.run_reason)

if supervisor.runtime.run_reason == supervisor.RunReason.STARTUP:
    print("CP startup: requesting soft reload")
    time.sleep(2)
    supervisor.reload()

from clonker.main import main

main()
