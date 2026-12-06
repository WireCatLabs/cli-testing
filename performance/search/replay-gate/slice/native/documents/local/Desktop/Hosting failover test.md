# Hosting failover test

## Purpose

Kestrel will move service traffic to Tidewater's secondary region for a controlled failover exercise. Customer operations needs a single operating plan for the customer notice, support cover, incoming contacts, status updates and return to normal service.

The test is on Tue 20th. The date appears differently in the runbook and Tidewater material; use Tue 20th for customer-facing planning and support preparation.

## Scope

- Planned regional failover from the primary hosting region to Tidewater's secondary region.
- Observe customer journeys, sign-in, core transactions, notifications and delayed background work.
- Track contact volume and themes while traffic is in the secondary region.
- Return traffic once the engineering lead says the exercise is complete.
- Keep all customer wording factual: planned resilience work, possible intermittent disruption, updates through the usual service status route.

Out of scope:

- Product changes during the test window.
- Training activity that could create avoidable contacts.
- Non-essential releases, routine maintenance or configuration tidy-up.
- Any customer promise about individual restoration times.

## Decision log

| Topic | Position | Owner | Notes |
|---|---|---|---|
| Test date | Tue 20th | Jackie | Use this date in operational planning |
| Hosting partner | Tidewater | Kestrel / Tidewater | Secondary-region exercise |
| Tidewater test fee | £4,708 | Jackie | Include in the hosting exercise cost line |
| Customer notice | Drafted | Jackie | Needs final operational review before release |
| Customer status wording | Planned resilience work | Jackie | Keep it short and plain |
| Support approach | Live monitoring | Customer operations | Triage patterns before adding process |
| Release posture | Hold non-essential changes | Kestrel | Confirm before the window |

## Customer notice

### Current position

The customer notice is drafted. It should be checked for timing, approved wording and the final distribution route before anyone schedules it. Do not add detail that assumes an impact; say that some customers may see short interruptions while resilience work is carried out.

### Draft copy

> We will be carrying out planned resilience work. During this period, some customers may experience brief interruptions when using the service. We are monitoring the work closely and will share updates through the usual service status route.

### Checks before release

| Check | Owner | Status | Notes |
|---|---|---|---|
| Plain-language review | Jackie | To do | Remove internal hosting terms |
| Operational review | Customer operations | To do | Match wording to live support guidance |
| Distribution route | Jackie | To do | Confirm who schedules and publishes |
| Status update template | Customer operations | In progress | Keep first update ready to post |
| Contact guidance | Customer operations | In progress | Short answers for common questions |
| Approval record | Jackie | To do | Capture decision and approver |

## Support operating plan

### Before the window

- Confirm the named operational lead and the route for urgent decisions.
- Put the contact guidance where the support team can reach it quickly.
- Check that the status wording, incident notes and handover format use the same terms.
- Pause non-essential customer campaigns and service changes that could muddy contact patterns.
- Agree the cadence for updates between Kestrel, Tidewater and customer operations.
- Make sure the queue view separates new contacts from reopened work.
- Prepare a simple incident record: time, customer symptom, service area, action taken, current position.
- Tell the team to record exact customer wording where a symptom is new or unclear.

### During the window

Customer operations will watch contact volume, first-contact themes, repeat contacts and any sign that a customer cannot complete a core journey. The first aim is to distinguish a broad service symptom from ordinary account-specific work.

Use the following order when a contact arrives:

1. Check the service status and the current operational note.
2. Record the customer symptom in plain words.
3. Check whether the same symptom is appearing elsewhere.
4. Give the approved holding response if there is a known service issue.
5. Escalate new, widespread or severe symptoms through the agreed route.
6. Do not speculate about causes, hosting regions or recovery timing.

### After the window

- Keep the queue under observation for delayed contacts.
- Identify repeat themes and any contacts created by the customer notice itself.
- Capture what the team needed but did not have at the time.
- Reconcile the support record with Kestrel and Tidewater's operational record.
- Send a short internal close-out once normal service and monitoring are settled.

## Contact guidance

| Customer situation | Suggested response | Escalate when |
|---|---|---|
| Cannot sign in | Acknowledge the interruption, ask them to try again shortly and check the service status | More than one similar contact or a complete block |
| Page will not load | Confirm we are aware of planned resilience work and are monitoring it | Customer cannot use a core service after retrying |
| Task stopped part-way through | Ask what they saw and whether they received a confirmation | A transaction appears duplicated, missing or stuck |
| Delayed notification | Explain that some messages may arrive later than usual while work is under way | Delay affects a time-sensitive customer action |
| General concern | Keep the response brief and point to the service status route | The customer reports a new symptom not in guidance |

Avoid saying that data has been lost, that a particular region is at fault, or that a precise recovery time is guaranteed. If a customer asks for a technical explanation, say that planned resilience work is under way and the service is being monitored.

## Monitoring record

| Area | What to watch | Source | Action if changed |
|---|---|---|---|
| New contacts | Sudden rise above ordinary pattern | Queue view | Alert operational lead |
| Repeat contacts | Same customer returning with same issue | Case notes | Check holding response and progress |
| Sign-in | Failed or looping journeys | Customer reports | Escalate pattern quickly |
| Core tasks | Interrupted or incomplete journeys | Customer reports | Record exact step and outcome |
| Notifications | Delayed messages or confirmations | Customer reports | Separate delay from failed action |
| Status route | Questions after an update | Queue themes | Clarify next wording if needed |

### Contact theme notes

| Time | Theme | Scale | Evidence | Next action |
|---|---|---|---|---|
|  |  |  |  |  |
|  |  |  |  |  |
|  |  |  |  |  |

## Escalation notes

Raise an operational escalation where there is a broad inability to use a core journey, a material increase in contacts with the same symptom, evidence of incomplete customer actions, or a gap between the known service position and what customers are reporting.

The escalation note should contain:

- what the customer is trying to do;
- what they see instead;
- when it started;
- whether the symptom is repeatable;
- how many similar reports have been seen;
- whether there is a workaround;
- the current customer wording in use.

For an isolated report, keep the case moving through normal support unless the symptom is serious. Do not turn every individual issue into a failover issue merely because the test is under way.

## Handover

| Handover item | Detail | Owner |
|---|---|---|
| Current service position |  |  |
| Known customer symptoms |  |  |
| Contact volume and trend |  |  |
| Open escalations |  |  |
| Last customer update |  |  |
| Next operational check |  |  |
| Decision needed |  |  |

## Questions to settle

- Which Kestrel lead has the final call on stopping or returning traffic?
- What evidence will Tidewater provide that the secondary region is stable?
- Who posts the first and final customer status updates?
- What is the agreed route if customer reports do not match technical monitoring?
- Which routine changes need to be held during the exercise?
- Is there a separate channel for the working group, and who maintains the incident record?
- What wording is approved if the exercise runs longer than expected?

## Close-out prompts

| Prompt | Notes |
|---|---|
| What did customers notice? |  |
| Which guidance was most useful? |  |
| Where did support need more context? |  |
| Did the notice create avoidable contacts? |  |
| What should change before the next exercise? |  |
| Cost record complete? | Tidewater test fee recorded at £4,708 |

## Working notes

Keep updates short, timestamped and based on observed customer impact. The customer operations role is to make the customer experience visible to the technical teams, while giving support a consistent line that does not overstate what is known.

If the operational picture changes, update the contact guidance first, then the customer wording if it no longer fits. A clear holding response is better than a long technical explanation. Preserve examples of unusual customer wording for the close-out; they are often the quickest way to spot an issue that monitoring has not yet named.

TODO: get the final operational contacts into the handover table and check the notice release path.