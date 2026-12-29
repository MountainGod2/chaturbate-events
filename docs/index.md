# chaturbate-events

Build an asyncio program that reacts to Chaturbate broadcasts, tips, chat and
other room events. The client handles long polling and validates each page.
Your code receives typed Python objects.

## Start here

1. [Install the package](installation.md) in a Python 3.11+ project.
2. [Read your first event](getting-started.md) with a complete feed URL.
3. [Choose a polling pattern](events.md) or [register handlers](routing.md).
4. Review [failure recovery](error-handling.md) and [privacy](security.md)
   before processing real user data.

Use one active reader per client and a separate client for each feed.
The library keeps its cursor in memory. Decide how your application handles
restarts and duplicate events before performing irreversible actions.

## Reference

- [Client and limits](api/client.md) and [configuration defaults](configuration.md)
- [Event models](api/models.md), [router](api/router.md) and [exceptions](api/exceptions.md)
- [Compatibility](compatibility.md) and [migration from cb-events](migration.md)
- [Examples](https://github.com/MountainGod2/chaturbate-events/tree/main/examples),
  [PyPI project](https://pypi.org/project/chaturbate-events/) and
  [release notes](https://github.com/MountainGod2/chaturbate-events/releases)

This guide follows the `main` branch. Check the [changelog](https://github.com/MountainGod2/chaturbate-events/blob/main/CHANGELOG.md)
for changes since the latest release.
