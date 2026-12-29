# Events

Use `isinstance` or pattern matching to narrow the `Event` union. The method on
known events is a string-compatible `EventType`. IDs are opaque strings.
The object envelope is flattened into typed, frozen Pydantic models.
Extra payload fields are retained. The alias form of `model_dump` uses wire
field names but keeps the flattened shape. Nested containers can still be mutable.

| Method | Class | Selected attributes |
| --- | --- | --- |
| `broadcastStart` | [`BroadcastStartEvent`](api/models.md#chaturbate_events.BroadcastStartEvent) | `broadcaster` |
| `broadcastStop` | [`BroadcastStopEvent`](api/models.md#chaturbate_events.BroadcastStopEvent) | `broadcaster` |
| `userEnter` | [`UserEnterEvent`](api/models.md#chaturbate_events.UserEnterEvent) | `user.username` |
| `userLeave` | [`UserLeaveEvent`](api/models.md#chaturbate_events.UserLeaveEvent) | `user.username` |
| `follow` | [`FollowEvent`](api/models.md#chaturbate_events.FollowEvent) | `user.username` |
| `unfollow` | [`UnfollowEvent`](api/models.md#chaturbate_events.UnfollowEvent) | `user.username` |
| `fanclubJoin` | [`FanclubJoinEvent`](api/models.md#chaturbate_events.FanclubJoinEvent) | `user.username` |
| `chatMessage` | [`ChatMessageEvent`](api/models.md#chaturbate_events.ChatMessageEvent) | `user.username`, `message.message` |
| `privateMessage` | [`PrivateMessageEvent`](api/models.md#chaturbate_events.PrivateMessageEvent) | `message.from_user`, `message.to_user`, `message.message` |
| `tip` | [`TipEvent`](api/models.md#chaturbate_events.TipEvent) | `display_name`, `tip.tokens`, `tip.is_anon`, `tip.message` |
| `mediaPurchase` | [`MediaPurchaseEvent`](api/models.md#chaturbate_events.MediaPurchaseEvent) | `user.username`, `media.type`, `media.name` |
| `roomSubjectChange` | [`RoomSubjectChangeEvent`](api/models.md#chaturbate_events.RoomSubjectChangeEvent) | `subject` |
| Any new method | [`UnknownEvent`](api/models.md#chaturbate_events.UnknownEvent) | `method`, `payload` |

Use `display_name` for public tip displays. A tip can include a user even when
anonymous. The broadcaster and optional user metadata can be absent.
The open-ended `recent_tips` field accepts values such as `few`.

The test suite covers all twelve methods with example payloads. Most fixtures
are synthetic. A known method with a missing required field or incompatible
type rejects the entire page. A new method becomes an `UnknownEvent`.
Extra payload fields remain available through `model_extra`.

A page advances the in-memory cursor only after full validation. Iteration
skips empty pages. After a break, `poll()` returns any remaining buffered events
before fetching another page. Closing drops the buffer. No durable checkpoint,
replay or exactly-once delivery is guaranteed. Deduplicate by ID when needed.
