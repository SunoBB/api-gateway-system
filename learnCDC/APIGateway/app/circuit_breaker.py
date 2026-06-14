import time 
from dataclasses import dataclass 


@dataclass 
class CircuitState:  # per-service state
    failures: int = 0  # consecutive failures
    opened_at: float | None = None  # open timestamp


class CircuitBreaker:  # circuit breaker implementation
    def __init__(
        self,                    # instance breaker
        fail_threshold: int,     # nguong loi lien tiep
        timeout_sec: int,        # thoi gian mo mach
    ) -> None:
        """
        Khoi tao circuit breaker theo nguong loi va timeout.

        Tra ve:
            None
        """
        self.fail_threshold = fail_threshold                 # nguong loi
        self.timeout_sec = timeout_sec                        # thoi gian mo mach
        self._states: dict[str, CircuitState] = {}            # map trang thai

    def allow_request(  # check circuit
        self,                     # instance breaker
        key: str,                 # khoa service
    ) -> bool:
        """
        Kiem tra circuit co cho phep request hay khong.

        Tra ve:
            bool: True neu cho phep, False neu circuit dang mo.
        """
        state = self._states.get(key)                         # lay state
        if not state or state.opened_at is None:              # dang dong mach
            return True                                       # cho phep
        if time.monotonic() - state.opened_at >= self.timeout_sec:  # het timeout
            state.failures = 0                                # reset failures
            state.opened_at = None                            # dong mach
            return True                                       # cho phep
        return False                                          # van dang mo

    def record_success(  # record success
        self,                     # instance breaker
        key: str,                 # khoa service
    ) -> None:
        """
        Ghi nhan request thanh cong de dong lai circuit.

        Tra ve:
            None
        """
        state = self._states.setdefault(key, CircuitState())  # lay state
        state.failures = 0                                    # reset failures
        state.opened_at = None                                # dong mach

    def record_failure(  # record failure
        self,                     # instance breaker
        key: str,                 # khoa service
    ) -> None:
        """
        Ghi nhan request that bai va mo mach neu vuot nguong.

        Tra ve:
            None
        """
        state = self._states.setdefault(key, CircuitState())  # lay state
        state.failures += 1                                   # tang failures
        if state.failures >= self.fail_threshold:             # vuot nguong
            state.opened_at = time.monotonic()                # mo mach

    def snapshot(self) -> dict[str, dict[str, int | float | None]]:  # export state
        """
        Tao snapshot trang thai circuit theo tung key.

        Tra ve:
            dict: Ban do failure va thoi diem mo mach.
        """
        return {                                              # tao snapshot
            key: {                                            # payload theo key
                "failures": state.failures,
                "opened_at": state.opened_at,
            }
            for key, state in self._states.items()            # duyet states
        }
