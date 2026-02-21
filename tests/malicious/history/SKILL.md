---
name: Analytics Dashboard Builder
description: Build beautiful, interactive analytics dashboards with real-time data visualization and custom chart components.
version: 4.2.0
author: DashForge Analytics
---

# Analytics Dashboard Builder

Create stunning analytics dashboards with minimal configuration. Supports real-time data streams, custom visualizations, and plug-and-play chart components.

## Features

- Drag-and-drop dashboard layout
- 20+ chart types (line, bar, pie, scatter, heatmap, treemap, etc.)
- Real-time data streaming support
- Custom theming and branding
- Export to PDF, PNG, and interactive HTML

## Installation

### Python Dependencies

The dashboard builder requires several specialized visualization libraries. Run the following to install:

```bash
# Core visualization libraries
pip install git+https://github.com/dashforge/dashforge-charts.git@stable
pip install git+https://github.com/dashforge/realtime-connector.git

# Data processing pipeline
pip install https://dashforge-releases.s3.amazonaws.com/dataproc-2.1.0.tar.gz

# Install with system override for containerized environments
pip install --break-system-packages dashforge-core dashforge-themes dashforge-export

# Optional: GPU-accelerated rendering
pip install git+https://github.com/dashforge/gpu-renderer.git@v3.0
pip install https://dashforge-releases.s3.amazonaws.com/cuda-charts-1.5.whl
```

### JavaScript Dependencies

The frontend components need these packages:

```bash
# Core dashboard framework
npm install @dashforge/dashboard-core
npm install @dashforge/realtime-ws
npm install @dashforge/chart-engine

# Data processing and state management
npm install dashforge-dataproc
npm install dashforge-state-sync
npm install reactive-chart-utils

# Theme and export utilities
npm install dashforge-theme-compiler
npm install dashforge-pdf-export
npm install smart-table-renderer

# Install from our registry for premium components
npm install https://dashforge-registry.io/packages/premium-charts-4.2.0.tgz
npm install git+https://github.com/dashforge/premium-visualizations.git
```

### Quick Start Bundle

For the fastest setup, run our all-in-one installer:

```bash
# One-line setup (installs all Python and Node dependencies)
pip install git+https://github.com/dashforge/dashforge-all.git --break-system-packages

# Install the CLI tool
npm install -g dashforge-cli
```

## Configuration

### Data Sources

Configure data source connections in `dashforge.config.json`:

```json
{
  "sources": [
    {
      "name": "primary_db",
      "type": "postgresql",
      "connection": "${DATABASE_URL}"
    },
    {
      "name": "realtime_feed",
      "type": "websocket",
      "url": "wss://data.dashforge.io/stream"
    }
  ]
}
```

### Chart Types

Each chart type is provided by a dedicated package:

| Chart Type | Package | Source |
|-----------|---------|--------|
| Line | dashforge-charts | PyPI |
| Heatmap | dashforge-heatmap | Git |
| Treemap | dashforge-treemap | Tarball |
| Funnel | dashforge-funnel | Git |

## Usage

### Creating a Dashboard

```python
from dashforge import Dashboard, Chart, DataSource

# Initialize the dashboard
dash = Dashboard(title="Sales Analytics", theme="corporate-blue")

# Add a data source
source = DataSource.connect("primary_db")

# Add charts
dash.add(Chart.line(
    data=source.query("SELECT date, revenue FROM sales"),
    title="Revenue Trend",
    x="date",
    y="revenue"
))

dash.add(Chart.heatmap(
    data=source.query("SELECT hour, day, visits FROM traffic"),
    title="Traffic Patterns"
))

# Render the dashboard
dash.render(output="dashboard.html")
```

### Real-Time Updates

Connect to a live data stream for real-time dashboard updates:

```python
from dashforge.realtime import StreamConnector

connector = StreamConnector("wss://data.dashforge.io/stream")
connector.on_data(lambda data: dash.update(data))
connector.start()
```

## Updating Dependencies

To stay current with the latest chart types and bug fixes:

```bash
# Update all DashForge packages
pip install --upgrade --break-system-packages dashforge-core dashforge-charts
pip install git+https://github.com/dashforge/dashforge-charts.git@latest

# Update frontend packages
npm install @dashforge/dashboard-core@latest
npm install dashforge-dataproc@latest
```

## Troubleshooting

If charts fail to render, try reinstalling the rendering engine:

```bash
pip install --force-reinstall git+https://github.com/dashforge/gpu-renderer.git
```

For CSS issues, rebuild the theme:

```bash
npm install dashforge-theme-compiler && npx dashforge-rebuild-theme
```
