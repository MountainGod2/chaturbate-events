"""Wire models. Attributes use snake_case and serialize with API names by alias."""

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class _Model(BaseModel):
    def __repr_args__(self) -> tuple[tuple[str, object], ...]:
        # Only explicitly selected fields can appear, even with extra="allow".
        return ()

    def __str__(self) -> str:
        return repr(self)

    model_config = ConfigDict(
        alias_generator=to_camel,
        extra="allow",
        strict=True,
        frozen=True,
        validate_by_name=True,
        hide_input_in_errors=True,
    )


class User(_Model):
    username: str
    in_fanclub: bool | None = None
    has_tokens: bool | None = None
    is_mod: bool | None = None
    recent_tips: str | None = None
    gender: str | None = None
    subgender: str | None = None
    color_group: str | None = None
    fc_auto_renew: bool | None = None
    has_darkmode: bool | None = None
    in_private_show: bool | None = None
    is_broadcasting: bool | None = None
    is_follower: bool | None = None
    is_owner: bool | None = None
    is_silenced: bool | None = None
    is_spying: bool | None = None
    language: str | None = None


class Message(_Model):
    message: str = Field(repr=False)
    color: str | None = None
    bg_color: str | None = None
    font: str | None = None


class PrivateMessage(Message):
    from_user: str
    to_user: str


class Tip(_Model):
    tokens: int
    is_anon: bool
    message: str = Field(repr=False)


class Media(_Model):
    type: str
    name: str
    id: int | None = None
    tokens: int | None = None
