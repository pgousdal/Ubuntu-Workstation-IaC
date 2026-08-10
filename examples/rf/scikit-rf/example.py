# SPDX-License-Identifier: MIT
import numpy as np
import skrf as rf

frequency = rf.Frequency(1, 1, 1, unit="ghz")
s = np.zeros((1, 2, 2), dtype=complex)
s[0, 1, 0] = s[0, 0, 1] = 0.5
network = rf.Network(frequency=frequency, s=s, z0=50)
assert np.isclose(abs(network.s[0, 1, 0]), 0.5)
print("scikit-rf deterministic network smoke: OK")
