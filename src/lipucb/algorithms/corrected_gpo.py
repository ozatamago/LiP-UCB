"""GPO(HCT) scheduler following Shang et al. (2019), Algorithm 5.

This replaces PyXAB 0.3.0's GPO control flow, without modifying site-packages.
HCT training and validation each receive floor(T/(2*N)) observations.
A uniformly selected training query is recommended to the validation stage.
"""
from __future__ import annotations

import math
import numpy as np


class CorrectedGPO:
    implementation_version = "gpo_hct_scheduler_v1"

    def __init__(self, *, numax, rhomax, rounds, domain, partition, algo, rng):
        if not 0 < rhomax < 1:
            raise ValueError("rhomax must be in (0, 1)")
        self.rounds = int(rounds)
        if self.rounds < 2:
            raise ValueError("GPO requires at least two evaluations")
        self.numax, self.rhomax = numax, rhomax
        self.domain, self.partition, self.algo = domain, partition, algo
        self.rng = rng
        self.Dmax = math.log(2) / math.log(1 / rhomax)
        half = self.rounds / 2
        # The asymptotic schedule needs a positive budget per phase. For tiny
        # smoke-test horizons, use the largest feasible number of instances.
        raw_n = (math.ceil(0.5 * self.Dmax * math.log(half / math.log(half)))
                 if half > 1 else 1)
        self.N = min(max(1, raw_n), self.rounds // 2)
        self.half_phase_length = self.rounds // (2 * self.N)
        self.phase, self.counter = 1, 0
        self.curr_algo = None
        self.goodx = None
        self.V_x, self.V_reward = [], []
        self.phase_records = []
        self._training_points = []
        self._pending = None
        self.completed_evaluations = 0

    def pull(self, time):
        if self._pending is not None:
            raise RuntimeError("An outstanding query needs a reward")
        if self.completed_evaluations >= self.rounds:
            raise RuntimeError("GPO budget exhausted")
        h = self.half_phase_length
        if self.phase > self.N:
            self._pending = "remainder"
            return list(self.goodx)
        if self.counter == 0:
            rho = self.rhomax ** (2 * self.N / (2 * self.phase + 1))
            self.curr_algo = self.algo(nu=self.numax, rho=rho,
                                      domain=self.domain, partition=self.partition)
            self._training_points = []
            self.phase_records.append({"phase": self.phase, "rho": rho,
                                       "training": 0, "validation": 0})
        if self.counter < h:
            point = list(self.curr_algo.pull(self.counter + 1))
            self._training_points.append(point)
            self._pending = "training"
        else:
            if self.counter == h:
                index = int(self.rng.integers(h))
                self.goodx = list(self._training_points[index])
                self.phase_records[-1]["recommendation_index"] = index
                self.V_x.append(list(self.goodx))
                self.V_reward.append(0.0)
            point = list(self.goodx)
            self._pending = "validation"
        return point

    def receive_reward(self, time, reward):
        if self._pending is None:
            raise RuntimeError("No outstanding query")
        if self._pending == "training":
            self.curr_algo.receive_reward(self.counter + 1, float(reward))
            self.phase_records[-1]["training"] += 1
        elif self._pending == "validation":
            record = self.phase_records[-1]
            record["validation"] += 1
            n = record["validation"]
            self.V_reward[-1] += (float(reward) - self.V_reward[-1]) / n
        self.completed_evaluations += 1
        self._pending = None
        if self.phase <= self.N:
            self.counter += 1
            if self.counter == 2 * self.half_phase_length:
                self.phase += 1
                self.counter = 0
                if self.phase > self.N:
                    # Validation means use all phases, including the last.
                    self.goodx = list(self.V_x[int(np.argmax(self.V_reward))])

    def get_last_point(self):
        if self.phase <= self.N:
            raise RuntimeError("Validation has not finished")
        return list(self.goodx)
