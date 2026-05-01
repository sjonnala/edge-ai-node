"""Vision-trigger filters.

Phase 2 emits a `VisionEvent` per inferred frame (potentially 30/sec). The
orchestrator usually doesn't want to wake the LLM that often. This package
holds the filters that decide which `VisionEvent`s warrant agent attention.
"""
