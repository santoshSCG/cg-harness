---
name: medallion-layering
description: Enforce strict raw -> silver -> gold medallion layering rules with no gold-to-raw shortcuts.
---

# medallion-layering

- **Raw:** Immutable landing zone (GCS/external tables); never modified in place.
- **Silver:** Typed, deduplicated, null-handled, conformed entities.
- **Gold:** Business-ready aggregates and dimensions; must read only from silver (or other gold), never directly from raw.
