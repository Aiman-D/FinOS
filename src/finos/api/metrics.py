"""Prometheus-compatible metrics exposition without external dependencies."""

from __future__ import annotations

import threading


class MetricsCollector:
    """Thread-safe collector for HTTP and Agent operational metrics."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.request_counts: dict[tuple[str, str, int], int] = {}
        self.request_durations: dict[tuple[str, str], tuple[float, int]] = {}
        self.agent_invocations: dict[str, int] = {}
        self.eval_pass_rate: float = 1.0

    def record_request(self, method: str, path: str, status_code: int, duration_sec: float) -> None:
        """Record an incoming HTTP request and its latency."""
        with self._lock:
            key = (method, path, status_code)
            self.request_counts[key] = self.request_counts.get(key, 0) + 1

            dur_key = (method, path)
            curr_sum, curr_cnt = self.request_durations.get(dur_key, (0.0, 0))
            self.request_durations[dur_key] = (curr_sum + duration_sec, curr_cnt + 1)

    def record_agent_invocation(self, agent_name: str) -> None:
        """Record a sub-agent execution event."""
        with self._lock:
            self.agent_invocations[agent_name] = self.agent_invocations.get(agent_name, 0) + 1

    def set_eval_pass_rate(self, pass_rate: float) -> None:
        """Update the eval suite pass rate gauge."""
        with self._lock:
            self.eval_pass_rate = pass_rate

    def export_prometheus_text(self) -> str:
        """Generate Prometheus exposition text format (version 0.0.4)."""
        with self._lock:
            lines = [
                "# HELP finos_http_requests_total Total HTTP requests received",
                "# TYPE finos_http_requests_total counter",
            ]
            if not self.request_counts:
                lines.append('finos_http_requests_total{method="GET",path="/health",status="200"} 0')
            else:
                for (method, path, status), count in sorted(self.request_counts.items()):
                    lines.append(f'finos_http_requests_total{{method="{method}",path="{path}",status="{status}"}} {count}')

            lines.extend(
                [
                    "# HELP finos_http_request_duration_seconds Request duration in seconds",
                    "# TYPE finos_http_request_duration_seconds summary",
                ]
            )
            if not self.request_durations:
                lines.append('finos_http_request_duration_seconds_sum{method="GET",path="/health"} 0.000000')
                lines.append('finos_http_request_duration_seconds_count{method="GET",path="/health"} 0')
            else:
                for (method, path), (total_sec, count) in sorted(self.request_durations.items()):
                    lines.append(f'finos_http_request_duration_seconds_sum{{method="{method}",path="{path}"}} {total_sec:.6f}')
                    lines.append(f'finos_http_request_duration_seconds_count{{method="{method}",path="{path}"}} {count}')

            lines.extend(
                [
                    "# HELP finos_agent_invocations_total Total sub-agent executions",
                    "# TYPE finos_agent_invocations_total counter",
                ]
            )
            if not self.agent_invocations:
                lines.append('finos_agent_invocations_total{agent="none"} 0')
            else:
                for agent, count in sorted(self.agent_invocations.items()):
                    lines.append(f'finos_agent_invocations_total{{agent="{agent}"}} {count}')

            lines.extend(
                [
                    "# HELP finos_eval_pass_rate Current evaluation pass rate (0.0 to 1.0)",
                    "# TYPE finos_eval_pass_rate gauge",
                    f"finos_eval_pass_rate {self.eval_pass_rate:.4f}",
                    "# HELP finos_system_info System metadata",
                    "# TYPE finos_system_info gauge",
                    'finos_system_info{version="0.1.0",framework="fastapi_langgraph"} 1',
                ]
            )
            return "\n".join(lines) + "\n"


metrics = MetricsCollector()
