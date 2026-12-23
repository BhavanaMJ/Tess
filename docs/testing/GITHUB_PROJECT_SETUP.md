# GitHub Project Management Setup Guide

Because `gh` CLI is not installed/authenticated in the local environment and no unapproved remote mutations are permitted, this guide documents how to configure the GitHub Projects v2 board for `BhavanaMJ/Tess`.

## Recommended Project Fields

Create a GitHub Project (v2) linked to `BhavanaMJ/Tess` with the following custom fields:

| Field Name | Type | Options / Format |
|---|---|---|
| **Module** | Single select | `Core`, `Piggy`, `Wardrobe`, `Orna`, `Health`, `Agent` |
| **Feature ID** | Text | e.g., `PIGGY-01`, `WARDROBE-03` |
| **Implementation Status** | Single select | `BACKLOG`, `READY`, `IMPLEMENTING`, `TESTING`, `FAILED`, `VERIFIED`, `BLOCKED` |
| **Test Status** | Single select | `NOT TESTED`, `VERIFIED`, `VERIFIED WITH LIMITATIONS`, `FAILED`, `BLOCKED` |
| **Blockers** | Text | Blocking dependency or defect link |
| **Pull Request** | Text / Link | PR URL or number |
| **Test Evidence** | Text | Link to report or CI run |

## Issue Template

Use `.github/ISSUE_TEMPLATE/feature_tracking.yml` when creating feature issues on GitHub so every feature captures Module, Feature ID, Acceptance Criteria, Statuses, Blockers, PR, and Test Evidence consistently.

