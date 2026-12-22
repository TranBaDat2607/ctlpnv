# Changing what others depend on

For a change to something used beyond the code you are editing:

- a public interface: an endpoint, a library function, a command, an event, a file format others read
- stored data: a database schema, saved files, cache entries, settings
- messages between services or between two versions of the same service

A purely internal change, whose users you can all see and update in the same slice, needs none of this.

## 1. Find who depends on it

- Search by name, and also by what a name search misses: strings, configuration, generated code, templates, scripts,
  documentation, scheduled jobs.
- Users may depend on what was never promised: order of results, error texts, default values, rounding, timing. Compare
  what can be observed before and after, not only the signature.
- A search covers this repository only. Say so: "no user found in this repository" is not "nobody uses it". If others
  could use it, ask the developer who they are.

## 2. Choose the smallest compatible way

Take the first that works:

1. **Add instead of change:** a new optional field, a new function, a new endpoint. What exists keeps its meaning.
2. **Expand, migrate, contract,** when the old form has to go:
   - *Expand:* the new form works beside the old one. Readers accept both before anything writes the new form.
   - *Migrate:* move the users and the stored data over.
   - *Contract:* remove the old form in a change of its own, once nobody uses it and nobody needs to go back.
3. **Break it on purpose,** only if the developer has decided so and knows who has to act.

The old and the new version often run at the same time during a release. Renaming a column in one step fails even if all
code is changed with it: the running old version still asks for the old name.

## 3. Check the way back

- After the new version has written data, can the old version still read it? If not, going back loses data or fails.
- Does a step delete or overwrite something? Then going back needs a copy. Say what is lost and when.
- Which step must be released first? Readers before writers.

## 4. Settle it with the developer

If the plan does not answer these, they are missing decisions. Ask about behaviour, not technique:

- Who uses this outside this repository, and can they change at the same time?
- May the old form be removed, and when?
- What must still work if the release is taken back?

## 5. Prove it

- One test that the old form still works, for as long as it is supported: old input, old stored data or an old message.
- One test for the new form. During "expand", one that the new code reads both.
- Tests run one version at a time. They do not show that two versions work side by side in a release; say this when you
  explain the slice.
