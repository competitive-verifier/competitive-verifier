import os
import pathlib
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, NamedTuple
from unittest.mock import PropertyMock

import pytest
from pydantic import TypeAdapter
from pytest_mock import MockerFixture

from competitive_verifier.models import (
    CommandVerification,
    ConstVerification,
    LocalProblemVerification,
    Problem,
    ProblemVerification,
    ResultStatus,
    ShellCommand,
    Verification,
)
from competitive_verifier.models.verification import BaseProblemVerification
from competitive_verifier.oj import LocalProblem, problem_from_url
from competitive_verifier.oj.oj_test import OjTestArguments


def from_url_force(url: str):
    p = problem_from_url(url)
    assert p
    return p


@dataclass
class DataVerificationParams:
    default_tle: float | None = 22
    default_mle: float | None = 128


test_command_union_json_params: list[tuple[Verification, str, str]] = [
    (
        ConstVerification(status=ResultStatus.SUCCESS),
        '{"type": "const","status":"success"}',
        '{"type":"const","status":"success"}',
    ),
    (
        ConstVerification(status=ResultStatus.SUCCESS, name="foo"),
        '{"type": "const","name":"foo","status":"success"}',
        '{"name":"foo","type":"const","status":"success"}',
    ),
    (
        ConstVerification(status=ResultStatus.FAILURE),
        '{"type": "const","status":"failure"}',
        '{"type":"const","status":"failure"}',
    ),
    (
        ConstVerification(status=ResultStatus.SKIPPED),
        '{"type": "const","status":"skipped"}',
        '{"type":"const","status":"skipped"}',
    ),
    (
        ConstVerification(status=ResultStatus.SUCCESS),
        '{"type": "const","status":"success"}',
        '{"type":"const","status":"success"}',
    ),
    (
        CommandVerification(command="ls ~"),
        '{"type":"command","command":"ls ~"}',
        '{"type":"command","command":"ls ~"}',
    ),
    (
        CommandVerification(compile="cat LICENSE", command="ls ~"),
        '{"type": "command", "compile": "cat LICENSE", "command": "ls ~"}',
        '{"type":"command","command":"ls ~","compile":"cat LICENSE"}',
    ),
    (
        ProblemVerification(command="ls ~", problem="https://example.com"),
        '{"type":"problem","problem":"https://example.com","command":"ls ~"}',
        '{"command":"ls ~","type":"problem","problem":"https://example.com"}',
    ),
    (
        ProblemVerification(name="bar", command="ls ~", problem="https://example.com"),
        '{"type":"problem","name":"bar","problem":"https://example.com","command":"ls ~"}',
        '{"name":"bar","command":"ls ~","type":"problem","problem":"https://example.com"}',
    ),
    (
        ProblemVerification(
            compile="cat LICENSE", command="ls ~", problem="https://example.com"
        ),
        '{"type": "problem",  "problem":"https://example.com", "compile": "cat LICENSE", "command": "ls ~"}',
        '{"command":"ls ~","compile":"cat LICENSE","type":"problem","problem":"https://example.com"}',
    ),
    (
        ProblemVerification(
            compile="cat LICENSE",
            command="ls ~",
            problem="https://example.com",
            error=1e-6,
            tle=2,
        ),
        '{"type": "problem",  "problem":"https://example.com", "compile": "cat LICENSE", "error": 0.000001, "tle": 2, "command": "ls ~"}',
        '{"command":"ls ~","compile":"cat LICENSE","error":1e-6,"tle":2.0,"type":"problem","problem":"https://example.com"}',
    ),
    (
        LocalProblemVerification(
            compile="cat LICENSE",
            command="ls ~",
            input=pathlib.Path("/root/cases-dir"),
            error=1e-6,
            tle=2,
        ),
        '{"type": "local",  "input":"/root/cases-dir", "compile": "cat LICENSE", "error": 0.000001, "tle": 2, "command": "ls ~"}',
        '{"command":"ls ~","compile":"cat LICENSE","error":1e-6,"tle":2.0,"type":"local","input":"/root/cases-dir"}',
    ),
]


@pytest.mark.parametrize(
    ("obj", "raw_json", "output_json"),
    test_command_union_json_params,
    ids=lambda s: s[:20] if isinstance(s, str) else s,
)
def test_command_union_json(
    obj: Verification,
    raw_json: str,
    output_json: str,
):
    assert obj == type(obj).model_validate_json(raw_json)
    assert obj.model_dump_json(exclude_none=True) == output_json

    assert obj == TypeAdapter(Verification).validate_json(raw_json)


def test_const_verification(mocker: MockerFixture):
    mock_exec_command = mocker.patch("subprocess.run")
    obj = ConstVerification(status=ResultStatus.SUCCESS)

    assert obj.run() == ResultStatus.SUCCESS
    assert obj.run_compile_command()
    mock_exec_command.assert_not_called()


test_run_params: list[tuple[Verification, tuple[str | list[str]], dict[str, Any]]] = [
    (
        CommandVerification(command="ls ~"),
        ("ls ~",),
        {
            "shell": True,
            "text": True,
            "check": False,
            "cwd": None,
            "env": None,
            "capture_output": False,
            "encoding": sys.stdout.encoding,
            "timeout": None,
        },
    ),
    (
        CommandVerification(compile="cat LICENSE", command="ls ~"),
        ("ls ~",),
        {
            "shell": True,
            "text": True,
            "check": False,
            "cwd": None,
            "env": None,
            "capture_output": False,
            "encoding": sys.stdout.encoding,
            "timeout": None,
        },
    ),
    (
        CommandVerification(command=["ls", "~"]),
        (["ls", "~"],),
        {
            "shell": False,
            "text": True,
            "check": False,
            "cwd": None,
            "env": None,
            "capture_output": False,
            "encoding": sys.stdout.encoding,
            "timeout": None,
        },
    ),
    (
        CommandVerification(command=["ls", "~"]),
        (["ls", "~"],),
        {
            "shell": False,
            "text": True,
            "check": False,
            "cwd": None,
            "env": None,
            "capture_output": False,
            "encoding": sys.stdout.encoding,
            "timeout": None,
        },
    ),
    (
        CommandVerification(
            command=ShellCommand(command="ls ~", cwd=pathlib.Path("/foo")),
        ),
        ("ls ~",),
        {
            "shell": True,
            "text": True,
            "check": False,
            "cwd": pathlib.Path("/foo"),
            "env": None,
            "capture_output": False,
            "encoding": sys.stdout.encoding,
            "timeout": None,
        },
    ),
    (
        CommandVerification(
            command=ShellCommand(command=["ls", "~"], cwd=pathlib.Path("~")),
        ),
        (["ls", "~"],),
        {
            "shell": False,
            "text": True,
            "check": False,
            "cwd": pathlib.Path("~"),
            "env": None,
            "capture_output": False,
            "encoding": sys.stdout.encoding,
            "timeout": None,
        },
    ),
]


@pytest.mark.parametrize(
    ("obj", "args", "kwargs"),
    test_run_params,
)
def test_run(
    obj: Verification,
    args: Sequence[Any],
    kwargs: dict[str, Any],
    mocker: MockerFixture,
):
    mock_exec_command = mocker.patch("subprocess.run")
    obj.run(DataVerificationParams())
    mock_exec_command.assert_called_once_with(*args, **kwargs)


test_run_with_env_params: list[
    tuple[Verification, tuple[str | list[str]], dict[str, Any], dict[str, str]]
] = [
    (
        CommandVerification(
            command=ShellCommand(command="ls ~", env={"TOKEN": "DUMMY"}),
        ),
        ("ls ~",),
        {
            "shell": True,
            "text": True,
            "check": False,
            "cwd": None,
            "capture_output": False,
            "encoding": sys.stdout.encoding,
            "timeout": None,
        },
        {"TOKEN": "DUMMY"},
    ),
    (
        CommandVerification(
            command=ShellCommand(command=["ls", "~"], env={"TOKEN": "DUMMY"}),
        ),
        (["ls", "~"],),
        {
            "shell": False,
            "text": True,
            "check": False,
            "cwd": None,
            "capture_output": False,
            "encoding": sys.stdout.encoding,
            "timeout": None,
        },
        {"TOKEN": "DUMMY"},
    ),
]


@pytest.mark.parametrize(
    ("obj", "args", "kwargs", "env"),
    test_run_with_env_params,
)
def test_run_with_env(
    obj: Verification,
    args: Sequence[Any],
    kwargs: dict[str, Any],
    env: dict[str, str],
    mocker: MockerFixture,
):
    mock_exec_command = mocker.patch("subprocess.run")
    obj.run(DataVerificationParams())
    mock_exec_command.assert_called_once()
    assert mock_exec_command.call_args[0] == args

    call_kwargs: dict[str, Any] = mock_exec_command.call_args[1]
    assert dict(call_kwargs["env"].items() & env.items()) == env
    assert len(call_kwargs["env"]) > len(env)
    del call_kwargs["env"]
    assert call_kwargs == kwargs


test_run_problem_command_params: list[
    tuple[BaseProblemVerification, OjTestArguments]
] = [
    (
        ProblemVerification(
            command="ls ~",
            problem="http://judge.u-aizu.ac.jp/onlinejudge/description.jsp?id=1169",
        ),
        OjTestArguments(
            problem=from_url_force(
                "http://judge.u-aizu.ac.jp/onlinejudge/description.jsp?id=1169"
            ),
            command="ls ~",
            tle=22.0,
            error=None,
            mle=128,
            env=None,
        ),
    ),
    (
        ProblemVerification(
            compile="cat LICENSE",
            command="ls ~",
            problem="http://judge.u-aizu.ac.jp/onlinejudge/description.jsp?id=1169",
        ),
        OjTestArguments(
            problem=from_url_force(
                "http://judge.u-aizu.ac.jp/onlinejudge/description.jsp?id=1169"
            ),
            command="ls ~",
            tle=22.0,
            error=None,
            mle=128,
            env=None,
        ),
    ),
    (
        ProblemVerification(
            compile="cat LICENSE",
            command="ls ~",
            problem="http://judge.u-aizu.ac.jp/onlinejudge/description.jsp?id=1169",
            error=1e-6,
            tle=2,
            mle=1.2,
        ),
        OjTestArguments(
            problem=from_url_force(
                "http://judge.u-aizu.ac.jp/onlinejudge/description.jsp?id=1169"
            ),
            command="ls ~",
            tle=2.0,
            error=1e-06,
            mle=1.2,
            env=None,
        ),
    ),
    (
        ProblemVerification(
            compile=ShellCommand(command="cat LICENSE", env={"ARG": "VAR"}),
            command="ls ~",
            problem="https://judge.yosupo.jp/problem/aplusb",
            error=1e-6,
            tle=2,
        ),
        OjTestArguments(
            problem=from_url_force("https://judge.yosupo.jp/problem/aplusb"),
            command="ls ~",
            tle=2.0,
            error=1e-06,
            mle=128,
            env=None,
        ),
    ),
    (
        ProblemVerification(
            compile="cat LICENSE",
            command=ShellCommand(command="ls ~", env={"ARG": "VAR"}),
            problem="https://judge.yosupo.jp/problem/aplusb",
            error=1e-6,
            tle=2,
        ),
        OjTestArguments(
            problem=from_url_force("https://judge.yosupo.jp/problem/aplusb"),
            command="ls ~",
            tle=2.0,
            error=1e-06,
            mle=128,
            env={"ARG": "VAR"},
        ),
    ),
    (
        LocalProblemVerification(
            compile="cat LICENSE",
            command=ShellCommand(command="ls ~", env={"ARG": "VAR"}),
            input=pathlib.Path("/root/testcases"),
            error=1e-6,
            tle=2,
        ),
        OjTestArguments(
            problem=LocalProblem(path=pathlib.Path("/root/testcases")),
            command="ls ~",
            tle=2.0,
            error=1e-06,
            mle=128,
            env={"ARG": "VAR"},
        ),
    ),
]


@pytest.mark.parametrize(
    ("obj", "args"),
    test_run_problem_command_params,
)
def test_run_problem_command(
    obj: ProblemVerification,
    args: OjTestArguments,
    mocker: MockerFixture,
):
    mocker.patch(
        "competitive_verifier.oj.problem.LibraryCheckerProblem.checker_exe_name",
        "mockcheck",
    )
    patch = mocker.patch("competitive_verifier.oj.oj_test._run")

    mocker.patch.object(
        Problem,
        "problem_directory",
        new_callable=PropertyMock,
        return_value=pathlib.Path("/any/"),
    )

    obj.run(DataVerificationParams())
    patch.assert_called_once_with(args)


test_run_compile_params: list[
    tuple[Verification, str | list[str] | None, dict[str, Any] | None]
] = [
    (
        CommandVerification(command="ls ~"),
        None,
        None,
    ),
    (
        CommandVerification(compile="cat LICENSE", command="ls ~"),
        "cat LICENSE",
        {
            "shell": True,
            "text": True,
            "check": False,
            "env": None,
            "cwd": None,
            "capture_output": False,
            "encoding": sys.stdout.encoding,
            "timeout": None,
        },
    ),
    (
        ProblemVerification(command="ls ~", problem="https://example.com"),
        None,
        None,
    ),
    (
        ProblemVerification(
            compile="cat LICENSE", command="ls ~", problem="https://example.com"
        ),
        "cat LICENSE",
        {
            "shell": True,
            "text": True,
            "check": False,
            "env": None,
            "cwd": None,
            "capture_output": False,
            "encoding": sys.stdout.encoding,
            "timeout": None,
        },
    ),
    (
        ProblemVerification(
            compile="cat LICENSE",
            command="ls ~",
            problem="https://example.com",
            error=1e-6,
            tle=2,
        ),
        "cat LICENSE",
        {
            "shell": True,
            "text": True,
            "check": False,
            "env": None,
            "cwd": None,
            "capture_output": False,
            "encoding": sys.stdout.encoding,
            "timeout": None,
        },
    ),
    (
        ProblemVerification(
            compile=["cat", "LICENSE"],
            command="ls ~",
            problem="https://example.com",
            error=1e-6,
            tle=2,
        ),
        ["cat", "LICENSE"],
        {
            "shell": False,
            "text": True,
            "check": False,
            "env": None,
            "cwd": None,
            "capture_output": False,
            "encoding": sys.stdout.encoding,
            "timeout": None,
        },
    ),
    (
        ProblemVerification(
            compile=ShellCommand(
                command=["cat", "LICENSE"],
                cwd=pathlib.Path("~/foo"),
            ),
            command="ls ~",
            problem="https://example.com",
            error=1e-6,
            tle=2,
        ),
        ["cat", "LICENSE"],
        {
            "shell": False,
            "text": True,
            "check": False,
            "env": None,
            "cwd": pathlib.Path("~/foo"),
            "capture_output": False,
            "encoding": sys.stdout.encoding,
            "timeout": None,
        },
    ),
    (
        LocalProblemVerification(
            compile=ShellCommand(
                command=["cat", "LICENSE"],
                cwd=pathlib.Path("~/foo"),
            ),
            command="ls ~",
            input=pathlib.Path("/root/testcases"),
            error=1e-6,
            tle=2,
        ),
        ["cat", "LICENSE"],
        {
            "shell": False,
            "text": True,
            "check": False,
            "env": None,
            "cwd": pathlib.Path("~/foo"),
            "capture_output": False,
            "encoding": sys.stdout.encoding,
            "timeout": None,
        },
    ),
]


@pytest.mark.parametrize(
    ("obj", "args", "kwargs"),
    test_run_compile_params,
)
def test_run_compile(
    obj: Verification,
    args: Sequence[Any] | None,
    kwargs: dict[str, Any] | None,
    mocker: MockerFixture,
):
    mock_exec_command = mocker.patch("subprocess.run")
    obj.run_compile_command(DataVerificationParams())
    if args is None:
        mock_exec_command.assert_not_called()
    else:
        assert kwargs
        mock_exec_command.assert_called_once_with(args, **kwargs)


test_params_run_params: list[tuple[Verification, str | None]] = [
    (ConstVerification(status=ResultStatus.SUCCESS), None),
    (CommandVerification(command="true"), None),
    (
        ProblemVerification(command="true", problem="http://example.com"),
        "ProblemVerification.run requires VerificationParams",
    ),
]


@pytest.mark.parametrize(
    ("obj", "error_message"),
    test_params_run_params,
)
def test_params_run(
    obj: Verification,
    error_message: str | None,
    mocker: MockerFixture,
):
    mocker.patch("subprocess.run")
    if error_message:
        with pytest.raises(ValueError, match=error_message) as e:
            obj.run()
        assert e.value.args == (error_message,)
    else:
        obj.run()


@pytest.mark.parametrize(
    "status", [ResultStatus.FAILURE, ResultStatus.SKIPPED, ResultStatus.SUCCESS]
)
def test_run_const_verification(status: ResultStatus):
    obj = ConstVerification(name="name", status=status)
    assert obj.run_compile_command()
    assert obj.run() == status


class Return(NamedTuple):
    returncode: int


class TestCommandVerification:
    def test_command(self, mocker: MockerFixture):
        mockrun = mocker.patch("subprocess.run", return_value=Return(0))
        obj = CommandVerification(name="name", command="echo 1")

        assert obj.run_compile_command()
        assert obj.run() == ResultStatus.SUCCESS
        mockrun.assert_called_once_with(
            "echo 1",
            capture_output=False,
            check=False,
            cwd=None,
            encoding="utf-8",
            timeout=None,
            env=None,
            shell=True,
            text=True,
        )

    def test_command_failure(self, mocker: MockerFixture):
        mockrun = mocker.patch("subprocess.run", return_value=Return(1))
        obj = CommandVerification(name="name", command=["echo", "1"])

        assert obj.run_compile_command()
        assert obj.run() == ResultStatus.FAILURE
        mockrun.assert_called_once_with(
            ["echo", "1"],
            capture_output=False,
            check=False,
            cwd=None,
            encoding="utf-8",
            timeout=None,
            env=None,
            shell=False,
            text=True,
        )

    def test_command_and_compile(self, mocker: MockerFixture):
        mocker.patch.dict(os.environ, {"DEFAULT": "dd"}, clear=True)
        mockrun = mocker.patch("subprocess.run", return_value=Return(0))
        obj = CommandVerification(
            name="name",
            compile="echo 1",
            command=ShellCommand(
                command="ls .",
                env={"MOCK": "mocker"},
                cwd=pathlib.Path("/root"),
            ),
        )

        assert obj.run_compile_command()
        mockrun.assert_called_once_with(
            "echo 1",
            capture_output=False,
            check=False,
            cwd=None,
            encoding="utf-8",
            timeout=None,
            env=None,
            shell=True,
            text=True,
        )
        mockrun.reset_mock()

        assert obj.run() == ResultStatus.SUCCESS
        mockrun.assert_called_once_with(
            "ls .",
            capture_output=False,
            check=False,
            cwd=pathlib.Path("/root"),
            encoding="utf-8",
            timeout=None,
            env={"DEFAULT": "dd", "MOCK": "mocker"},
            shell=True,
            text=True,
        )

    def test_tempdir(self, mocker: MockerFixture):
        mocker.patch.dict(os.environ, {"DEFAULT": "dd"}, clear=True)
        mockrun = mocker.patch("subprocess.run", return_value=Return(0))

        mockmkdir = mocker.patch.object(pathlib.Path, "mkdir")

        obj = CommandVerification(
            name="name",
            compile="echo 1",
            command=ShellCommand(
                command="ls .",
                env={"MOCK": "mocker"},
                cwd=pathlib.Path("/root"),
            ),
            tempdir=pathlib.Path("/root/tmp"),
        )

        assert obj.run_compile_command()
        mockmkdir.assert_called_once_with(exist_ok=True, parents=True)
        mockrun.assert_called_once_with(
            "echo 1",
            capture_output=False,
            check=False,
            cwd=None,
            encoding="utf-8",
            timeout=None,
            env=None,
            shell=True,
            text=True,
        )
        mockmkdir.reset_mock()
        mockrun.reset_mock()

        assert obj.run() == ResultStatus.SUCCESS
        mockmkdir.assert_called_once_with(exist_ok=True, parents=True)
        mockrun.assert_called_once_with(
            "ls .",
            capture_output=False,
            check=False,
            cwd=pathlib.Path("/root"),
            encoding="utf-8",
            timeout=None,
            env={"DEFAULT": "dd", "MOCK": "mocker"},
            shell=True,
            text=True,
        )


def test_problem_verification_invalid_url():
    assert (
        ProblemVerification(
            problem="https://example.com/notfound", command="false"
        ).run(DataVerificationParams())
        == ResultStatus.FAILURE
    )


@pytest.mark.allow_mkdir
def test_local_problem_verification_tempdir(testtemp: pathlib.Path):
    tempdir = testtemp / "foo/bar/baz"
    assert not tempdir.is_dir()

    LocalProblemVerification(
        command="ls ~",
        input=pathlib.Path("/root/cases-dir"),
        tempdir=tempdir,
    ).run_compile_command()

    assert tempdir.is_dir()


def test_is_testdata_cached_default():
    assert ConstVerification(status=ResultStatus.SUCCESS).is_testdata_cached() is True
    assert CommandVerification(command="true").is_testdata_cached() is True
    assert (
        ProblemVerification(
            command="true", problem="https://example.com/notfound"
        ).is_testdata_cached()
        is True
    )
    assert (
        LocalProblemVerification(
            command="true", input=pathlib.Path("testcases")
        ).is_testdata_cached()
        is True
    )


@pytest.mark.parametrize("cached", [False, True])
def test_is_testdata_cached_library_checker(cached: bool, mocker: MockerFixture):
    mocker.patch(
        "competitive_verifier.oj.problem.LibraryCheckerProblem.is_testdata_cached",
        return_value=cached,
    )
    obj = ProblemVerification(
        command="true", problem="https://judge.yosupo.jp/problem/aplusb"
    )
    assert obj.is_testdata_cached() is cached
