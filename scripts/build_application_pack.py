from __future__ import annotations

import html
import json
import re
import subprocess
import time
from pathlib import Path

from bs4 import BeautifulSoup
from bs4.element import NavigableString


ROOT = Path(__file__).resolve().parents[1]
MENTOR_DIR = ROOT / "clankedin"
JOBS_PATH = ROOT / "output" / "linkedin_easy_apply_jobs.json"
BASE_RESUME = ROOT / "resume" / "root_resume_base.html"
OUT_DIR = ROOT / "output" / "application_pack_5"
UPLOADS_PATH = OUT_DIR / "uploaded_urls.json"


CONTACTS = {
    "Gleantap": [
        {
            "label": "Likely founder contact",
            "name": "Sagar Babber",
            "role": "Founder and CEO, Gleantap",
            "url": "https://www.linkedin.com/in/sagarbabber/",
        },
        {
            "label": "Company",
            "name": "Gleantap",
            "role": "Company LinkedIn",
            "url": "https://www.linkedin.com/company/gleantap",
        },
        {
            "label": "Engineering contact",
            "name": "Rohan Mahajan",
            "role": "Lead Software Engineer, Gleantap",
            "url": "https://in.linkedin.com/in/rohanmahajan707",
        },
    ],
    "Crossing Hurdles": [
        {
            "label": "Job poster / founder",
            "name": "Sankalp Chhabra",
            "role": "Founder, Recruitment Consultant",
            "url": "https://in.linkedin.com/in/sankalpchhabra",
        },
        {
            "label": "Recruiter",
            "name": "Vinayak Prashar",
            "role": "Global Talent Acquisition Specialist",
            "url": "https://in.linkedin.com/in/vinayak-prashar-88a3571ba",
        },
        {
            "label": "HR / recruiter",
            "name": "Priti Pandey",
            "role": "Global Talent Acquisition Specialist",
            "url": "https://in.linkedin.com/in/priti-pandey-4477371b0",
        },
    ],
    "Syntasa": [
        {
            "label": "Founder",
            "name": "Jay Marwaha",
            "role": "CEO and Founder, SYNTASA",
            "url": "https://www.linkedin.com/in/jaymarwahasyntasa",
        },
        {
            "label": "CTO",
            "name": "Shawn Zargham",
            "role": "CTO and Co-founder, SYNTASA",
            "url": "https://www.linkedin.com/in/shawn-zargham-4062536",
        },
        {
            "label": "Data and AI leader",
            "name": "Charmee Patel",
            "role": "VP, Data and AI, SYNTASA",
            "url": "https://www.linkedin.com/in/charmee-patel-4a851011",
        },
    ],
    "Turing": [
        {
            "label": "Founder",
            "name": "Jonathan Siddharth",
            "role": "Founder and CEO, Turing",
            "url": "https://www.linkedin.com/in/jonsid",
        },
        {
            "label": "CTO",
            "name": "Vijay Krishnan",
            "role": "Founder and CTO, Turing",
            "url": "https://www.linkedin.com/in/vijay0",
        },
        {
            "label": "People leader",
            "name": "Taylor Bradley",
            "role": "SVP People and AI Transformation, Turing",
            "url": "https://www.linkedin.com/in/taylorbradley2",
        },
    ],
    "Simple": [
        {
            "label": "Founder / job contact",
            "name": "Zach Kamran",
            "role": "Founder and CTO, Simple AI",
            "url": "https://www.linkedin.com/in/zach-kamran",
        },
        {
            "label": "Founder",
            "name": "Catheryn Li",
            "role": "CEO, Simple AI",
            "url": "https://www.linkedin.com/in/catherynli",
        },
        {
            "label": "GTM contact",
            "name": "Thomas Senske",
            "role": "GTM, Simple AI",
            "url": "https://www.linkedin.com/in/thomassenske",
        },
    ],
}


TAILORING = {
    "Gleantap": {
        "skills": {
            "Languages": "Python, Typescript, Javascript, SQL, PHP familiarity, Java, Solidity, Cairo, HTML, CSS, TailwindCSS.",
            "Frameworks": "FastAPI, Django, Flask, Node.js, Express.js, NestJS, GraphQL, LangChain, LlamaIndex, Pydantic, SQLAlchemy, Pandas, NumPy, JEST.",
            "Tools": "Git, GitHub, Docker, Kubernetes, Postman, REST APIs, PostgreSQL, MySQL, MongoDB, Redis, Apache Kafka, cron jobs, webhooks, background workers, OpenAI, Claude, Gemini, Pinecone, Weaviate, Chroma, FAISS, Qdrant, pgvector, Prometheus, Grafana, Cursor, Claude Code.",
            "Platforms": "AWS, Azure, GCP, Linux, Web, customer-data platforms, CRM systems, marketing automation, messaging APIs.",
        },
        "onlydust": "Integrated Moonpay into a Trustless Work escrow PoC, initiated NFT selection contracts using ordinals in BSV Bitcoin wallet contracts, and contributed rate-limiting logic for Paystell auth and payment APIs, framing production reliability around customer records, webhook events, and transaction workflows.",
        "existing_project": "Rez",
        "existing_text": "An autonomous trading platform where users deploy personalized AI agents that reason over noisy market data, tool calls, and risk signals, powered by neuro-symbolic reasoning (Hurst Exponent, LLM, Kelly Criterion) for guarded position sizing, structured outputs, and embedded execution flows.",
        "new_project": {
            "title": "TapFlow: AI Agent Backend for CRM Automation (Python, FastAPI, RAG)",
            "body": "A backend platform for customer-engagement automation where CRM records, email threads, website content, and support conversations are cleaned into SQL and vector indexes, then routed through Python agents for intent classification, memory, function calling, and sales or retention workflow triggers. Built FastAPI services, webhook ingestion, queue-backed background jobs, prompt pipelines, pgvector retrieval, and observability checks for latency, cost, output quality, and fallback behavior so product teams could ship AI features over existing SaaS systems without breaking core customer workflows.",
            "tech": "Python, FastAPI, SQL, PostgreSQL, Redis, pgvector, OpenAI, Claude, LangChain, LlamaIndex, REST APIs, webhooks, Docker, AWS, Prometheus, Grafana. (Jan '25)",
        },
    },
    "Crossing Hurdles": {
        "skills": {
            "Languages": "Python, Typescript, Javascript, SQL, Java, Solidity, Cairo, HTML, CSS, TailwindCSS.",
            "Frameworks": "FastAPI, Django, Flask, Node.js, Express.js, NestJS, pytest, unittest, GraphQL, Pydantic, SQLAlchemy, Pandas, NumPy, JEST.",
            "Tools": "Git, GitHub, pull requests, diffs, cherry-picking, Docker, Dockerfiles, Postman, REST APIs, PostgreSQL, MySQL, MongoDB, Redis, Claude Code, Cursor, VSCode.",
            "Platforms": "Linux, Web, Windows, containerized development environments, open-source codebases, AI coding benchmark workflows.",
        },
        "onlydust": "Fixed compilation issues in starknet-id, authored mainnet-fork documentation for Scaffold-Stark, and contributed Paystell backend rate-limiting changes through pull-request workflows that required reading unfamiliar repositories, isolating file-level behavior, and validating changes against existing tests.",
        "existing_project": "Invox",
        "existing_text": "A blockchain-based reimbursement system where finance teams connect Gmail, invoices are parsed into deterministic validation steps, and policy checks are expressed as file-level workflows that can be tested, reviewed, and replayed before payment execution.",
        "new_project": {
            "title": "BenchHarbor: SWE Agent Benchmark Task Factory (Python, Docker)",
            "body": "A task-building workflow for AI coding benchmarks that converts real repository changes into precise instructions, reproduction steps, and Python verification scripts. Designed Dockerized sandboxes, pytest and unittest checks, Git diff analysis, fixture setup, and decomposition notes so independent sub-agents could validate bug fixes, migrations, and refactors with deterministic pass/fail signals across Django, Flask, FastAPI, and Node.js repositories.",
            "tech": "Python, Docker, Dockerfiles, Git, GitHub, pytest, unittest, FastAPI, Flask, Django, Node.js, JavaScript, Linux. (Mar '25)",
        },
    },
    "Syntasa": {
        "skills": {
            "Languages": "Python, Typescript, Javascript, SQL, Java, Scala familiarity, Solidity, Cairo, HTML, CSS, TailwindCSS.",
            "Frameworks": "FastAPI, Flask, Django, Node.js, Express.js, NestJS, LangChain, LangGraph, GraphQL, Pydantic, SQLAlchemy, Pandas, NumPy, JEST.",
            "Tools": "Git, GitHub, Docker, Kubernetes, REST APIs, PostgreSQL, MySQL, MongoDB, Redis, OpenAI, Gemini, embeddings, retrieval, data pipelines, Prometheus, Grafana, Cursor, Claude Code.",
            "Platforms": "AWS, GCP, Azure, Linux, Web, cloud-deployed AI applications, analytics and visualization workflows.",
        },
        "onlydust": "Integrated Moonpay into a Trustless Work escrow PoC and contributed Paystell backend rate-limiting logic, using structured data checks, API guardrails, and production debugging patterns that map cleanly to cloud-deployed AI workflow services.",
        "existing_project": "Rez",
        "existing_text": "An autonomous trading platform where users deploy personalized AI agents that combine APIs, embeddings-ready context, and risk rules over noisy market data, powered by neuro-symbolic reasoning for monitored decisions, latency-aware execution, and guardrailed outputs.",
        "new_project": {
            "title": "AgentMesh: Data-Connected Agentic Workflow Platform (Python, FastAPI)",
            "body": "A full-stack AI workflow layer that connects APIs, SQL databases, files, and event streams into agentic orchestration pipelines for business teams. Built Python and FastAPI services for data preparation, retrieval, prompt evaluation, tool calls, and lightweight pipelines, with dashboards for latency, cost, accuracy, and failure review so analytics and engineering teams could inspect how each AI output was produced.",
            "tech": "Python, FastAPI, Flask, SQL, PostgreSQL, LangChain, LangGraph, OpenAI, Gemini, REST APIs, Docker, AWS, GCP, Azure, Prometheus, Grafana. (May '25)",
        },
    },
    "Turing": {
        "skills": {
            "Languages": "Python, Typescript, Javascript, SQL, Java, Solidity, Cairo, HTML, CSS, TailwindCSS.",
            "Frameworks": "FastAPI, Django, Flask, Node.js, Express.js, NestJS, pytest, unittest, GraphQL, Pydantic, SQLAlchemy, Pandas, NumPy, JEST.",
            "Tools": "Git, GitHub, repository triage, Docker, Dockerfiles, test coverage review, Postman, REST APIs, PostgreSQL, MySQL, MongoDB, Redis, Claude Code, Cursor, VSCode.",
            "Platforms": "Linux, Web, Windows, open-source repositories, LLM evaluation workflows, AI-assisted software development.",
        },
        "onlydust": "Fixed compilation issues in starknet-id, implemented a Cairo verifier for ZeroXbridge, and authored Scaffold-Stark mainnet-fork documentation, repeatedly navigating unfamiliar OSS repositories, reproducing failures locally, and validating changes with deterministic review steps.",
        "existing_project": "Rez",
        "existing_text": "An autonomous trading platform where users deploy personalized AI agents against realistic software and market constraints, with tool outputs, risk rules, and execution traces reviewed for correctness before live actions.",
        "new_project": {
            "title": "RepoEval: Verifiable SWE Task Evaluation Pipeline (Python, Docker)",
            "body": "A repository-history evaluation pipeline for LLM coding tasks that turns public GitHub issues, commits, and failing tests into reproducible sandboxes. Built Docker setup scripts, Python validators, pytest checks, coverage notes, and task specs that define file paths, expected behavior, and edge cases, then used local runs to compare AI-generated patches against known fixes and reduce ambiguous benchmark signals.",
            "tech": "Python, Docker, Git, GitHub, pytest, unittest, FastAPI, Django, Flask, Node.js, Linux, Claude Code. (July '25)",
        },
    },
    "Simple": {
        "skills": {
            "Languages": "Python, Typescript, Javascript, SQL, Java, Solidity, Cairo, HTML, CSS, TailwindCSS.",
            "Frameworks": "FastAPI, Flask, Django, Node.js, Express.js, NestJS, React, GraphQL, Pydantic, SQLAlchemy, Pandas, NumPy, JEST.",
            "Tools": "Git, GitHub, Docker, Kubernetes, Postman, REST APIs, webhooks, PostgreSQL, MySQL, MongoDB, Redis, Salesforce-style CRM integrations, ERP workflows, playbooks, Claude Code, Cursor, VSCode.",
            "Platforms": "AWS, GCP, Azure, Linux, Web, customer-facing SaaS deployments, workflow automation platforms.",
        },
        "onlydust": "Integrated Moonpay into a Trustless Work escrow PoC and contributed Paystell backend rate-limiting logic, turning ambiguous partner-system behavior into clear API boundaries, retry rules, and customer-visible reliability fixes.",
        "existing_project": "Invox",
        "existing_text": "A reimbursement and payment workflow platform where finance operators connect Gmail, review exceptions, and use a configurable policy engine to turn messy customer requirements into approval paths, audit trails, and payment actions.",
        "new_project": {
            "title": "DeployOps: Customer Workflow Integration Console (TypeScript, Python)",
            "body": "A forward-deployed engineering console for mapping customer workflows into production integrations, with REST and webhook adapters, configurable data models, reusable playbooks, and health dashboards for each deployment. Built API extensions, Python automation jobs, TypeScript admin views, and customer-specific workflow templates that helped technical teams configure, extend, and debug SaaS deployments while feeding repeatable patterns back into the core product.",
            "tech": "TypeScript, Python, FastAPI, React, REST APIs, webhooks, PostgreSQL, Redis, Docker, AWS, CRM integrations, ERP workflows. (Aug '25)",
        },
    },
}


CONTACTS.update(
    {
        "Curately AI, Inc": [
            {
                "label": "Founder",
                "name": "Manish Karani",
                "role": "Founder and CEO, Curately AI",
                "url": "https://www.linkedin.com/in/manishkarani",
            },
            {
                "label": "CTO",
                "name": "Kartik Padmanabhan",
                "role": "Chief Technology Officer, Curately AI",
                "url": "https://www.linkedin.com/in/kartikpadmanabhan",
            },
            {
                "label": "Company",
                "name": "Curately AI, Inc",
                "role": "Company LinkedIn",
                "url": "https://www.linkedin.com/company/curatelyai",
            },
        ],
        "Oviguide": [
            {
                "label": "CTO",
                "name": "Gunveer Kalsi",
                "role": "Co-Founder and CTO, Oviguide",
                "url": "https://in.linkedin.com/in/gunveer-kalsi-17789a334",
            },
            {
                "label": "Engineering lead",
                "name": "Sriharsha Meduri",
                "role": "Head of Engineering, Oviguide",
                "url": "https://in.linkedin.com/in/sriharsha-meduri",
            },
            {
                "label": "Technical advisor",
                "name": "Kushagra Sharma",
                "role": "Technical Advisor, Oviguide",
                "url": "https://in.linkedin.com/in/kushagrasharma21",
            },
        ],
        "Radiansys Inc.": [
            {
                "label": "Founder",
                "name": "Neeraj Sharma",
                "role": "Founder and CEO, Radiansys Inc.",
                "url": "https://www.linkedin.com/in/neeraj-sharma-64037916",
            },
            {
                "label": "Recruiter",
                "name": "Abhishek Jha",
                "role": "Senior Talent Acquisition, Radiansys Inc.",
                "url": "https://in.linkedin.com/in/abhishek--jha1",
            },
            {
                "label": "Operations",
                "name": "Amit Vashist",
                "role": "Operations Head India, Radiansys Inc.",
                "url": "https://in.linkedin.com/in/amit-vashist-9ab91086",
            },
        ],
        "ACROSSTEK\u2122": [
            {
                "label": "TA lead",
                "name": "Ambar Dua",
                "role": "Talent Acquisition Lead, ACROSSTEK",
                "url": "https://in.linkedin.com/in/ambardua1",
            },
            {
                "label": "Recruiter",
                "name": "Isha Chauhan",
                "role": "US IT Recruiter, ACROSSTEK",
                "url": "https://in.linkedin.com/in/ishaachauhan",
            },
            {
                "label": "Company",
                "name": "ACROSSTEK",
                "role": "Company LinkedIn",
                "url": "https://www.linkedin.com/company/acrosstek",
            },
        ],
    }
)


TAILORING.update(
    {
        "Curately AI, Inc": {
            "skills": {
                "Languages": "Java, Python, TypeScript, JavaScript, SQL, Go familiarity, Solidity, Cairo, HTML, CSS, TailwindCSS.",
                "Frameworks": "Spring Boot, FastAPI, Django, Flask, Node.js, Express.js, NestJS, GraphQL, Pydantic, SQLAlchemy, Pandas, NumPy, JEST.",
                "Tools": "Git, GitHub, Docker, Kubernetes, REST APIs, Kafka, Redis, PostgreSQL, MySQL, MongoDB, CI/CD, observability, Prometheus, Grafana, Postman, Cursor, Claude Code.",
                "Platforms": "AWS, Linux, Web, B2B SaaS platforms, talent CRM systems, distributed backend services, event-driven systems.",
            },
            "onlydust": "Integrated Moonpay into a Trustless Work escrow PoC and contributed Paystell backend rate-limiting logic, keeping API boundaries, transaction reliability, and production debugging explicit across distributed payment and auth services.",
            "existing_project": "Invox",
            "existing_text": "A reimbursement and payment platform built around clean service boundaries, policy APIs, invoice data flows, and tamper-evident audit trails, with admin workflows designed for maintainability, compliance, and reliable downstream reporting.",
            "new_project": {
                "title": "TalentStream: Scalable Hiring Workflow Backend (Java, Spring Boot, AWS)",
                "body": "A B2B SaaS backend for high-volume hiring workflows, modeling candidate profiles, talent pools, recruiter actions, and engagement events as clean microservices with API-first boundaries. Designed Spring Boot services, Kafka event streams, Redis-backed task queues, PostgreSQL stores, integration adapters, and observability dashboards so hiring teams could process real-world data flows with predictable latency, maintainable code, and production-ready failure handling.",
                "tech": "Java, Spring Boot, Python, REST APIs, Kafka, Redis, PostgreSQL, Docker, Kubernetes, AWS, Prometheus, Grafana. (Feb '25)",
            },
        },
        "Oviguide": {
            "skills": {
                "Languages": "Python, TypeScript, JavaScript, SQL, Java, Solidity, Cairo, HTML, CSS, TailwindCSS.",
                "Frameworks": "FastAPI, Django, Flask, Node.js, Express.js, NestJS, React, GraphQL, Pydantic, SQLAlchemy, Pandas, NumPy, JEST.",
                "Tools": "Git, GitHub, code reviews, REST APIs, PostgreSQL, MySQL, MongoDB, Redis, Docker, Postman, dashboards, Cursor, Claude Code.",
                "Platforms": "AWS, Linux, Web, remote startup teams, AI-powered applications, student data and admissions workflows.",
            },
            "onlydust": "Authored documentation on mainnet-fork development for Scaffold-Stark and built a faucet frontend for Hyle AMM, combining clear implementation notes, code review habits, and fast product iteration for developer-facing users.",
            "existing_project": "Invox",
            "existing_text": "A dashboard-driven workflow platform where users connect messy source data, review extracted records, and rely on configurable policy rules to make high-stakes reimbursement decisions with traceable evidence.",
            "new_project": {
                "title": "CounselRank: Admissions Prediction API and Student Guidance Dashboard (Python, FastAPI)",
                "body": "An AI-powered admissions workflow that turns cutoff history, college metadata, rank inputs, and counseling constraints into personalized college recommendations. Built FastAPI endpoints, SQL models, data-cleaning jobs, admin dashboards, and prediction explainers so students could compare JoSAA, CSAB, VITEEE, and state-level options with clear tradeoffs instead of scattered spreadsheets and outdated lists.",
                "tech": "Python, FastAPI, Django, SQL, PostgreSQL, Pandas, NumPy, React, TypeScript, REST APIs, Docker. (Apr '25)",
            },
        },
        "Radiansys Inc.": {
            "skills": {
                "Languages": "Python, SQL, TypeScript, JavaScript, Java, PySpark familiarity, Solidity, Cairo, HTML, CSS, TailwindCSS.",
                "Frameworks": "FastAPI, Django, Flask, Node.js, Express.js, NestJS, GraphQL, Pydantic, SQLAlchemy, Pandas, NumPy, JEST.",
                "Tools": "Git, GitHub, Docker, REST APIs, PostgreSQL, MySQL, MongoDB, Redis, data pipelines, Databricks, Azure Data Factory, debugging, data analysis, Cursor, Claude Code.",
                "Platforms": "Azure, AWS, GCP, Linux, Web, distributed data processing, MLOps workflows, cloud data platforms.",
            },
            "onlydust": "Integrated Moonpay into a Trustless Work escrow PoC and contributed Paystell backend rate-limiting logic, using structured logs, SQL-backed checks, and failure-path debugging to keep data-processing and API workflows reliable.",
            "existing_project": "Rez",
            "existing_text": "An AI-powered trading platform where model outputs, API responses, and historical signals are transformed into risk-aware decisions, with traceable calculations and monitored execution paths for noisy real-world data.",
            "new_project": {
                "title": "PipeWatch: MLOps Data Pipeline Debugging Console (Python, SQL, Azure)",
                "body": "A pipeline support layer for ML workflows that profiles SQL datasets, validates schema drift, tracks freshness, and surfaces failures across transformation jobs before model outputs are consumed downstream. Built Python analysis scripts, SQL checks, Databricks-style notebook workflows, Azure Data Factory style orchestration maps, and dashboards for debugging distributed data processing issues with clear root-cause notes.",
                "tech": "Python, SQL, PySpark, Pandas, NumPy, Databricks, Azure Data Factory, PostgreSQL, Docker, REST APIs. (May '25)",
            },
        },
        "ACROSSTEK\u2122": {
            "skills": {
                "Languages": "Python, TypeScript, JavaScript, SQL, Java, Solidity, Cairo, HTML, CSS, TailwindCSS.",
                "Frameworks": "FastAPI, Django, Flask, Node.js, Express.js, NestJS, React, TensorFlow familiarity, PyTorch familiarity, OpenCV familiarity, GraphQL, Pydantic, Pandas, NumPy, JEST.",
                "Tools": "Git, GitHub, Docker, REST APIs, PostgreSQL, MySQL, MongoDB, Redis, model training workflows, dataset labeling, evaluation metrics, MLOps, Postman, Cursor, Claude Code.",
                "Platforms": "AWS, Linux, Web, remote AI teams, computer vision deployment workflows, scalable model-serving environments.",
            },
            "onlydust": "Built a faucet frontend for Hyle AMM and contributed Paystell backend reliability work, pairing frontend iteration with backend API checks, logs, and failure handling that transfer to model-serving and product-facing AI workflows.",
            "existing_project": "Rez",
            "existing_text": "An AI-driven system where noisy signals are normalized, evaluated, and converted into guarded decisions, with monitoring around model behavior, risk thresholds, and execution quality before user-facing actions.",
            "new_project": {
                "title": "VisionOps: Computer Vision Training and Evaluation Workspace (Python, Docker)",
                "body": "A computer-vision workflow for preparing image datasets, tracking training runs, and comparing object detection, OCR, classification, and segmentation outputs against business-facing quality metrics. Built dataset ingestion scripts, augmentation notes, evaluation dashboards, Dockerized training environments, and lightweight FastAPI services to expose model results for product review and deployment readiness checks.",
                "tech": "Python, OpenCV, PyTorch, TensorFlow, FastAPI, Docker, SQL, PostgreSQL, AWS, Pandas, NumPy, REST APIs. (July '25)",
            },
        },
        "Turing": {
            "skills": {
                "Languages": "Rust, Python, TypeScript, JavaScript, SQL, Java, Solidity, Cairo, HTML, CSS, TailwindCSS.",
                "Frameworks": "FastAPI, Django, Flask, Node.js, Express.js, NestJS, pytest, unittest, GraphQL, Pydantic, SQLAlchemy, Pandas, NumPy, JEST.",
                "Tools": "Git, GitHub, repository triage, Docker, Dockerfiles, test coverage review, Postman, REST APIs, PostgreSQL, MySQL, MongoDB, Redis, Claude Code, Cursor, VSCode.",
                "Platforms": "Linux, Web, Windows, open-source repositories, LLM evaluation workflows, AI-assisted software development, human-in-the-loop benchmark pipelines.",
            },
            "onlydust": "Fixed compilation issues in starknet-id, implemented a Cairo verifier for ZeroXbridge, and authored Scaffold-Stark mainnet-fork documentation, repeatedly navigating unfamiliar OSS repositories, reproducing failures locally, and validating changes with deterministic review steps.",
            "existing_project": "Rez",
            "existing_text": "An autonomous trading platform where AI agents work against realistic software and market constraints, with tool outputs, risk rules, and execution traces reviewed for correctness before live actions.",
            "new_project": {
                "title": "RepoEval: Verifiable SWE Task Evaluation Pipeline (Python, Rust, Docker)",
                "body": "A repository-history evaluation pipeline for LLM coding tasks that turns public GitHub issues, commits, and failing tests into reproducible sandboxes across Python, Rust, and JavaScript projects. Built Docker setup scripts, Python validators, pytest checks, coverage notes, and task specs that define file paths, expected behavior, and edge cases, then used local runs to compare AI-generated patches against known fixes and reduce ambiguous benchmark signals.",
                "tech": "Python, Rust, Docker, Git, GitHub, pytest, unittest, FastAPI, Django, Flask, Node.js, Linux, Claude Code. (Aug '25)",
            },
        },
    }
)


FREELANCE_BULLETS = {
    "Curately AI, Inc": [
        "<b>Backend Microservices, APIs and System Design:</b> Built and shipped 20+ production backend services and REST plus GraphQL APIs end to end using Python (FastAPI, Django), Node.js (NestJS, Express.js), and Java/Spring-style service patterns, including microservice boundaries, integration flows, and workflow orchestration for platforms serving 50K to 300K+ monthly active users.",
        "<b>Distributed Systems, Kafka and Data Flows:</b> Designed event-driven backend flows with PostgreSQL, Redis, Kafka-style queues, and API integrations, keeping service contracts maintainable, performant, and observable across B2B SaaS workflows where candidate, account, and activity data changed frequently.",
        "<b>Production Quality, DevOps and Ownership:</b> Owned Docker builds, CI/CD pipelines, code reviews, debugging, and release hygiene, partnered with product and engineering teams to turn ambiguous backend requirements into reliable services, and used Cursor and Claude Code to accelerate implementation without skipping tests or review.",
    ],
    "Oviguide": [
        "<b>Startup Backend and Product APIs:</b> Built and shipped 20+ production backend services and REST plus GraphQL APIs end to end using Python (FastAPI, Django) and Node.js (NestJS, Express.js), including student-facing dashboards, admin workflows, and policy-engine-driven recommendations for platforms serving 50K to 300K+ monthly active users.",
        "<b>Data Cleaning, Dashboards and Decision Workflows:</b> Built ETL and ingestion pipelines into PostgreSQL and analytical stores, added completeness, freshness, and schema-drift checks, and exposed dashboards that helped non-technical users compare records, review edge cases, and make high-stakes workflow decisions.",
        "<b>Remote Engineering, Code Reviews and Fast Iteration:</b> Worked independently across remote teams with GitHub code reviews, Docker-based local setup, Postman API checks, and tight product feedback loops, translating rough requirements into clean, maintainable, testable code for early-stage startup delivery.",
    ],
    "Radiansys Inc.": [
        "<b>Data-Heavy Backend Services and APIs:</b> Built and shipped 20+ production backend services and REST plus GraphQL APIs end to end using Python (FastAPI, Django) and Node.js (NestJS, Express.js), including SQL-heavy workflows, ingestion endpoints, and data validation layers for platforms serving 50K to 300K+ monthly active users.",
        "<b>SQL, Pipeline Debugging and ML Data Support:</b> Built ETL and ingestion pipelines into PostgreSQL, Redshift, and Snowflake with automated data-quality checks for completeness, freshness, and schema drift, then used Python, Pandas, and SQL analysis to debug pipeline failures before downstream reports or model outputs consumed bad data.",
        "<b>Cloud Delivery and Operational Reliability:</b> Deployed services on AWS and worked with cloud-style orchestration, Docker builds, CI/CD, logs, and stakeholder-facing reports, keeping distributed data workflows reproducible, observable, and easy to hand off across engineering and analytics teams.",
    ],
    "ACROSSTEK\u2122": [
        "<b>AI Product Backends and Model-Serving APIs:</b> Built and shipped 20+ production backend services and REST plus GraphQL APIs end to end using Python (FastAPI, Django) and Node.js (NestJS, Express.js), including data ingestion, evaluation dashboards, and model-result review flows for platforms serving 50K to 300K+ monthly active users.",
        "<b>Dataset Pipelines, Evaluation and Debugging:</b> Built ETL and ingestion pipelines into PostgreSQL and analytical stores with automated checks for completeness, freshness, and schema drift, then used Python, Pandas, and SQL debugging patterns to surface bad records, edge cases, and quality issues before production use.",
        "<b>Docker, MLOps-Style Delivery and Cross-Functional Work:</b> Owned Docker builds, CI/CD pipelines, code reviews, API tests, and product handoffs, partnering with engineers and product teams to turn AI workflow requirements into maintainable services, dashboards, and deployment-ready review loops.",
    ],
    "Turing": [
        "<b>Repository-Focused Backend Engineering:</b> Built and shipped 20+ production backend services and REST plus GraphQL APIs end to end using Python (FastAPI, Django) and Node.js (NestJS, Express.js), while repeatedly navigating unfamiliar codebases, isolating file-level behavior, and validating changes through tests and code review.",
        "<b>Dockerized Testing, Git Workflows and Verification:</b> Owned Docker builds, local reproduction steps, GitHub pull-request workflows, diffs, and CI/CD checks, writing deterministic validation paths for bug fixes, migrations, and refactors so changes could be reviewed with clear pass/fail evidence.",
        "<b>AI-Assisted Development and Benchmark-Style QA:</b> Used Cursor and Claude Code as first-class engineering tools to inspect large repositories, generate focused test cases, evaluate patch quality, and compress backlog throughput while keeping implementation constraints and expected behavior explicit.",
    ],
}


ROOT_RESUME_TAILORING = {
    "Curately AI, Inc": {
        "skills": {
            "Languages": "Java, Python, SQL, TypeScript, Go, Rust, C, Solidity, Cairo.",
            "Frameworks": "Spring Boot, FastAPI, Django, Flask, Node.js, Express.js, NestJS, GraphQL, Pydantic, JEST.",
            "Tools": "Git, GitHub, Docker, Kubernetes, Postman, REST, PostgreSQL, MySQL, MongoDB, Redis, Apache Kafka, Prometheus, Grafana, Cursor, Claude Code, VSCode, Jenkins, CI/CD.",
            "Platforms": "AWS (Lambda, API Gateway, EKS, ECS, RDS, DynamoDB, VPC, S3, CloudFront, EC2), Linux, Web, B2B SaaS, distributed backend systems.",
        },
        "new_project": {
            "title": "TalentStream - Hiring Workflow Backend (Java, Spring Boot)",
            "body": "Built a B2B hiring workflow backend for candidate profiles, recruiter actions, integrations, and event streams. Designed Spring Boot-style services, Kafka flows, Redis queues, PostgreSQL models, and observability views for production-scale recruitment data.",
            "tech": "Java, Spring Boot, Python, REST APIs, Kafka, Redis, PostgreSQL, Docker, Kubernetes, AWS. (Feb '25)",
        },
    },
    "Oviguide": {
        "skills": {
            "Languages": "Python, TypeScript, JavaScript, SQL, Java, C, Solidity, Go, Cairo.",
            "Frameworks": "FastAPI, Django, Flask, Node.js, Express.js, NestJS, React, GraphQL, Pydantic, NumPy, JEST.",
            "Tools": "Git, GitHub, Docker, Kubernetes, Confluence, Postman, REST, PostgreSQL, MySQL, MongoDB, Celery, Redis, Apache Kafka, dashboards, Cursor, Claude Code, VSCode, code reviews.",
            "Platforms": "AWS (Lambda, API Gateway, ECS, RDS, DynamoDB, S3), Linux, Web, remote startup teams, AI-powered student admission workflows.",
        },
        "new_project": {
            "title": "CounselRank - Admissions Prediction API (Python, FastAPI)",
            "body": "Built an admissions guidance API that turns cutoff history, rank inputs, college data, and counseling constraints into explainable recommendations. Added FastAPI endpoints, SQL models, dashboards, and data-cleaning jobs for JoSAA, CSAB, VITEEE, and state-level workflows.",
            "tech": "Python, FastAPI, Django, SQL, PostgreSQL, Pandas, NumPy, React, TypeScript, Docker. (Apr '25)",
        },
    },
    "Radiansys Inc.": {
        "skills": {
            "Languages": "Python, SQL, TypeScript, JavaScript, Java, C, Rust, Go, Cairo.",
            "Frameworks": "FastAPI, Django, Flask, Node.js, Express.js, NestJS, GraphQL, Pydantic, NumPy, Airflow, JEST.",
            "Tools": "Git, GitHub, Docker, Kubernetes, Confluence, Postman, REST, PostgreSQL, MySQL, MongoDB, Azure Data Factory, Redis, Databricks, Prometheus, Grafana, Cursor, Claude Code, VSCode.",
            "Platforms": "Azure, AWS (Lambda, API Gateway, ECS, RDS, S3), Linux, Web, distributed data processing, MLOps workflows.",
        },
        "new_project": {
            "title": "PipeWatch - MLOps Pipeline Debugging Console (Python, SQL)",
            "body": "Built a data-pipeline support console for SQL profiling, schema drift checks, freshness checks, and ML-output debugging. Modeled ADF-style orchestration maps, Databricks notebook flows, and root-cause dashboards for distributed data failures.",
            "tech": "Python, SQL, PySpark, Pandas, NumPy, Databricks, Azure Data Factory, PostgreSQL, Docker. (May '25)",
        },
    },
    "ACROSSTEK\u2122": {
        "skills": {
            "Languages": "Python, TypeScript, JavaScript, SQL, Java, C, Rust, Go, Cairo.",
            "Frameworks": "FastAPI, Django, Flask, Node.js, Express.js, NestJS, React, PyTorch, TensorFlow, OpenCV, JEST.",
            "Tools": "Git, GitHub, Docker, Kubernetes, Confluence, Postman, REST, PostgreSQL, MySQL, MongoDB, dataset labeling, Redis, model evaluation, Prometheus, Grafana, Cursor, Claude Code, VSCode.",
            "Platforms": "AWS (Lambda, API Gateway, ECS, EKS, RDS, S3, EC2), Linux, Web, computer vision training workflows, MLOps environments.",
        },
        "new_project": {
            "title": "VisionOps - Computer Vision Training Workspace (Python, Docker)",
            "body": "Built a computer-vision workflow for image ingestion, labeling review, training run tracking, and model-result comparison. Added Dockerized training setup, FastAPI review endpoints, and dashboards for detection, OCR, classification, and segmentation quality.",
            "tech": "Python, OpenCV, PyTorch, TensorFlow, FastAPI, Docker, SQL, PostgreSQL, AWS. (July '25)",
        },
    },
    "Turing": {
        "skills": {
            "Languages": "Rust, Python, TypeScript, JavaScript, SQL, C, Go, Solidity, Cairo.",
            "Frameworks": "FastAPI, Django, Flask, Node.js, Express.js, NestJS, GraphQL, Pydantic, NumPy, pytest, JEST.",
            "Tools": "Git, GitHub, Docker, Kubernetes, Confluence, Postman, REST, PostgreSQL, MySQL, MongoDB, pytest, Redis, test coverage, Prometheus, Grafana, Cursor, Claude Code, VSCode.",
            "Platforms": "Linux, Web, Windows, open-source repositories, LLM evaluation workflows, human-in-the-loop SWE benchmark pipelines.",
        },
        "new_project": {
            "title": "RepoEval - Verifiable SWE Task Pipeline (Python, Rust, Docker)",
            "body": "Built a repository-history evaluation workflow that turns GitHub issues, commits, and failing tests into reproducible coding tasks. Added Docker sandboxes, Python validators, pytest checks, and task specs for Python, Rust, and JavaScript repositories.",
            "tech": "Python, Rust, Docker, Git, GitHub, pytest, FastAPI, Django, Flask, Node.js, Linux. (Aug '25)",
        },
    },
}

TAILORING.update(ROOT_RESUME_TAILORING)


def validate_tools_count() -> None:
    for company, config in ROOT_RESUME_TAILORING.items():
        tools = config["skills"]["Tools"].rstrip(".")
        count = len([item.strip() for item in tools.split(",") if item.strip()])
        if count != 18:
            raise RuntimeError(f"{company} has {count} tools, expected 18")


def pick_jobs() -> list[dict]:
    jobs = json.loads(JOBS_PATH.read_text(encoding="utf-8"))
    selected = []
    seen = set()
    for job in sorted(jobs, key=lambda item: item.get("fit", {}).get("score", 0), reverse=True):
        company = job.get("company")
        if not job.get("easy_apply") or company in seen or company not in TAILORING:
            continue
        seen.add(company)
        selected.append(job)
        if len(selected) == 5:
            return selected
    raise RuntimeError(f"Expected 5 matching jobs, found {len(selected)}")


def set_html(node, fragment: str) -> None:
    node.clear()
    frag = BeautifulSoup(fragment, "html.parser")
    for child in list(frag.contents):
        node.append(child)


def set_skill(soup: BeautifulSoup, label: str, value: str) -> None:
    for line in soup.select(".skills-line"):
        label_node = line.select_one(".skills-label")
        if label_node and label_node.get_text(strip=True).rstrip(":") == label:
            line.clear()
            span = soup.new_tag("span", attrs={"class": "skills-label"})
            span.string = f"{label}:"
            line.append(span)
            line.append(NavigableString(f" {value}"))
            return
    raise RuntimeError(f"Missing skills line: {label}")


def replace_onlydust_bullet(soup: BeautifulSoup, text: str) -> None:
    for entry in soup.select(".entry"):
        heading = entry.select_one(".left-bold")
        if heading and "OnlyDust" in heading.get_text():
            bullets = entry.select("li")
            set_html(bullets[2], f"<b>Web3 Infra and Payments:</b> {html.escape(text)}")
            return
    raise RuntimeError("OnlyDust entry not found")


def update_freelance_bullets(soup: BeautifulSoup, company: str) -> None:
    bullets_text = FREELANCE_BULLETS.get(company)
    if not bullets_text:
        return
    for entry in soup.select(".entry"):
        heading = entry.select_one(".left-bold")
        if heading and heading.get_text(strip=True) == "Freelance":
            bullets = entry.select("li")
            for bullet, text in zip(bullets[:3], bullets_text):
                set_html(bullet, text)
            return
    raise RuntimeError("Freelance entry not found")


def update_existing_project(soup: BeautifulSoup, project_name: str, body: str) -> None:
    for title in soup.select(".project-title"):
        if project_name.casefold() in title.get_text(" ", strip=True).casefold():
            parent = title.parent
            link = ""
            existing_link = parent.find("a")
            if existing_link and existing_link.get("href"):
                link = f' <a href="{html.escape(existing_link["href"])}">Link</a>'
            heading = title.get_text(" ", strip=True).split(":")[0]
            set_html(parent, f'<span class="project-title">{html.escape(heading)}:</span> {html.escape(body)}{link}')
            return
    raise RuntimeError(f"Project not found: {project_name}")


def update_new_project(soup: BeautifulSoup, project: dict[str, str]) -> None:
    projects = []
    for title in soup.select(".project-title"):
        projects.append(title.find_parent("div", class_="entry"))
    target = projects[-1]
    title_line = target.select_one(".project-title").parent
    tech_line = target.select_one(".project-tech")
    set_html(
        title_line,
        f'<span class="project-title">{html.escape(project["title"])}:</span> {html.escape(project["body"])}',
    )
    set_html(tech_line, f'<b>Tech:</b> {html.escape(project["tech"])}')


def sanitize_resume(text: str) -> str:
    return (
        text.replace("\u2013", "-")
        .replace("\u2014", "-")
        .replace("Typescript", "TypeScript")
        .replace("Javascript", "JavaScript")
    )


def tailor_resume(job: dict) -> tuple[Path, Path]:
    company = job["company"]
    config = TAILORING[company]
    soup = BeautifulSoup(BASE_RESUME.read_text(encoding="utf-8"), "html.parser")
    soup.title.string = f"Suhas Ghosal Resume - {company} - {job['title']}"
    for label, value in config["skills"].items():
        set_skill(soup, label, value)
    update_freelance_bullets(soup, company)
    update_new_project(soup, config["new_project"])

    slug = re.sub(r"[^A-Za-z0-9]+", "_", f"{company}_{job['title']}").strip("_")
    html_path = OUT_DIR / "resumes" / f"Suhas_Ghosal_{slug}.html"
    pdf_path = OUT_DIR / "resumes" / f"Suhas_Ghosal_{slug}.pdf"
    html_path.parent.mkdir(parents=True, exist_ok=True)
    html_path.write_text(sanitize_resume(str(soup)), encoding="utf-8")
    subprocess.run(
        [
            "google-chrome",
            "--headless",
            "--disable-gpu",
            "--no-sandbox",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            str(html_path),
        ],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    return html_path, pdf_path


def render_dashboard(records: list[dict]) -> str:
    rows = []
    row_data = []
    for idx, record in enumerate(records, 1):
        job = record["job"]
        fit = job.get("fit", {})
        job_id = str(job.get("job_id", idx))
        resume_url = record.get("resume_url")
        pdf_href = resume_url or Path(record["pdf_path"]).relative_to(OUT_DIR).as_posix()
        html_href = Path(record["html_path"]).relative_to(OUT_DIR).as_posix()
        pdf_label = "Hosted tailored PDF" if resume_url else "Tailored PDF"
        contact_links = "<br>".join(
            f'{html.escape(c["label"])}: <a href="{html.escape(c["url"])}" target="_blank" rel="noopener noreferrer">{html.escape(c["name"])}</a> <span>{html.escape(c["role"])}</span>'
            for c in record["contacts"]
        )
        row_data.append(
            {
                "id": job_id,
                "idx": idx,
                "jobUrl": job.get("source_url") or job.get("url", ""),
                "title": job.get("title", ""),
                "company": job.get("company", ""),
                "location": job.get("location", ""),
                "score": fit.get("score", ""),
                "verdict": fit.get("verdict", ""),
                "pdfHref": pdf_href,
                "pdfLabel": pdf_label,
                "htmlHref": html_href,
                "contacts": record["contacts"],
                "hits": ", ".join(fit.get("boost_hits", [])),
            }
        )
        rows.append(
            f"""
            <tr data-job-id="{html.escape(job_id)}">
              <td>{idx}</td>
              <td><a href="{html.escape(job.get("source_url") or job.get("url", ""))}" target="_blank" rel="noopener noreferrer">{html.escape(job.get("title", ""))}</a><br><strong>{html.escape(job.get("company", ""))}</strong></td>
              <td>{html.escape(job.get("location", "")).replace(chr(10), "<br>")}</td>
              <td>{html.escape(str(fit.get("score", "")))}<br>{html.escape(str(fit.get("verdict", "")))}</td>
              <td><a href="{html.escape(pdf_href)}" target="_blank" rel="noopener noreferrer">{html.escape(pdf_label)}</a><br><a href="{html.escape(html_href)}" target="_blank" rel="noopener noreferrer">Tailored HTML</a></td>
              <td>{contact_links}</td>
              <td>{html.escape(", ".join(fit.get("boost_hits", [])))}</td>
              <td class="actions"><button type="button" class="tick-btn" data-action="tick">Tick</button><button type="button" class="delete-btn" data-action="delete">Delete</button></td>
            </tr>
            """
        )
    rows_json = json.dumps(row_data, ensure_ascii=False)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>LinkedIn Easy Apply Pack - 5 Jobs</title>
  <style>
    body {{ font-family: Inter, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; margin: 28px; color: #17202a; background: #f8fafc; }}
    h1 {{ margin: 0 0 4px; font-size: 28px; }}
    p {{ margin: 0 0 18px; color: #475569; }}
    table {{ width: 100%; border-collapse: collapse; background: #fff; font-size: 13px; }}
    th, td {{ border: 1px solid #d7dde5; padding: 10px; vertical-align: top; }}
    th {{ background: #eef2f7; text-align: left; }}
    a {{ color: #0a66c2; font-weight: 600; }}
    span {{ color: #64748b; }}
    strong {{ color: #0f172a; }}
    .nav {{ display: flex; gap: 10px; margin: 0 0 18px; }}
    .nav a {{ background: #e2e8f0; color: #0f172a; border-radius: 6px; padding: 7px 10px; text-decoration: none; }}
    .actions {{ white-space: nowrap; }}
    button {{ border: 1px solid #cbd5e1; border-radius: 6px; padding: 6px 8px; margin: 0 4px 4px 0; cursor: pointer; background: #fff; font-weight: 700; }}
    .tick-btn {{ color: #166534; border-color: #86efac; }}
    .delete-btn {{ color: #991b1b; border-color: #fecaca; }}
    tr.done {{ background: #dcfce7; }}
  </style>
</head>
<body>
  <h1>LinkedIn Easy Apply Pack - 5 Jobs</h1>
  <p>Generated {html.escape(time.strftime("%Y-%m-%d %H:%M:%S %Z", time.localtime()))}. Applications are intentionally manual from this page.</p>
  <div class="nav"><a href="index.html">Active</a><a href="removed.html">Removed</a></div>
  <table>
    <thead>
      <tr>
        <th>#</th>
        <th>Job</th>
        <th>Location</th>
        <th>Fit</th>
        <th>Tailored Resume</th>
        <th>People Links</th>
        <th>JD Hits</th>
        <th>Actions</th>
      </tr>
    </thead>
    <tbody>{''.join(rows)}</tbody>
  </table>
  <script>
    const STORAGE_KEY = "clankedin-application-pack-state";
    const ROWS = {rows_json};
    function loadState() {{
      try {{ return JSON.parse(localStorage.getItem(STORAGE_KEY)) || {{ removed: [], done: [] }}; }}
      catch (error) {{ return {{ removed: [], done: [] }}; }}
    }}
    function saveState(state) {{
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    }}
    function applyState() {{
      const state = loadState();
      document.querySelectorAll("tbody tr[data-job-id]").forEach((row) => {{
        const id = row.dataset.jobId;
        row.hidden = state.removed.includes(id);
        row.classList.toggle("done", state.done.includes(id));
      }});
    }}
    document.addEventListener("click", (event) => {{
      const button = event.target.closest("button[data-action]");
      if (!button) return;
      const row = button.closest("tr[data-job-id]");
      if (!row) return;
      const id = row.dataset.jobId;
      const state = loadState();
      if (button.dataset.action === "tick") {{
        if (state.done.includes(id)) state.done = state.done.filter((item) => item !== id);
        else state.done.push(id);
      }}
      if (button.dataset.action === "delete") {{
        if (!state.removed.includes(id)) state.removed.push(id);
        state.done = state.done.filter((item) => item !== id);
      }}
      saveState(state);
      applyState();
    }});
    applyState();
  </script>
</body>
</html>
"""


def render_removed_page(records: list[dict]) -> str:
    row_data = []
    for idx, record in enumerate(records, 1):
        job = record["job"]
        fit = job.get("fit", {})
        resume_url = record.get("resume_url")
        pdf_href = resume_url or Path(record["pdf_path"]).relative_to(OUT_DIR).as_posix()
        html_href = Path(record["html_path"]).relative_to(OUT_DIR).as_posix()
        row_data.append(
            {
                "id": str(job.get("job_id", idx)),
                "idx": idx,
                "jobUrl": job.get("source_url") or job.get("url", ""),
                "title": job.get("title", ""),
                "company": job.get("company", ""),
                "location": job.get("location", ""),
                "score": fit.get("score", ""),
                "verdict": fit.get("verdict", ""),
                "pdfHref": pdf_href,
                "htmlHref": html_href,
            }
        )
    rows_json = json.dumps(row_data, ensure_ascii=False)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Removed Jobs</title>
  <style>
    body {{ font-family: Inter, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; margin: 28px; color: #17202a; background: #f8fafc; }}
    h1 {{ margin: 0 0 4px; font-size: 28px; }}
    p {{ margin: 0 0 18px; color: #475569; }}
    table {{ width: 100%; border-collapse: collapse; background: #fff; font-size: 13px; }}
    th, td {{ border: 1px solid #d7dde5; padding: 10px; vertical-align: top; }}
    th {{ background: #eef2f7; text-align: left; }}
    a {{ color: #0a66c2; font-weight: 600; }}
    strong {{ color: #0f172a; }}
    .nav {{ display: flex; gap: 10px; margin: 0 0 18px; }}
    .nav a {{ background: #e2e8f0; color: #0f172a; border-radius: 6px; padding: 7px 10px; text-decoration: none; }}
    button {{ border: 1px solid #cbd5e1; border-radius: 6px; padding: 6px 8px; cursor: pointer; background: #fff; font-weight: 700; color: #166534; }}
    .empty {{ background: #fff; border: 1px solid #d7dde5; padding: 18px; }}
  </style>
</head>
<body>
  <h1>Removed Jobs</h1>
  <p>Rows deleted from the active page appear here. Restore moves them back to the active list.</p>
  <div class="nav"><a href="index.html">Active</a><a href="removed.html">Removed</a></div>
  <div id="empty" class="empty" hidden>No removed jobs.</div>
  <table id="removed-table" hidden>
    <thead><tr><th>#</th><th>Job</th><th>Location</th><th>Fit</th><th>Resume</th><th>Action</th></tr></thead>
    <tbody></tbody>
  </table>
  <script>
    const STORAGE_KEY = "clankedin-application-pack-state";
    const ROWS = {rows_json};
    function loadState() {{
      try {{ return JSON.parse(localStorage.getItem(STORAGE_KEY)) || {{ removed: [], done: [] }}; }}
      catch (error) {{ return {{ removed: [], done: [] }}; }}
    }}
    function saveState(state) {{
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    }}
    function esc(value) {{
      return String(value ?? "").replace(/[&<>"']/g, (char) => ({{ "&": "&amp;", "<": "&lt;", ">": "&gt;", "\\"": "&quot;", "'": "&#39;" }}[char]));
    }}
    function render() {{
      const state = loadState();
      const removed = ROWS.filter((row) => state.removed.includes(row.id));
      const tbody = document.querySelector("tbody");
      tbody.innerHTML = removed.map((row) => `
        <tr data-job-id="${{esc(row.id)}}">
          <td>${{esc(row.idx)}}</td>
          <td><a href="${{esc(row.jobUrl)}}" target="_blank" rel="noopener noreferrer">${{esc(row.title)}}</a><br><strong>${{esc(row.company)}}</strong></td>
          <td>${{esc(row.location).replace(/\\n/g, "<br>")}}</td>
          <td>${{esc(row.score)}}<br>${{esc(row.verdict)}}</td>
          <td><a href="${{esc(row.pdfHref)}}" target="_blank" rel="noopener noreferrer">Tailored PDF</a><br><a href="${{esc(row.htmlHref)}}" target="_blank" rel="noopener noreferrer">Tailored HTML</a></td>
          <td><button type="button" data-action="restore">Restore</button></td>
        </tr>
      `).join("");
      document.getElementById("removed-table").hidden = removed.length === 0;
      document.getElementById("empty").hidden = removed.length !== 0;
    }}
    document.addEventListener("click", (event) => {{
      const button = event.target.closest("button[data-action='restore']");
      if (!button) return;
      const row = button.closest("tr[data-job-id]");
      const state = loadState();
      state.removed = state.removed.filter((item) => item !== row.dataset.jobId);
      saveState(state);
      render();
    }});
    render();
  </script>
</body>
</html>
"""


def main() -> None:
    validate_tools_count()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    uploads = {}
    if UPLOADS_PATH.exists():
        uploads = json.loads(UPLOADS_PATH.read_text(encoding="utf-8"))

    records = []
    for job in pick_jobs():
        html_path, pdf_path = tailor_resume(job)
        pdf_key = pdf_path.name
        records.append(
            {
                "job": job,
                "html_path": str(html_path),
                "pdf_path": str(pdf_path),
                "resume_url": uploads.get(pdf_key, ""),
                "contacts": CONTACTS[job["company"]],
            }
        )

    (OUT_DIR / "manifest.json").write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT_DIR / "index.html").write_text(render_dashboard(records), encoding="utf-8")
    (OUT_DIR / "removed.html").write_text(render_removed_page(records), encoding="utf-8")
    print(f"Wrote {OUT_DIR / 'index.html'}")


if __name__ == "__main__":
    main()
