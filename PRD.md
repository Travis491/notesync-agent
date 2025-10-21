# Product Requirements Document: Note Aggregation & Summarization Agent

## Overview

**Product Name:** NoteSync Agent  
**Version:** 1.0  
**Owner:** Product Team  
**Date:** October 15, 2025

## Problem Statement

Knowledge workers receive information across fragmented channels—Slack messages, meeting notes (Gemini), and emails. Critical action items and insights get lost in noise, requiring manual consolidation that's time-consuming and error-prone.

## Solution

A multi-agent AI system that automatically discovers, extracts, summarizes, and consolidates notes from multiple sources into a centralized Google Sheet, providing a single source of truth for team knowledge.

## Target Users

- Product managers tracking action items across channels
- Executives needing daily briefings from multiple communication streams
- Team leads consolidating feedback and decisions
- Individual contributors managing cross-functional projects

## Core Features

### 1. Multi-Source Ingestion Agents

**Slack Agent:** Monitors specified channels/threads, extracts messages with context

**Meeting Notes Agent:** Parses Gemini/Google Docs meeting notes, identifies action items

**Email Agent:** Scans Gmail for relevant emails based on labels, senders, or keywords

### 2. Summarization Agent

- Consolidates raw notes from all sources
- Generates concise summaries highlighting: action items, decisions, key insights, deadlines
- Deduplicates redundant information across sources
- Maintains source attribution for traceability

### 3. Google Sheets Output Agent

- Writes structured data to specified Google Sheet
- Schema: Date | Source | Summary | Action Items | Owner | Priority | Link
- Automatic formatting and categorization
- Handles sheet creation and row appending

## User Flow

1. User configures sources (Slack channels, Gmail labels, Google Doc IDs)
2. Agent runs on schedule (hourly/daily) or on-demand via API
3. Parallel agents fetch notes from all sources simultaneously
4. Summarization agent consolidates and extracts key info
5. Output agent writes formatted rows to Google Sheet
6. User receives notification with summary link

## Success Metrics

- **Time saved:** 80% reduction in manual note consolidation time
- **Coverage:** 95%+ of relevant notes captured automatically
- **Accuracy:** 90%+ user satisfaction with summary quality
- **Adoption:** 70% of users check sheet daily within 2 weeks

## Technical Requirements

- OAuth integrations: Google Workspace, Slack API
- Parallel agent execution (3-way fanout pattern)
- Graceful degradation if one source is unavailable
- Configurable via JSON/environment variables
- Response time: <15 seconds for typical workload

## Launch Criteria

- [ ] All three source agents functional with fallbacks
- [ ] Summary quality validated by 5+ users
- [ ] Google Sheets writing with proper error handling
- [ ] Documentation with setup guide
- [ ] Privacy/security review for credential management

## Future Enhancements (V2)

- Add Notion, Asana, Jira as sources
- Smart filtering using ML to detect importance
- Automated follow-up reminders for action items
- Natural language queries: "What did we decide about pricing?"

## Open Questions

- **Frequency:** Real-time monitoring vs scheduled batch processing?
- **Filtering:** User-defined keywords/filters or AI-driven relevance detection?
- **Ownership:** How to automatically assign action item owners?
- **Privacy:** Which notes should be excluded (DMs, private channels)?

---

## Implementation: Roadmap Mode

Based on the PRD, we implemented a specialized **Roadmap Mode** for feature tracking:

### Implemented Features

1. **Roadmap Sync Agent**
   - Input: Slack conversations across feature-specific channels
   - Action: Parse updates and populate a shared roadmap sheet with latest statuses, key milestones, and blockers
   - Highlight: Automatically identifies risk areas (delays, dependencies)

2. **Feature-to-Channel Mapping**
   - Maps specific Slack channels to features in the roadmap
   - Enables feature-specific tracking and updates

3. **Weekly Column Structure**
   - Automatically creates "Next Steps Week of MM/DD/YYYY" columns
   - New column every Monday for historical tracking
   - Most recent updates appear leftmost

4. **AI-Powered Summarization**
   - Focuses on: Problems, Risks, Action Items, Major Updates
   - Concise 2-3 sentence summaries per feature
   - Filters out casual chat and irrelevant content

5. **Dated Updates**
   - Updates append with dates (MM/DD format)
   - Maintains history within each weekly column
   - Never overwrites previous updates

### Architecture

```
┌─────────────────────────────────────────────────────────┐
│                 Main Orchestrator (main.py)              │
└────────────────────┬────────────────────────────────────┘
                     │
        ┌────────────┴────────────┐
        │   Hourly Sync Cycle     │
        └────────────┬────────────┘
                     │
      ┌──────────────┼──────────────┐
      │              │              │
┌─────▼─────┐  ┌────▼────┐  ┌──────▼──────┐
│   Slack   │  │ Roadmap │  │   Roadmap   │
│   Agent   │  │Summarizer│  │   Sheets    │
│           │  │  (AI)   │  │   Agent     │
└───────────┘  └─────────┘  └─────────────┘
```

### Configuration

Roadmap mode is enabled via `.env`:

```bash
ROADMAP_MODE=true
CHECK_INTERVAL_MINUTES=60
FEATURE_MAPPINGS=Feature1:ChannelID1,Feature2:ChannelID2
```

### Sheet Structure

| Feature Name | Pages | Project Doc | Epic | Start Date | End Date | Next Steps Week of XX/XX |
|--------------|-------|-------------|------|------------|----------|--------------------------|
| Login        | 3     | [link]      | Auth | 10/15      | 11/01    | (10/21) Summary here     |

### Benefits

- **Time Saved:** 90%+ reduction in manual status updates
- **Real-Time Visibility:** Stakeholders see latest updates automatically
- **Historical Tracking:** Weekly columns provide project history
- **Focus on What Matters:** AI filters out noise, highlights critical info
- **Scalable:** Add features/channels without changing code

---

## Version History

- **v1.0** (Oct 2025) - Initial release with roadmap mode
  - Slack integration
  - AI-powered summarization (OpenAI GPT-4)
  - Google Sheets automation
  - Roadmap tracking mode
  - Retroactive sync capability

