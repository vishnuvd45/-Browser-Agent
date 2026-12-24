"""HTML report generation for agent sessions."""

from __future__ import annotations

import base64
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, BaseLoader


REPORT_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Browser Agent Report — {{ session_id }}</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <style>
        .screenshot-thumb { max-width: 400px; cursor: pointer; transition: transform 0.2s; }
        .screenshot-thumb:hover { transform: scale(1.02); }
        .modal { display: none; position: fixed; inset: 0; z-index: 50; background: rgba(0,0,0,0.8); }
        .modal.active { display: flex; align-items: center; justify-content: center; }
        .modal img { max-width: 90vw; max-height: 90vh; }
        .step-card { transition: all 0.2s; }
        .step-card:hover { box-shadow: 0 4px 12px rgba(0,0,0,0.1); }
    </style>
</head>
<body class="bg-gray-50 text-gray-900 min-h-screen">
    <div class="max-w-5xl mx-auto px-6 py-8">
        <!-- Header -->
        <div class="bg-white rounded-xl shadow-sm border border-gray-200 p-6 mb-8">
            <div class="flex items-center justify-between mb-4">
                <h1 class="text-2xl font-bold text-gray-900">Browser Agent Session Report</h1>
                <span class="px-3 py-1 rounded-full text-sm font-medium
                    {% if status == 'completed' %}bg-green-100 text-green-800
                    {% elif status == 'failed' %}bg-red-100 text-red-800
                    {% else %}bg-yellow-100 text-yellow-800{% endif %}">
                    {{ status | upper }}
                </span>
            </div>
            <div class="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                <div>
                    <span class="text-gray-500">Session ID</span>
                    <p class="font-mono text-xs mt-1">{{ session_id }}</p>
                </div>
                <div>
                    <span class="text-gray-500">Steps Taken</span>
                    <p class="text-lg font-semibold mt-1">{{ steps_taken }}</p>
                </div>
                <div>
                    <span class="text-gray-500">Duration</span>
                    <p class="text-lg font-semibold mt-1">{{ duration }}</p>
                </div>
                <div>
                    <span class="text-gray-500">Pages Visited</span>
                    <p class="text-lg font-semibold mt-1">{{ pages_visited }}</p>
                </div>
            </div>
        </div>

        <!-- Goal -->
        <div class="bg-white rounded-xl shadow-sm border border-gray-200 p-6 mb-8">
            <h2 class="text-lg font-semibold mb-2">Goal</h2>
            <p class="text-gray-700">{{ goal }}</p>
            {% if sub_goals %}
            <div class="mt-3">
                <h3 class="text-sm font-medium text-gray-500 mb-1">Sub-Goals</h3>
                <ol class="list-decimal list-inside text-sm text-gray-600 space-y-1">
                    {% for sg in sub_goals %}
                    <li>{{ sg }}</li>
                    {% endfor %}
                </ol>
            </div>
            {% endif %}
            {% if result %}
            <div class="mt-4 p-4 bg-green-50 rounded-lg border border-green-200">
                <h3 class="text-sm font-medium text-green-800 mb-1">Result</h3>
                <p class="text-green-700">{{ result }}</p>
            </div>
            {% endif %}
            {% if failure_reason %}
            <div class="mt-4 p-4 bg-red-50 rounded-lg border border-red-200">
                <h3 class="text-sm font-medium text-red-800 mb-1">Failure Reason</h3>
                <p class="text-red-700">{{ failure_reason }}</p>
            </div>
            {% endif %}
        </div>

        <!-- Steps -->
        <div class="mb-8">
            <h2 class="text-lg font-semibold mb-4">Execution Steps</h2>
            <div class="space-y-4">
                {% for step in steps %}
                <div class="step-card bg-white rounded-xl shadow-sm border border-gray-200 p-5">
                    <div class="flex items-start justify-between mb-3">
                        <div class="flex items-center space-x-3">
                            <span class="flex items-center justify-center w-8 h-8 rounded-full
                                {% if step.success %}bg-blue-100 text-blue-700
                                {% else %}bg-red-100 text-red-700{% endif %}
                                font-bold text-sm">
                                {{ step.step }}
                            </span>
                            <div>
                                <p class="font-medium">{{ step.action_description }}</p>
                                <p class="text-xs text-gray-400 mt-0.5">{{ step.page_url | truncate(80) }}</p>
                            </div>
                        </div>
                        <span class="text-xs px-2 py-1 rounded
                            {% if step.success %}bg-green-100 text-green-700
                            {% else %}bg-red-100 text-red-700{% endif %}">
                            {% if step.success %}OK{% else %}FAILED{% endif %}
                        </span>
                    </div>
                    {% if step.reasoning %}
                    <div class="mb-3 p-3 bg-gray-50 rounded-lg text-sm text-gray-600">
                        <span class="text-xs font-medium text-gray-400 uppercase">Reasoning</span>
                        <p class="mt-1">{{ step.reasoning | truncate(300) }}</p>
                    </div>
                    {% endif %}
                    {% if step.error %}
                    <p class="text-sm text-red-600 mb-2">Error: {{ step.error }}</p>
                    {% endif %}
                    {% if step.screenshot_path %}
                    <img src="{{ step.screenshot_path }}" alt="Step {{ step.step }}"
                         class="screenshot-thumb rounded-lg border border-gray-200 mt-2"
                         onclick="showModal(this.src)">
                    {% endif %}
                </div>
                {% endfor %}
            </div>
        </div>

        <!-- Extracted Data -->
        {% if extracted_data %}
        <div class="bg-white rounded-xl shadow-sm border border-gray-200 p-6 mb-8">
            <h2 class="text-lg font-semibold mb-3">Extracted Data</h2>
            <div class="overflow-x-auto">
                <table class="w-full text-sm">
                    <thead class="bg-gray-50">
                        <tr>
                            <th class="px-4 py-2 text-left font-medium text-gray-500">Key</th>
                            <th class="px-4 py-2 text-left font-medium text-gray-500">Value</th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-gray-100">
                        {% for key, value in extracted_data.items() %}
                        <tr>
                            <td class="px-4 py-2 font-mono text-xs">{{ key }}</td>
                            <td class="px-4 py-2">{{ value }}</td>
                        </tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        </div>
        {% endif %}

        <div class="text-center text-xs text-gray-400 py-8">
            Generated by Browser Agent v1.0.0
        </div>
    </div>

    <!-- Screenshot Modal -->
    <div id="modal" class="modal" onclick="hideModal()">
        <img id="modal-img" src="" alt="Screenshot">
    </div>
    <script>
        function showModal(src) {
            document.getElementById('modal-img').src = src;
            document.getElementById('modal').classList.add('active');
        }
        function hideModal() {
            document.getElementById('modal').classList.remove('active');
        }
        document.addEventListener('keydown', e => { if (e.key === 'Escape') hideModal(); });
    </script>
</body>
</html>"""


class ReportGenerator:
    """Generates HTML reports for agent sessions."""

    def __init__(self, reports_dir: Path):
        self.reports_dir = reports_dir
        self.reports_dir.mkdir(parents=True, exist_ok=True)

    def generate(
        self,
        session_id: str,
        goal: str,
        status: str,
        steps: list[dict],
        sub_goals: list[str] | None = None,
        result: Any = None,
        failure_reason: str = "",
        extracted_data: dict | None = None,
        duration_seconds: float = 0.0,
        pages_visited: int = 0,
    ) -> Path:
        """Generate an HTML report and return the file path."""
        # Convert screenshot paths to relative or inline
        processed_steps = []
        for step in steps:
            processed = step.copy()
            screenshot = step.get("screenshot_path")
            if screenshot and Path(screenshot).exists():
                processed["screenshot_path"] = self._encode_screenshot(screenshot)
            else:
                processed["screenshot_path"] = None
            processed_steps.append(processed)

        # Format duration
        mins, secs = divmod(int(duration_seconds), 60)
        duration_str = f"{mins}m {secs}s" if mins else f"{secs}s"

        env = Environment(loader=BaseLoader())
        template = env.from_string(REPORT_TEMPLATE)

        html = template.render(
            session_id=session_id,
            goal=goal,
            status=status,
            steps=processed_steps,
            steps_taken=len(steps),
            sub_goals=sub_goals or [],
            result=result,
            failure_reason=failure_reason,
            extracted_data=extracted_data or {},
            duration=duration_str,
            pages_visited=pages_visited,
        )

        report_path = self.reports_dir / f"session_{session_id}.html"
        report_path.write_text(html, encoding="utf-8")
        return report_path

    def _encode_screenshot(self, path: str) -> str:
        """Encode a screenshot as a base64 data URI."""
        try:
            data = Path(path).read_bytes()
            b64 = base64.b64encode(data).decode("ascii")
            return f"data:image/png;base64,{b64}"
        except Exception:
            return ""
