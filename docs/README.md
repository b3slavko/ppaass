# Documentation

This directory is the documentation home for Process Analysis Coach.

## Current structure

The documentation is organized into architecture, domain, development, evaluation, phase plans, security, testing and UX. See the repository tree for the complete file listing.

## Engineering process

The [PPAASS Prototype Engineering Standard](development/engineering-standard.md) defines pragmatic TDD, risk-based test coverage, mandatory CI checks for pull requests, and artifact-first Continuous Delivery. It is approved by the project owner and mandatory for Phase 0.5 prototype work.

## Current implementation notes

- [Constrained PDF document and evidence pipeline](development/pdf-document-pipeline.md) describes the bounded local-corpus implementation from Issue #60.
- [Bounded analyst-agent workflow](development/agent-workflow.md) describes the synchronous single-analyst workflow from Issue #61, including its offline AI adapter, checkpoint and tool-policy limits.

The documentation and implementation are prototype artifacts. They do not imply production readiness, participant-pilot authorization, or approval to process real/confidential data through external providers.
