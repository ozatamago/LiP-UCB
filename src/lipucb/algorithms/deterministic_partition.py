"""Deterministic longest-side binary partition for PyXAB algorithms.

PyXAB's default ``BinaryPartition`` selects the split dimension uniformly at
random from the GLOBAL legacy numpy RNG (``BinaryPartition.py`` line 58 in
PyXAB 0.3.0), so (i) runs are not reproducible unless the global RNG is
seeded, and (ii) no deterministic diameter bound of the form
``diam(depth h) <= nu * rho^h`` holds, because one axis can be split
repeatedly while another remains untouched.

``DeterministicBinaryPartition`` keeps the binary midpoint split but always
splits the LONGEST side (ties broken toward the smallest dimension index).
On the unit cube this guarantees, at depth ``h``, that every side has been
halved at least ``floor(h/d)`` times, hence

    diam(depth h) <= sqrt(d) * 2^(-floor(h/d)) <= 2 * sqrt(d) * 2^(-h/d),

so an ``L``-Lipschitz objective satisfies the HOO-style smoothness condition
with ``nu = 2 * sqrt(d) * L`` and ``rho = 2^(-1/d)`` (for ``d = 1``:
``nu = L``, ``rho = 1/2``, identical to the library default tree).

The ``make_children`` body mirrors PyXAB 0.3.0's ``BinaryPartition`` (MIT
License, author Wenjie Li) with the single change that the split dimension
is chosen deterministically.
"""

from __future__ import annotations

import copy

import numpy as np

try:
    from PyXAB.partition.BinaryPartition import BinaryPartition
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "PyXAB is required to use DeterministicBinaryPartition"
    ) from exc


class DeterministicBinaryPartition(BinaryPartition):
    """Binary midpoint partition splitting the longest side deterministically."""

    def make_children(self, parent, newlayer=False):
        parent_domain = parent.get_domain()
        lengths = [high - low for low, high in parent_domain]
        dim = int(np.argmax(lengths))  # ties -> smallest dimension index
        selected_dim = parent_domain[dim]

        domain1 = copy.deepcopy(parent_domain)
        domain2 = copy.deepcopy(parent_domain)

        domain1[dim] = [selected_dim[0], (selected_dim[0] + selected_dim[1]) / 2]
        domain2[dim] = [(selected_dim[0] + selected_dim[1]) / 2, selected_dim[1]]

        node1 = self.node(
            depth=parent.get_depth() + 1,
            index=2 * parent.get_index() - 1,
            parent=parent,
            domain=domain1,
        )
        node2 = self.node(
            depth=parent.get_depth() + 1,
            index=2 * parent.get_index(),
            parent=parent,
            domain=domain2,
        )
        parent.update_children([node1, node2])

        new_deepest = [node1, node2]

        if newlayer:
            self.node_list.append(new_deepest)
            self.depth += 1
        else:
            self.node_list[parent.get_depth() + 1] += new_deepest
