import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock


def test_closed_learning_groups_are_hidden_without_changing_their_listing_flag():
    from extensions.learninggroups import GroupState, LearningGroups

    # Exercise the same status-message path as /lg show and a state change,
    # using an in-memory channel; never contact Discord.
    def entry(id_, state, listed):
        return {
            "channel_id": str(id_),
            "course": "12345",
            "name": str(id_),
            "state": state,
            "is_listed": listed,
        }

    async def check():
        groups = [
            entry(1, GroupState.OPEN, False),
            entry(2, GroupState.PRIVATE, True),
            entry(3, GroupState.PRIVATE, False),
            entry(4, GroupState.CLOSED, True),
            entry(5, GroupState.CLOSED, False),
            entry(6, GroupState.ARCHIVED, True),
            entry(7, GroupState.REMOVED, True),
        ]
        cog = LearningGroups.__new__(LearningGroups)
        cog.channels = {group["channel_id"]: group for group in groups}
        cog.groups = {"groups": {}, "messageids": []}
        cog.msg_max_len = 1950
        cog.channel_info = 1
        channel = SimpleNamespace(send=AsyncMock(return_value=SimpleNamespace(id=100)), fetch_message=AsyncMock())
        cog.get_channel = AsyncMock(return_value=channel)
        cog.save_groups = AsyncMock()
        cog.course_header = Mock(return_value="Course")
        cog.send_to_support_channel = AsyncMock()

        await cog.update_statusmessage()
        message = channel.send.call_args.args[0]
        assert "<#1>" in message
        assert "<#2>" in message
        assert "/lg join id:2" in message
        assert all(f"<#{index}>" not in message for index in (3, 4, 5, 6, 7))
        assert groups[3]["is_listed"] is True

        # The retained listing flag is effective again if the group becomes private.
        groups[3]["state"] = GroupState.PRIVATE
        channel.send.reset_mock()
        channel.fetch_message.return_value = SimpleNamespace(delete=AsyncMock())
        await cog.update_statusmessage()
        message = channel.send.call_args.args[0]
        assert "<#4>" in message
        assert "/lg join id:4" in message
        assert groups[3]["is_listed"] is True

    asyncio.run(check())
