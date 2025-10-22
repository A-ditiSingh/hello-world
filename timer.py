from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, Iterable, List, Optional
import time


__all__ = ["Timer", "TimeInterval"]


@dataclass(frozen=True)
class TimeInterval:
    """Represents one measured interval from a start to a stop."""

    start_time: datetime
    stop_time: datetime
    duration_seconds: float

    def to_dict(self) -> Dict[str, object]:
        return {
            "start_time": self.start_time.isoformat().replace("+00:00", "Z"),
            "stop_time": self.stop_time.isoformat().replace("+00:00", "Z"),
            "duration_seconds": self.duration_seconds,
        }


class Timer:
    """
    A simple, precise timer that supports multiple start/stop intervals and tracks:
    - The wall-clock time when the timer was first started
    - The duration of each measured interval (start -> stop)
    - The number of successful starts and stops
    - The cumulative measured duration at every stop, since the first start

    Notes
    -----
    - Uses time.perf_counter() for precise duration measurements.
    - Uses timezone-aware UTC datetimes for wall-clock timestamps.
    - Calling start() while already running raises a RuntimeError.
    - Calling stop() when not running raises a RuntimeError.
    """

    def __init__(self) -> None:
        self._first_start_time: Optional[datetime] = None
        self._last_start_time: Optional[datetime] = None
        self._start_perf_mark: Optional[float] = None

        self._start_count: int = 0
        self._stop_count: int = 0

        self._intervals: List[TimeInterval] = []
        self._cumulative_durations_at_stops: List[float] = []
        self._total_measured_seconds: float = 0.0

        self._is_running: bool = False

    # ----------------------------
    # Core control methods
    # ----------------------------
    def start(self) -> None:
        """Begin measuring a new interval.

        Raises
        ------
        RuntimeError
            If the timer is already running.
        """
        if self._is_running:
            raise RuntimeError("Timer is already running. Call stop() before start().")

        now_wall = datetime.now(timezone.utc)
        now_perf = time.perf_counter()

        if self._first_start_time is None:
            self._first_start_time = now_wall

        self._last_start_time = now_wall
        self._start_perf_mark = now_perf
        self._is_running = True
        self._start_count += 1

    def stop(self) -> float:
        """Stop measuring the current interval and record its duration.

        Returns
        -------
        float
            Duration of the stopped interval in seconds.

        Raises
        ------
        RuntimeError
            If the timer is not currently running.
        """
        if not self._is_running or self._start_perf_mark is None or self._last_start_time is None:
            raise RuntimeError("Timer is not running. Call start() first.")

        stop_wall = datetime.now(timezone.utc)
        stop_perf = time.perf_counter()

        duration = stop_perf - self._start_perf_mark
        interval = TimeInterval(
            start_time=self._last_start_time,
            stop_time=stop_wall,
            duration_seconds=duration,
        )

        self._intervals.append(interval)
        self._total_measured_seconds += duration
        self._cumulative_durations_at_stops.append(self._total_measured_seconds)

        self._stop_count += 1
        self._is_running = False
        self._start_perf_mark = None

        return duration

    def reset(self) -> None:
        """Reset all measurements and counters to their initial state."""
        self._first_start_time = None
        self._last_start_time = None
        self._start_perf_mark = None

        self._start_count = 0
        self._stop_count = 0

        self._intervals.clear()
        self._cumulative_durations_at_stops.clear()
        self._total_measured_seconds = 0.0

        self._is_running = False

    # ----------------------------
    # Introspection helpers
    # ----------------------------
    @property
    def is_running(self) -> bool:
        return self._is_running

    @property
    def first_start_time(self) -> Optional[datetime]:
        """Wall-clock time when the timer was first started (UTC)."""
        return self._first_start_time

    @property
    def last_start_time(self) -> Optional[datetime]:
        """Wall-clock time when the most recent start occurred (UTC)."""
        return self._last_start_time

    @property
    def start_count(self) -> int:
        return self._start_count

    @property
    def stop_count(self) -> int:
        return self._stop_count

    @property
    def intervals(self) -> Iterable[TimeInterval]:
        """An iterable view of all recorded intervals in order."""
        return tuple(self._intervals)

    @property
    def total_measured_seconds(self) -> float:
        """Total measured time across all completed intervals (seconds)."""
        return self._total_measured_seconds

    def current_interval_elapsed_seconds(self) -> Optional[float]:
        """Elapsed seconds in the current running interval, if running."""
        if not self._is_running or self._start_perf_mark is None:
            return None
        return time.perf_counter() - self._start_perf_mark

    def cumulative_durations_at_stops(self) -> List[float]:
        """Cumulative measured seconds at each stop since the first start."""
        return list(self._cumulative_durations_at_stops)

    # ----------------------------
    # Reporting helpers
    # ----------------------------
    def to_metrics(self) -> Dict[str, object]:
        """Return a dictionary with the requested metrics.

        Includes:
        - started_at: The first start time (ISO 8601 UTC) or None
        - last_started_at: The most recent start time (ISO 8601 UTC) or None
        - start_count: Number of successful starts
        - stop_count: Number of successful stops
        - last_interval_duration_seconds: Duration of the most recent completed interval, or None
        - total_measured_seconds: Sum of all completed intervals
        - cumulative_durations_at_stops_seconds: Cumulative measured seconds at each stop
        - intervals: List of interval objects with start/stop timestamps and durations
        - is_running: Whether the timer is currently running
        - current_interval_elapsed_seconds: Live elapsed seconds if running, else None
        """
        last_interval_duration = (
            self._intervals[-1].duration_seconds if self._intervals else None
        )
        return {
            "started_at": self._first_start_time.isoformat().replace("+00:00", "Z")
            if self._first_start_time
            else None,
            "last_started_at": self._last_start_time.isoformat().replace("+00:00", "Z")
            if self._last_start_time
            else None,
            "start_count": self._start_count,
            "stop_count": self._stop_count,
            "last_interval_duration_seconds": last_interval_duration,
            "total_measured_seconds": self._total_measured_seconds,
            "cumulative_durations_at_stops_seconds": list(
                self._cumulative_durations_at_stops
            ),
            "intervals": [interval.to_dict() for interval in self._intervals],
            "is_running": self._is_running,
            "current_interval_elapsed_seconds": self.current_interval_elapsed_seconds(),
        }


if __name__ == "__main__":
    # Simple demonstration if executed directly
    t = Timer()
    print("Starting timer...")
    t.start()
    time.sleep(0.15)
    d1 = t.stop()
    print(f"First interval: {d1:.4f}s")

    time.sleep(0.05)

    print("Starting timer again...")
    t.start()
    time.sleep(0.12)
    d2 = t.stop()
    print(f"Second interval: {d2:.4f}s")

    print("\nMetrics:")
    for k, v in t.to_metrics().items():
        print(f"- {k}: {v}")
