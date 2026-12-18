---
name: fail-loudly
description: Error-handling judgment for code that tells the truth when something goes wrong. Use when writing or reviewing try/catch or except blocks, fallbacks and default values, retries, timeouts, optional chaining over data that should exist, input validation, logging, or user-facing error messages, when a failure was silent or surfaced far from its cause, and whenever you are tempted to catch an exception, return an empty result, or substitute placeholder data so the code keeps running. Decides for each failure whether to prevent it, handle it, or let it propagate, keeps errors visible to the person who can act on them, and removes fallbacks that hide bugs.
license: MIT
metadata:
  category: craft
  version: "1.3.0"
---

# Fail Loudly

The tempting way to make code "robust" is to make its failures invisible: catch the exception, return an empty list, fall back to a default, and carry on. The code no longer crashes, and now it is wrong quietly instead. A swallowed error is a bug report thrown away, and the bug it described comes back later as corrupted data or a confused user, far from the line that caused it.

Agents are especially prone to this, because a fallback makes the demo run and the test go green. The senior habit is the opposite: decide what each failure means, handle the ones you can truly handle, and let the rest be seen.

## Decide what kind of failure it is

Before writing a `catch`, a default, or a retry, put the failure in one of four groups. The group decides the code.

| The failure is | Example | What to write |
|---|---|---|
| **A bug**: it can't happen if the code is correct | A required field is missing after validation; an unknown enum case; an index out of range | Nothing that hides it. Let it throw, or assert with a message that names the broken assumption. Handling a bug hides it from the people who would fix it. |
| **Expected, and the caller can act on it** | Record not found; validation failed; permission denied; payment declined | Make it part of the contract: a specific error type or a result value the caller must look at. Handle it where someone knows what to do about it. |
| **Expected and transient** | Network timeout; rate limit; lock contention | A bounded retry: only for operations that are safe to repeat, with backoff and jitter, a small attempt limit, and the original error surfaced when the limit is reached. |
| **Expected, with a real alternative** | The recommendations service is down, and the page works without it | A designed fallback: someone agreed this is the product behavior, it is logged or counted so you can tell how often it happens, and a test covers it. |

If you can't say which group a failure is in, you don't understand it well enough to handle it. Let it propagate; a crash with a stack trace is a better starting point than a guess.

## Handle errors where something can be done

Most code that can detect an error can't do anything useful about it. A function deep in the call stack doesn't know whether its caller is a web request, a batch job, or a test. So:

- **In the middle, add context and pass it on.** Wrap the error with what you were doing and for which input, and keep the original as the cause (`raise ReportError(...) from err`, `new Error(msg, { cause: err })`, `fmt.Errorf("load invoice %s: %w", id, err)`).
- **At the boundary, translate once.** The request handler, job runner, CLI entry point, or UI error boundary turns the error into a response for the user and a log entry for the operator.
- **Log it once.** Logging and rethrowing at every level produces five copies of one failure and buries the next one.

## Fallbacks that lie

| Tempting move | What it hides | Instead |
|---|---|---|
| `catch { return [] }`, `except: pass` | "The lookup failed" now looks exactly like "there were no results" | Let it propagate, or return a result the caller must distinguish from empty |
| `process.env.DB_URL \|\| "localhost"` | A missing production setting turns into a connection to the wrong place | Fail at startup, naming the missing setting |
| `user?.profile?.name ?? ""` over data that must exist | A broken invariant shows up as a blank on the screen | Access it directly; if it can be absent, model that as a state and design the screen for it |
| Sample or placeholder data when the real call fails | The user is shown invented numbers as if they were real | Show an error state with a retry |
| `except Exception: log; continue` inside a loop | Half the batch is written and nothing says which half | Decide the rule for partial failure (below) |
| Retrying everything, forever | An outage becomes a pile-up; a non-idempotent call runs twice | Retry only transient errors on repeatable operations, with a limit |
| Turning an error into `false` or `null` | The cause is gone; every caller has to guess | Keep the error, or return a typed result that carries the reason |
| A branch that only test inputs reach | The test passes and the feature doesn't work | Fix the code path the test was meant to cover |
| Catching the base exception type | Typos, cancellations, and out-of-memory are caught along with the error you meant | Catch the specific type you know how to handle |

## What a good error says

Someone will read this message at a bad moment with no other context. Give them:

- **What happened**, in terms of the operation and not the mechanism: "Could not save invoice 4812", not "NullPointerException".
- **Which input**: the ID, file, key, or value involved.
- **What was expected**, when a rule was broken: "expected an ISO date, got `13/45/2026`".
- **What to do next**, when there is something to do.
- **No secrets or personal data**: tokens, passwords, and full request bodies stay out of messages and logs.

Two audiences read errors, and they need different things. The user gets an honest, plain sentence and a way forward, without stack traces or internal names. The operator gets the full context, the cause chain, and an identifier that connects the two.

## Partial failure

When an operation covers many items (a batch import, a fan-out of requests, a multi-step workflow), choose the rule on purpose and write it down:

- **All or nothing**: one failure rolls back everything. Right when a half-applied result is worse than none.
- **Best effort with a report**: keep going, collect every failure, and return counts and reasons ("imported 97 of 100; 3 failed, listed below"). Right when the items are independent.

What is never right is skipping failed items silently and reporting success.

## Validate at the edge, trust inside

Check untrusted data once, where it enters (HTTP input, files, environment, third-party responses), and convert it into a type that can only hold valid values. Past that point, code can rely on it, and repeated defensive checks are noise that hides the checks that matter. A check for something a trusted internal caller can't produce is the "bug" group above: an assertion at most, never a silent default.

## Changing existing error handling

A `catch` you didn't write may be there for a reason. Before removing or narrowing one, find out what it was protecting (history, tests, the caller), because removing it is a behavior change: something that used to continue will now stop. Keep that kind of cleanup inside the scope of the request, mention it in the recap, and list the suspicious handlers you left alone as follow-ups.

## Prove the error path

An error path nobody has run is a guess. Trigger the failure (a test that makes the dependency fail, a bad input, an unplugged service) and watch what the user sees and what the log says. "The happy path works" is not evidence that the handling does.
