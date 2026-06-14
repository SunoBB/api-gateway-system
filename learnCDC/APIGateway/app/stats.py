from dataclasses import dataclass, field


@dataclass  # stats container
class GatewayStats:  # gateway counters
    total_requests: int = 0  # all requests
    total_errors: int = 0  # server errors
    rate_limited: int = 0  # rate limited count
    auth_failed: int = 0  # auth failures
    cache_hits: int = 0  # cache hits
    cache_misses: int = 0  # cache misses
    circuit_open: int = 0  # circuit open blocks
    by_status: dict[int, int] = field(default_factory=dict)  # status histogram

    def record(  # update counters
        self,                    # instance stats
        status_code: int,        # ma trang thai
    ) -> None:
        """
        Cap nhat thong ke dua tren status code.

        Tra ve:
            None
        """
        self.total_requests += 1                          # tang tong request
        self.by_status[status_code] = (                   # cap nhat histogram
            self.by_status.get(status_code, 0) + 1
        )
        if status_code >= 500:                            # dem loi server
            self.total_errors += 1                        # tang so loi
