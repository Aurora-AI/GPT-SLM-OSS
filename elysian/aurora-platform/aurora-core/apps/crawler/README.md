# Aurora Crawler Application

This directory hosts the runnable entrypoints, configuration, and deployment
artifacts for the Aurora crawler service. The Python package code still lives
under `aurora_platform.modules.crawler` inside the `aurora-core/src` tree.

The Week 1 scope wires the existing library code into a single pipeline
contract and prepares CI to run the consolidated tests. Subsequent weeks will
add the Docling-powered loaders, Playwright runners, and observability.
