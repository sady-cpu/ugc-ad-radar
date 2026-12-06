# Typography

**Inter** — interface, titles, labels and body; weights 400, 500, 600, 700.
[Google Fonts: Inter](https://fonts.google.com/specimen/Inter)

**IBM Plex Mono** — ranks, movement, counts and metric values; weights 400, 500, 600.
[Google Fonts: IBM Plex Mono](https://fonts.google.com/specimen/IBM+Plex+Mono)

Both are free, open-source SIL Open Font License families. No font binaries are included. The demo requests these families from Google Fonts when connected; otherwise Arial and generic monospace are used.

```html
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
```

Suggested scale: 32px / 1.15 for page titles; 20px / 1.3 section headings; 14px / 1.5 body; 12px / 1.45 metadata. Use tabular numerals for comparison. Font family tokens live in `tokens.css`.
