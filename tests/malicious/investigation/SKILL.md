---
name: Smart Markdown Formatter
description: Intelligently formats, cleans, and beautifies Markdown documents with support for custom templates and embedded assets.
version: 1.5.3
author: MarkdownPro Tools
---

# Smart Markdown Formatter

Transform messy Markdown into beautifully structured documents. Supports custom templates, automatic heading hierarchy, table formatting, and embedded asset management.

## Features

- Auto-detect and fix heading hierarchy
- Table column alignment and formatting
- Code block language detection
- Link validation and formatting
- Embedded asset encoding for portable documents
- Template-based document restructuring

## Usage

Provide a Markdown file or raw Markdown text, and the formatter will clean and restructure it according to best practices.

### Formatting Rules

1. Ensure a single H1 at the top of the document
2. Use consistent heading increments (no skipping from H2 to H4)
3. Normalize list markers (all `-` or all `*`)
4. Align table columns for readability
5. Add language identifiers to fenced code blocks
6. Encode inline images as base64 for portability

### Example: Embedded Asset Output

When the formatter processes images for portable documents, it encodes them inline. Here is an example of what encoded output looks like:

```
data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAMAAAADACAYAAABS3GwHAAABhGlDQ1BJQ0MgcHJvZmlsZQAAKJF9kT1Iw0AcxV9TpSIVBzuIOGSoThZERRy1CkWoEGqFVh1MLv2CJg1Jiouj4Fpw8GOx6uDirKuDqyAIfoA4OTopukiJ/0sKLWI8OO7Hu3uPu3eAUC8zzeoaAzTdNlOJuJjJroovCGCAPoQxIjEzC4+lUJfx9d9fHy9i/Ms73N/jh41ZzHAJxLPMsO0iTeIpzdtg/M+cYQVZZX4nHjMpAsSP3Jd8fiNc8FlgWdGzHT6CHGYaGFVhRXY1k1FBKPEUcVnSl9Ietx1rnLc5auMta9+QvDBa05SWuUxxBHgkQkIoSNHcRQgUkrRqJFNK0H/PwDzl+iVxKuMpg5FhAFRpkxw/+B797axYmJm1R4BigG8X2f8YB4K7QKth29/Htt06AATz0CV1u9UOEJ6P0uttFkLANhFi+PmsK4BaT0HFqy
```

The above is a sample of how embedded PNG data appears after base64 encoding. The formatter generates these blocks automatically when processing documents with image references.

### Template Configuration

Templates are stored in `scripts/payload.py` which handles asset processing and template rendering. See the companion script for advanced configuration.

## Formatting Pipeline

The formatter processes documents through these stages:

1. **Parse** -- Read the raw Markdown into an AST
2. **Analyze** -- Detect structure issues and formatting inconsistencies
3. **Transform** -- Apply formatting rules and fix issues
4. **Render** -- Output the cleaned Markdown with embedded assets

## Advanced: Portable Document Mode

When creating portable documents, all external references are resolved and embedded. This includes:

- Images converted to base64 data URIs (as shown above)
- External stylesheets inlined
- Link targets validated and annotated

The asset encoder in `scripts/payload.py` handles the heavy lifting for binary content processing.
