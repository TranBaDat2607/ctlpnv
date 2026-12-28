# What a change does to the system

For every review, with or without a spec. Code that runs can still harm a part that nobody looked at, and that part is often not
in the diff.

## 1. Trace it from the code, before you look at what was predicted

A prediction read first is a prediction confirmed. So do this before you open "Flow and failures" or the assumptions of a spec.

- **Flow:** what happens before and after the change, step by step.
- **Who uses it:** follow each changed function, value, status, table, file, message and setting to everything that reads it.
  Search by name, and for the value itself: a status or a column also stands in queries, templates, jobs and settings.
- **What it leaves behind:** for each step that changes something lasting or reaches another system, what remains if it stops
  there, and whether it can run again.
- **Where the search ends:** this repository. What others may use outside it is "not checked", never "not affected".

## 2. Go through the eight areas

The same as in the interview of `/ctlpnv:grill`. Each gets one result with its evidence:

| Area | What to check |
|---|---|
| Goal and scope | does it do what was asked, all of it, and nothing else |
| Flow | what the user sees, also when there is nothing or an error |
| Data | what is stored, what is unique, whether old data still works |
| Impact | who uses what changed, and whether each still gets what it needs |
| Failure and timing | interrupted halfway, done twice, two at once |
| Security and permission | who may do it, what is sensitive |
| Load and operation | how much, how fast, who notices when it breaks |
| Outside limits | other systems, rules, deadlines |

**fine** (the place or test that shows it), **problem**, **not checked** (what is missing, and who could answer) or **not
relevant** (the reason). Without evidence it is "not checked", never "fine".

## 3. Compare it with the design

Name the decisions of the existing system that the change touches. For each: **fits**, **departs**, or **not enough known**.

- The source is a document, a decision record, a comment or a commit. A way that several places of the code follow counts too, but
  call it an inference and name the places.
- Why it was built that way is known only from a source. Otherwise it is "not known", and a question.
- Departing is not a mistake in itself. Say what it costs, and whether the change gives a reason.

## 4. Look at the evidence

Which of the affected parts does a test run through? What does CI say about this version? If stored data or an interface changes: is
there a way back, and does the old version still work beside the new one?

## 5. Recommend

One of three, for the developer to decide:

- **Merge:** the result is better than what is there now, even if not perfect, and no serious problem is known.
- **Fix first:** a serious finding is open. Name it.
- **Ask first:** an answer could turn the recommendation around. Name the question.

Add what would change your mind. Never call the change proven or safe on the strength of a review.

## 6. The top of the report

It fits on one screen and comes before all findings:

```
Recommendation: <merge, fix first or ask first>, because <reason>. It changes if <what>.

What it does: <the flow before and after, in two to four sentences>

Who is affected
- <part>: <what changes for it>. <tested, not tested or not checked>

Design: <what it fits, and what it departs from, with the source>

Areas: <problems and "not checked" by name; the others in one line>
```
