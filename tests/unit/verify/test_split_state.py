from typing import Any, NamedTuple

import pytest

from competitive_verifier.verify.split_state import SplitState


class SplitStateTestParam(NamedTuple):
    size: int
    lst: list[Any]
    expecteds: list[list[Any]]
    head: list[Any] | None = None


test_split_by_split_state_params: list[SplitStateTestParam] = [
    SplitStateTestParam(
        size=3,
        lst=["a", "b", "c", "d", "e"],
        expecteds=[["a"], ["b", "c"], ["d", "e"]],
    ),
    SplitStateTestParam(
        size=3,
        lst=[0, 1, 2, 3, 4],
        expecteds=[[0], [1, 2], [3, 4]],
    ),
    SplitStateTestParam(
        size=3,
        lst=[0, 1, 2],
        expecteds=[[0], [1], [2]],
    ),
    SplitStateTestParam(
        size=4,
        lst=[0, 1, 2],
        expecteds=[[0], [1], [2], []],
    ),
    SplitStateTestParam(
        size=3,
        lst=[0, 1, 2, 3, 4],
        head=[-1, -2, -3],
        expecteds=[[-1, -2, -3], [0, 1], [2, 3, 4]],
    ),
    SplitStateTestParam(
        size=3,
        lst=[0, 1, 2, 3, 4, 5],
        head=[-1, -2, -3],
        expecteds=[[-1, -2, -3], [0, 1, 2], [3, 4, 5]],
    ),
    SplitStateTestParam(
        size=3,
        lst=[0, 1, 2, 3, 4, 5, 6],
        head=[-1, -2, -3],
        expecteds=[[-1, -2, -3], [0, 1, 2], [3, 4, 5, 6]],
    ),
    SplitStateTestParam(
        size=3,
        lst=[0, 1, 2],
        head=[-1, -2, -3],
        expecteds=[[-1, -2, -3], [0], [1, 2]],
    ),
    SplitStateTestParam(
        size=3,
        lst=[0, 1],
        head=[-1, -2, -3],
        expecteds=[[-1, -2, -3], [0], [1]],
    ),
    SplitStateTestParam(
        size=3,
        lst=[0],
        head=[-1, -2, -3],
        expecteds=[[-1, -2, -3], [0], []],
    ),
    SplitStateTestParam(
        size=1,
        lst=[0, 1],
        head=[-1, -2, -3],
        expecteds=[
            [-1, -2, -3, 0, 1],
        ],
    ),
]


@pytest.mark.parametrize(SplitStateTestParam._fields, test_split_by_split_state_params)
def test_split_by_split_state(
    size: int,
    lst: list[Any],
    head: list[Any],
    expecteds: list[list[Any]],
    subtests: pytest.Subtests,
):
    assert len(expecteds) == size
    for i in range(size):
        with subtests.test("split", index=i):
            state = SplitState(size=size, index=i)
            assert state.split(lst, head=head) == expecteds[i]
    for i in [-1, size]:
        with subtests.test("split out of index", index=i):
            state = SplitState(size=size, index=i)
            assert state.split(lst, head=head) == []
