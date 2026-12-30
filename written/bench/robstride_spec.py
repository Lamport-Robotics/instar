"""The Spec of one RobStride motor's bench test, and its checks. Version 1.
Moved out of robstride_bench.py at its version 10, unchanged, so that file
stays under the size limit. A Spec that breaks a rule raises SpecError
before anything is opened or sent.
"""

VERSION = 1


class SpecError(Exception):
    pass


def _need(cond, msg):
    # python -O skips asserts
    if not cond:
        raise SpecError(msg)


class Spec:

    def __init__(self, **kw):
        self.kt_param = None   # no torque constant check unless the Spec asks
        self.version = "?"
        self.__dict__.update(kw)
        k = self.kt_param
        self.kt_params = tuple(k) if isinstance(k, (tuple, list)) else ((k,) if k else ())
        _need(0 < self.torque_limit <= self.t_max, "torque limit outside manual range")
        _need(0 < self.speed_limit <= self.v_max, "speed limit outside manual range")
        _need(0 < self.kp_limit <= self.kp_max, "kp limit outside manual range")
        _need(0 < self.kd_limit <= self.kd_max, "kd limit outside manual range")
        _need(0 < self.hold_kd <= self.kd_limit, "hold kd above kd limit")
        _need(0 < self.current_limit <= self.current_max, "current limit outside range")
        _need(self.vbus_enable_max < self.vbus_stop < self.vbus_rated_max,
              "bus voltage limits out of order")
        _need(all(0 < t <= self.torque_limit for t in self.hold_torques),
              "a hold torque is above the torque limit")
        _need(list(self.hold_torques) == sorted(self.hold_torques),
              "hold torques must rise, so a bad scale reading stops before a higher one")
        if self.kt_params:
            _need(len(set(self.kt_params)) == len(self.kt_params), "kt index twice")
            _need(all(0 <= i <= 0xFFFF for i in self.kt_params), "kt index above 0xFFFF")
            _need(self.kt_expected > 0, "kt_expected must be above 0")
            _need(0 < self.kt_tol < 0.5, "kt_tol must be between 0 and 0.5")
            _need(0 < self.current_limit_kt_ok <= self.current_limit,
                  "lowered fence must not be above current_limit")
            _need(self.torque_limit / self.kt_expected < self.current_limit_kt_ok,
                  "lowered fence would block the torque limit")
