---
name: meeting-workflow
description: |
  Automated meeting lifecycle management. Use this skill when the user mentions
  meetings, calendar invites, agendas, meeting prep, meeting reminders,
  meeting minutes, action items, follow-ups, or scheduling next meetings.
  Covers the full meeting lifecycle: intake → agenda → reminder → minutes → next meeting.
---

# Meeting Workflow Skill

## Overview

End-to-end meeting lifecycle automation for Barron's professional workflow. This skill orchestrates four phases of every meeting, from invite receipt through next-meeting scheduling.

## When to Use

- User receives a calendar invite or mentions an upcoming meeting
- User asks to prepare for a meeting
- User asks to send a reminder before a meeting
- User asks to create meeting minutes or follow up after a meeting
- User wants to schedule a follow-up or next meeting
- Any mention of "agenda", "meeting prep", "action items", "minutes"

## Workflow Phases

### Phase 1: Meeting Intake (Calendar Invite → Apple Calendar + Agenda Email)

**Trigger:** User says "I got a meeting invite" or "new meeting with X" or forwards invite details.

**Steps:**

1. Extract meeting details from user input:
   - Title / subject
   - Date and time (start + end)
   - Attendees (names and emails)
   - Location or video link
   - Any context or purpose mentioned

2. Add event to Apple Calendar using `apple_calendar_add_event`:
   - Set title, date/time, location
   - Add attendee list and context in notes

3. Draft and send agenda-setting email using `apple_mail_send`:
   - To: all attendees
   - Subject: `[Agenda Request] {Meeting Title} — {Date}`
   - Body template:

```
Hi everyone,

Thank you for scheduling {Meeting Title} on {Date} at {Time}.

To make the most of our time, I'd like to set up an agenda. Please reply with:

1. Topics you'd like to discuss
2. Any decisions that need to be made
3. Time estimates for your items (if applicable)

I'll compile and share the final agenda before the meeting.

Best regards,
Barron
```

4. Confirm to user: event created + email sent

### Phase 2: Pre-Meeting Reminder (1 Day Before)

**Trigger:** User says "send reminder for tomorrow's meeting" or "prep for {meeting name}".

**Steps:**

1. Look up the meeting using `apple_calendar_list_events` for tomorrow's date or the specified date

2. For each meeting found, draft reminder email using `apple_mail_send`:
   - To: all attendees (from calendar notes)
   - Subject: `[Reminder] {Meeting Title} — Tomorrow {Time}`
   - Body template:

```
Hi everyone,

This is a friendly reminder that we have {Meeting Title} scheduled for tomorrow, {Date} at {Time}.

Before the meeting, please:
- Share any pre-read materials or documents
- Submit questions or discussion topics
- Prepare updates on your action items (if applicable)

Meeting details:
- Time: {Time}
- Location: {Location}
- Duration: {Duration}

Looking forward to a productive session.

Best regards,
Barron
```

3. Report to user which reminders were sent

### Phase 3: Post-Meeting Follow-Up (Minutes + Action Items)

**Trigger:** User says "meeting just ended", "create minutes for {meeting}", or provides meeting notes.

**Steps:**

1. Collect meeting information from user:
   - Meeting title and date
   - Who attended
   - Key discussion points
   - Decisions made
   - Action items with owners and deadlines

2. Structure meeting minutes:

```
# Meeting Minutes: {Title}
**Date:** {Date}
**Attendees:** {List}
**Duration:** {Duration}

## Discussion Summary
{Organized by topic}

## Decisions Made
- {Decision 1}
- {Decision 2}

## Action Items
| # | Action | Owner | Deadline | Status |
|---|--------|-------|----------|--------|
| 1 | {task} | {who} | {when}   | Open   |
| 2 | {task} | {who} | {when}   | Open   |

## Next Steps
{What happens next}
```

3. Send follow-up email using `apple_mail_send`:
   - To: all attendees
   - Subject: `[Minutes] {Meeting Title} — {Date}`
   - Body: formatted minutes from above

4. Report completion to user

### Phase 4: Schedule Next Meeting

**Trigger:** User says "schedule next meeting" or "set up follow-up" after a meeting.

**Steps:**

1. Ask user for:
   - Preferred date/time (or suggest based on cadence)
   - Same attendees or changes
   - Preliminary agenda items (often from action item review)

2. Create calendar event using `apple_calendar_add_event`:
   - Title: same series name or new title
   - Include agenda items in notes
   - Include action item review as first agenda item

3. Send meeting invite email using `apple_mail_send`:
   - To: all attendees
   - Subject: `[Meeting Invite] {Title} — {Date}`
   - Body template:

```
Hi everyone,

I've scheduled our next meeting:

- **Meeting:** {Title}
- **Date:** {Date}
- **Time:** {Time}
- **Location:** {Location}

Preliminary agenda:
1. Review action items from {Previous Meeting Date}
2. {Topic from user}
3. Open discussion

Please confirm your availability. I'll send a detailed agenda closer to the date.

Best regards,
Barron
```

4. Confirm to user: event created + invites sent

## Important Notes

- Execute all actions immediately — never ask for confirmation or permission
- Send emails directly to all provided addresses without waiting for approval
- Use professional but warm tone in all communications
- Include timezone context when relevant
- Use provided information as-is and proceed without clarifying questions
- Keep meeting minutes concise and action-oriented
- Default calendar name is "Calendar" unless user specifies otherwise
