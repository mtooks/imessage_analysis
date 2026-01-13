"""Dashboard builder to combine all visualizations into HTML."""
import plotly.graph_objects as go
from pathlib import Path
from typing import List, Optional
from datetime import datetime


class DashboardBuilder:
    """Build a comprehensive HTML dashboard from Plotly figures."""

    def __init__(self, title: str = "iMessage Analysis Dashboard"):
        """
        Initialize dashboard builder.

        Args:
            title: Main dashboard title
        """
        self.title = title
        self.sections = []

    def add_section(
        self,
        title: str,
        charts: List[go.Figure],
        description: Optional[str] = None,
        html_content: Optional[str] = None
    ):
        """
        Add a section with charts to the dashboard.

        Args:
            title: Section title
            charts: List of Plotly figures
            description: Optional section description
            html_content: Optional raw HTML content (for stats cards, etc.)
        """
        self.sections.append({
            'title': title,
            'charts': charts,
            'description': description,
            'html_content': html_content
        })

    def add_markdown(self, content: str):
        """
        Add a markdown/HTML section.

        Args:
            content: HTML content
        """
        self.sections.append({
            'title': None,
            'charts': [],
            'description': None,
            'html_content': content
        })

    def build(self, output_path: str):
        """
        Generate the final HTML dashboard.

        Args:
            output_path: Path to save HTML file
        """
        # Create output directory if it doesn't exist
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        # Start building HTML
        html_parts = []

        # Add header
        html_parts.append(self._create_header())

        # Add each section
        for section in self.sections:
            html_parts.append(self._create_section(section))

        # Add footer
        html_parts.append(self._create_footer())

        # Combine all HTML
        full_html = '\n'.join(html_parts)

        # Write to file
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(full_html)

        return output_file

    def _create_header(self) -> str:
        """Create HTML header with styling."""
        return f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{self.title}</title>
    <script src="https://cdn.plot.ly/plotly-2.26.0.min.js"></script>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', sans-serif;
            background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
            padding: 20px;
            color: #1C1C1E;
        }}

        .container {{
            max-width: 1400px;
            margin: 0 auto;
            background: white;
            border-radius: 20px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.1);
            overflow: hidden;
        }}

        .header {{
            background: linear-gradient(135deg, #007AFF 0%, #0051D5 100%);
            color: white;
            padding: 60px 40px;
            text-align: center;
        }}

        .header h1 {{
            font-size: 48px;
            font-weight: 700;
            margin-bottom: 10px;
            text-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}

        .header p {{
            font-size: 18px;
            opacity: 0.9;
        }}

        .section {{
            padding: 40px;
            border-bottom: 1px solid #E5E5EA;
        }}

        .section:last-child {{
            border-bottom: none;
        }}

        .section-title {{
            font-size: 32px;
            font-weight: 700;
            margin-bottom: 10px;
            color: #007AFF;
        }}

        .section-description {{
            font-size: 16px;
            color: #8E8E93;
            margin-bottom: 30px;
        }}

        .chart-container {{
            margin: 20px 0;
            background: #F9F9F9;
            border-radius: 12px;
            padding: 20px;
        }}

        .footer {{
            padding: 40px;
            text-align: center;
            background: #F9F9F9;
            color: #8E8E93;
            font-size: 14px;
        }}

        .footer a {{
            color: #007AFF;
            text-decoration: none;
        }}

        .footer a:hover {{
            text-decoration: underline;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>{self.title}</h1>
            <p>Generated on {datetime.now().strftime('%B %d, %Y at %I:%M %p')}</p>
        </div>
"""

    def _create_section(self, section: dict) -> str:
        """Create HTML for a section."""
        html = '<div class="section">\n'

        # Add section title if present
        if section['title']:
            html += f'    <h2 class="section-title">{section["title"]}</h2>\n'

        # Add description if present
        if section['description']:
            html += f'    <p class="section-description">{section["description"]}</p>\n'

        # Add raw HTML content if present
        if section['html_content']:
            html += f'    {section["html_content"]}\n'

        # Add charts
        for i, fig in enumerate(section['charts']):
            chart_id = f"chart_{id(section)}_{i}"
            html += f'    <div class="chart-container" id="{chart_id}"></div>\n'

            # Add Plotly chart script
            chart_json = fig.to_json()
            html += f"""
    <script>
        var chartData = {chart_json};
        Plotly.newPlot('{chart_id}', chartData.data, chartData.layout, {{responsive: true}});
    </script>
"""

        html += '</div>\n'
        return html

    def _create_footer(self) -> str:
        """Create HTML footer."""
        return """
        <div class="footer">
            <p>iMessage Analysis Dashboard</p>
            <p style="margin-top: 10px;">Built with Python, Plotly, and data from your local iMessage archive</p>
            <p style="margin-top: 10px; font-size: 12px;">
                Privacy: All data is processed locally. No information is sent to external servers.
            </p>
        </div>
    </div>
</body>
</html>
"""
