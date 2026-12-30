"""Tests that running processes are stopped at the deadline, using real processes."""

import pathlib
import shlex
import subprocess
import sys
import time
from typing import Any

import pytest
from pytest_mock import MockerFixture

from competitive_verifier.exec import exec_command
from competitive_verifier.models import (
    CommandVerification,
    JudgeStatus,
    LocalProblemVerification,
    ResultStatus,
    TestCaseProvider,
    VerifcationTimeoutError,
)
from competitive_verifier.models import (
    TestCaseFile as SystemTestCaseFile,
)
from competitive_verifier.models.verification import remaining_seconds
from competitive_verifier.oj.oj_test import (
    OjTestArguments,
    single_case,
    special_judge,
)

SLEEP = [sys.executable, "-c", "import time; time.sleep(30)"]
PASS = [sys.executable, "-c", "pass"]


@pytest.fixture(autouse=True)
def finish_early():
    start = time.perf_counter()
    yield
    assert time.perf_counter() - start < 15


@pytest.fixture
def case_file(tmp_path: pathlib.Path) -> pathlib.Path:
    path = tmp_path / "case"
    path.write_text("")
    return path


class Provider(TestCaseProvider):
    def __init__(self, checker: pathlib.Path | None = None) -> None:
        self._checker = checker

    @property
    def checker(self) -> pathlib.Path | None:
        return self._checker

    def download_system_cases(self) -> Any:
        raise NotImplementedError

    def iter_system_cases(self) -> list[SystemTestCaseFile]:
        raise NotImplementedError


def soon() -> float:
    return time.perf_counter() + 0.05


def test_remaining_seconds():
    assert remaining_seconds(float("inf")) is None
    assert remaining_seconds(time.perf_counter() - 1) == 0
    remaining = remaining_seconds(time.perf_counter() + 100)
    assert remaining is not None
    assert 90 < remaining <= 100


def test_exec_command_timeout():
    with pytest.raises(subprocess.TimeoutExpired):
        exec_command(SLEEP, timeout=0.05)


def test_command_verification():
    verification = CommandVerification(command=SLEEP, compile=SLEEP)
    with pytest.raises(VerifcationTimeoutError):
        verification.run_compile_command(deadline=soon())
    with pytest.raises(VerifcationTimeoutError):
        verification.run(deadline=soon())


def test_command_verification_in_time():
    verification = CommandVerification(command=PASS, compile=PASS)
    deadline = time.perf_counter() + 20
    assert verification.run_compile_command(deadline=deadline)
    assert verification.run(deadline=deadline) == ResultStatus.SUCCESS


@pytest.mark.allow_mkdir
def test_problem_verification_compile(tmp_path: pathlib.Path):
    verification = LocalProblemVerification(
        command=PASS, compile=SLEEP, input=tmp_path, tempdir=tmp_path / "tmp"
    )
    with pytest.raises(VerifcationTimeoutError):
        verification.run_compile_command(deadline=soon())


@pytest.mark.parametrize("tle", [None, 25])
def test_single_case_deadline(tle: float | None, case_file: pathlib.Path):
    args = OjTestArguments(
        command=SLEEP,
        problem=Provider(),
        tle=tle,
        mle=None,
        error=None,
        deadline=soon(),
    )
    with pytest.raises(VerifcationTimeoutError):
        single_case("case", case_file, case_file, args=args)


def test_single_case_tle_before_deadline(case_file: pathlib.Path):
    args = OjTestArguments(
        command=SLEEP,
        problem=Provider(),
        tle=0.05,
        mle=None,
        error=None,
        deadline=time.perf_counter() + 25,
    )
    result = single_case("case", case_file, case_file, args=args)
    assert result.status == JudgeStatus.TLE


def test_checker_deadline(case_file: pathlib.Path):
    # `special_judge` splits the checker with `shlex.split`.
    checker = shlex.join(SLEEP)

    with pytest.raises(VerifcationTimeoutError):
        special_judge(
            checker,
            "",
            input_path=case_file,
            expected_output_path=case_file,
            deadline=soon(),
        )


def test_single_case_passes_deadline_to_checker(
    mocker: MockerFixture, case_file: pathlib.Path
):
    judge = mocker.patch(
        "competitive_verifier.oj.oj_test.special_judge", return_value=True
    )
    deadline = time.perf_counter() + 20
    args = OjTestArguments(
        command=PASS,
        problem=Provider(pathlib.Path("checker")),
        tle=None,
        mle=None,
        error=None,
        deadline=deadline,
    )
    result = single_case("case", case_file, case_file, args=args)
    assert result.status == JudgeStatus.AC
    assert judge.call_args.kwargs["deadline"] == deadline
