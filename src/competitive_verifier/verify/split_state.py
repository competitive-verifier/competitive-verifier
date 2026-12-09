from typing import TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class SplitState(BaseModel):
    size: int
    index: int

    def __str__(self) -> str:
        return f"{self.index}/{self.size}"

    def split(self, lst: list[T], *, head: list[T] | None = None) -> list[T]:  # noqa: PLR0911
        """Split list.

        Args:
            lst (list[T]): Target list
            head: Minimum number of elements to guarantee in the first element of the return value.

        Returns:
            list[T]: Splited list

        Example:
            state = SplitState(size=3, index=0)
            assert state.split([0, 1, 2, 3, 4]) == [0]
            state = SplitState(size=3, index=1)
            assert state.split([0, 1, 2, 3, 4]) == [1, 2]
            state = SplitState(size=3, index=2)
            assert state.split([0, 1, 2, 3, 4]) == [3, 4]
            state = SplitState(size=6, index=4)
            assert state.split([0, 1, 2, 3, 4]) == [4]
            state = SplitState(size=6, index=5)
            assert state.split([0, 1, 2, 3, 4]) == []

            state = SplitState(size=3, index=0)
            assert state.split([3, 4, 5], head=[0, 1, 2]) == [0, 1, 2]
            state = SplitState(size=3, index=1)
            assert state.split([3, 4, 5], head=[0, 1, 2]) == [3, 4]
            state = SplitState(size=3, index=2)
            assert state.split([3, 4, 5], head=[0, 1, 2]) == [5]
        """
        if self.index < 0 or self.size <= self.index:
            return []
        if not head:
            return _split_impl(size=self.size, index=self.index, lst=lst)
        if self.size <= 1:
            return head + lst

        if len(lst) + 1 <= self.size:
            if self.index == 0:
                return head
            if self.index < len(lst) + 1:
                return [lst[self.index - 1]]
            return []

        first_size = max(0, len(lst) // self.size - len(head))
        if self.index == 0:
            return head + lst[:first_size]
        return _split_impl(
            size=self.size - 1,
            index=self.index - 1,
            lst=lst[first_size:],
        )


def _split_impl(size: int, index: int, lst: list[T]) -> list[T]:
    """Split list.

    Args:
        size (int): Split size
        index (int): Split index
        lst (list[T]): Target list

    Returns:
        list[T]: Splited list

    Example:
        state = SplitState(size=3, index=0)
        assert _split_impl([0, 1, 2, 3, 4]) == [0]
        state = SplitState(size=3, index=1)
        assert _split_impl([0, 1, 2, 3, 4]) == [1, 2]
        state = SplitState(size=3, index=2)
        assert _split_impl([0, 1, 2, 3, 4]) == [3, 4]
        state = SplitState(size=6, index=4)
        assert _split_impl([0, 1, 2, 3, 4]) == [4]
        state = SplitState(size=6, index=5)
        assert _split_impl([0, 1, 2, 3, 4]) == []
    """
    if len(lst) <= size:
        if len(lst) <= index:
            return []
        return [lst[index]]

    from_index = len(lst) * index // size
    to_index = len(lst) * (index + 1) // size
    return lst[from_index:to_index]
