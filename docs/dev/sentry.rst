##################
Sentry Integration
##################

Mobu integrates with Sentry differently than most other apps, because the unit of work isn't a request like in a web app, it's an iteration (or part of an iteration) of a business.
As a result, some things are different about this Sentry integration.

Mobu only sends errors to Sentry, not traces.
How long operations take is recorded in mobu's `application metrics <https://safir.lsst.io/user-guide/metrics/index.html>`_ instead.

Configuration
=============

Sentry is configured by `safir.sentry.initialize_sentry`.
Set the ``SENTRY_DSN`` and ``SENTRY_ENVIRONMENT`` environment variables to enable it.
If ``SENTRY_DSN`` is not set, Sentry is disabled.

Scopes and phases
=================

`Isolation scopes <https://docs.sentry.io/platforms/python/enriching-events/scopes/>`_ are created manually.
There is one isolation scope for every execution of a business's ``run`` method.
All tags and contexts are set on the isolation scope, and any exceptions are manually captured in the monkey runner loop.

Use `mobu.sentry.capturing_phase` around each distinct operation in a business.
It adds the name and start time of the operation to any errors that happen during it, and returns a `mobu.stopwatch.Stopwatch` for use in metrics.

Fingerprints
============

We add tags to the fingerprint of every event sent to Sentry to force the creation of separate issues where only one issue would be created by default.
For example, we add notebook and cell ids to the fingerprint to force different issues (and thus different notifications) for errors from different notebooks and cells.
