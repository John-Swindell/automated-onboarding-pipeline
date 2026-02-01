# Automated Onboarding Pipeline & Headless LMS

## Overview
This repository contains the core automation logic for the "Zero-Touch" Onboarding Pipeline I architected for **Tekly Studio**.

The system was designed to scale a technical internship cohort (30+ engineers) with a lean operations team. It manages the entire candidate lifecycle—from **Offer** to **First Commit** without any human intervention.

> **Note on Repository Contents:**
> This repository contains a **sanitized, generalized version** of the production codebase live at Tekly Studio for this portfolio.
> While the architectural patterns (State Machines, API Orchestration, JWT Auth) remain intact, specific proprietary modules, including the **OpenAI Curriculum Synthesis engine** and the **GitHub IssueOps Webhook handlers**, have been omitted or replaced with standard logic placeholders for security and IP protection.

[*Click here to read the full case study](https://jswindell.dev/blogs/)

## The Challenge
Managing high-volume recruitment created a bottleneck; manual onboarding involved dozens of hours sending offers, tracking signatures, and provisioning permissions. We needed a scalable system to handle the lifecycle from **Offer Queued** to **Day 1 Onboarding** without human intervention.

## The Solution
I architected an event-driven automation pipeline using Python micro-services. The system utilizes Airtable as a relational state engine, orchestrating interactions between DocuSign, Google Drive, and GitHub to create a **"Headless LMS"** that provisions resources in real-time based on candidate milestones.

## Architecture & Key Implementations

![Onboarding Architecture Diagram](https://github.com/John-Swindell/jswindell.dev/blob/main/static/images/projects/tekly-onboarding-diagram.png)

### 1. Orchestration & State Management (`automation_scheduler.py`)
* **Event-Driven Architecture:** A resilient Python controller manages sequential jobs for high-volume processing.
* **One-Way Ratchet:** The ETL layer implements strict logic to manage lifecycle states (`Queued` → `Sent` → `Signed` → `Onboarding`). This ensures **idempotency**, preventing automated imports from overwriting manual progress (e.g., an import cannot revert a "Signed" candidate back to "Applied").

### 2. The "Offer Engine" (`offer_automation.py`)
* **JWT Integration:** Implements a robust DocuSign integration using JWT Authentication for headless server-to-server communication.
* **Dynamic Envelopes:** The system detects "Queued" candidates and dynamically generates composite PDF envelopes (Offer Letter + NDA) with variable data injection, ensuring legal compliance without manual drafting.

### 3. "IssueOps" & Infrastructure as Code (`drive_access_provisioner.py`)
* **Magic Link Provisioning:** In production, this system replaces manual invites with a workflow where interns trigger a GitHub Action by opening a specific Issue. This validates their status and automatically:
    * Invites them to the private Organization.
    * Provisions a private repository from a template.
    * Injects granular team permissions (Least Privilege Access).
* **Headless LMS:** The provisioning service interacts with the Google Drive API to programmatically grant Reader permissions to specific curriculum folders only after legal requirements are met.

### 4. AI-Driven Knowledge Engineering (`onboarding_doc_generator.py`)
* **Curriculum Synthesis:** Leveraged the OpenAI API (GPT-4) to ingest unstructured internal documentation and synthesize it into standardized, role-specific learning tracks.
* **Outcome:** This allowed us to deploy a structured curriculum in days rather than weeks, without dedicated instructional design resources.

## Tech Stack
* **Core:** Python 3.9 (Pandas, Requests)
* **Auth:** OAuth 2.0, JWT (JSON Web Token)
* **APIs:** Airtable, DocuSign eSignature, Google Drive/Docs
* **Deployment:** Docker-ready (currently scheduled via Cron)