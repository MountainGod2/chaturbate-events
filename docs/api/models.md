# Models

## Event

`chaturbate_events.Event` is the union of all twelve known event classes and
`UnknownEvent`. Narrow it with `isinstance` or a class pattern before
accessing method-specific attributes. See [Events](../events.md) for examples.

::: chaturbate_events.EventType

::: chaturbate_events.User

::: chaturbate_events.Tip

::: chaturbate_events.Message

::: chaturbate_events.PrivateMessage

::: chaturbate_events.Media

::: chaturbate_events.BroadcastStartEvent

::: chaturbate_events.BroadcastStopEvent

::: chaturbate_events.ChatMessageEvent

::: chaturbate_events.PrivateMessageEvent

::: chaturbate_events.TipEvent

::: chaturbate_events.FanclubJoinEvent

::: chaturbate_events.FollowEvent

::: chaturbate_events.UnfollowEvent

::: chaturbate_events.UserEnterEvent

::: chaturbate_events.UserLeaveEvent

::: chaturbate_events.MediaPurchaseEvent

::: chaturbate_events.RoomSubjectChangeEvent

::: chaturbate_events.UnknownEvent
