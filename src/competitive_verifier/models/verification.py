import math
import subprocess
import time
from abc import ABC, abstractmethod
from typing import Annotated, Literal, Protocol

from pydantic import BaseModel, Field

from .path import ForcePosixPath
from .problem import TestCaseProvider
from .result import VerificationResult
from .result_status import ResultStatus
from .shell import ShellCommand, ShellCommandLike


class VerifcationTimeoutError(Exception):
    pass


def remaining_seconds(deadline: float) -> float | None:
    """Seconds left until ``deadline`` (a ``time.perf_counter()`` value).

    ``None`` if there is no deadline.
    """
    if math.isinf(deadline):
        return None
    return max(0.0, deadline - time.perf_counter())


def _exec_until(command: ShellCommandLike, *, deadline: float) -> bool:
    """Run the command and return whether it succeeded.

    Raises:
        VerifcationTimeoutError: If the command doesn't finish by ``deadline``.
    """
    try:
        return (
            ShellCommand.parse_command_like(command)
            .exec_command(text=True, timeout=remaining_seconds(deadline))
            .returncode
            == 0
        )
    except subprocess.TimeoutExpired as e:
        raise VerifcationTimeoutError from e


class VerificationParams(Protocol):
    default_tle: float | None
    default_mle: float | None


class BaseVerification(BaseModel, ABC):
    name: str | None = None

    @abstractmethod
    def run(
        self,
        params: VerificationParams | None = None,
        *,
        deadline: float = float("inf"),
    ) -> ResultStatus | VerificationResult: ...

    @abstractmethod
    def run_compile_command(
        self,
        params: VerificationParams | None = None,
        *,
        deadline: float = float("inf"),
    ) -> bool: ...

    @property
    def is_lightweight(self) -> bool:
        """The verification is lightweight."""
        return False

    @property
    def require_http_request(self) -> bool:
        """Whether this verification performs a download."""
        return False

    def is_testdata_cached(self) -> bool:
        """Whether the test data is present locally (best effort).

        Must not download anything (see ``TestCaseProvider.is_testdata_cached``).
        """
        return True

    def sync_testdata(self) -> None:
        """Fetch the latest upstream test data identity so ``testdata_hash`` reflects it.

        No-op unless the test data can change upstream (see
        ``TestCaseProvider.sync_testdata``).
        """

    def testdata_hash(self) -> str | None:
        """Digest identifying the verification's test data present in the local cache.

        Must not download anything. ``None`` if the test data is never expected to
        change, or it isn't downloaded yet (see ``TestCaseProvider.testdata_hash``).
        """
        return None


class ConstVerification(BaseVerification):
    type: Literal["const"] = "const"
    status: ResultStatus = Field(description="The pre-defined result.")
    """The pre-defined result.
    """

    @property
    def is_lightweight(self) -> bool:
        return True

    def run(
        self,
        params: VerificationParams | None = None,
        *,
        deadline: float = float("inf"),
    ) -> ResultStatus:
        return self.status

    def run_compile_command(
        self,
        params: VerificationParams | None = None,
        *,
        deadline: float = float("inf"),
    ) -> bool:
        return True


class CommandVerification(BaseVerification):
    type: Literal["command"] = "command"

    command: ShellCommandLike = Field(description="The shell command for verification.")
    """The shell command for verification.
    """
    compile: ShellCommandLike | None = Field(
        default=None,
        description="The shell command for compile.",
    )
    """The shell command for compile.
    """

    tempdir: ForcePosixPath | None = Field(
        default=None,
        description="The temporary directory for running verification.",
    )
    """The temporary directory for running verification.
    """

    def run(
        self,
        params: VerificationParams | None = None,
        *,
        deadline: float = float("inf"),
    ) -> ResultStatus:
        if self.tempdir:
            self.tempdir.mkdir(parents=True, exist_ok=True)
        if _exec_until(self.command, deadline=deadline):
            return ResultStatus.SUCCESS
        return ResultStatus.FAILURE

    def run_compile_command(
        self,
        params: VerificationParams | None = None,
        *,
        deadline: float = float("inf"),
    ) -> bool:
        if self.compile:
            if self.tempdir:
                self.tempdir.mkdir(parents=True, exist_ok=True)
            return _exec_until(self.compile, deadline=deadline)
        return True


class BaseProblemVerification(BaseVerification, ABC):
    command: ShellCommandLike = Field(description="The shell command for verification.")
    """The shell command for verification.
    """
    compile: ShellCommandLike | None = Field(
        default=None,
        description="The shell command for compile.",
    )
    """The shell command for compile.
    """

    error: float | None = Field(
        default=None,
        examples=[1e-9],
        description="The absolute or relative error to be considered as correct.",
    )
    """The absolute or relative error to be considered as correct.
    """
    tle: float | None = Field(
        default=None,
        examples=[10],
        description="The TLE time in seconds.",
    )
    """The TLE time in seconds.
    """
    mle: float | None = Field(
        default=None,
        examples=[64],
        description="The MLE memory size in megabytes.",
    )
    """The MLE memory size in megabytes.
    """

    @abstractmethod
    def _problem(self) -> TestCaseProvider | None: ...

    @property
    def require_http_request(self) -> bool:
        problem = self._problem()
        return problem is not None and problem.require_http_request

    def is_testdata_cached(self) -> bool:
        problem = self._problem()
        return problem is None or problem.is_testdata_cached()

    def sync_testdata(self) -> None:
        problem = self._problem()
        if problem is not None:
            problem.sync_testdata()

    def testdata_hash(self) -> str | None:
        problem = self._problem()
        if problem is None:
            return None
        return problem.testdata_hash()

    def run(
        self,
        params: VerificationParams | None = None,
        *,
        deadline: float = float("inf"),
    ) -> VerificationResult | ResultStatus:
        from competitive_verifier import oj  # noqa: PLC0415

        if not params:
            raise ValueError("ProblemVerification.run requires VerificationParams")

        problem = self._problem()
        if not problem:
            return ResultStatus.FAILURE

        c = ShellCommand.parse_command_like(self.command)
        result = oj.test(
            problem=problem,
            command=c.command,
            env=c.env,
            tle=self.tle or params.default_tle,
            error=self.error,
            mle=self.mle or params.default_mle,
            deadline=deadline,
        )
        result.verification_name = self.name
        return result

    def run_compile_command(
        self,
        params: VerificationParams | None = None,
        *,
        deadline: float = float("inf"),
    ) -> bool:
        if self.compile:
            return _exec_until(self.compile, deadline=deadline)
        return True


class ProblemVerification(BaseProblemVerification):
    type: Literal["problem"] = "problem"

    problem: str = Field(
        description="The URL of problem.",
    )
    """
    problem: URL of problem
    """

    def _problem(self) -> TestCaseProvider | None:
        # circular dependency
        from competitive_verifier.oj import problem_from_url  # noqa: PLC0415

        return problem_from_url(self.problem)


class LocalProblemVerification(BaseProblemVerification):
    type: Literal["local"] = "local"

    input: ForcePosixPath = Field(
        description="The file path of testcases.",
    )
    """
    input: file path of testcases
    """

    tempdir: ForcePosixPath | None = Field(
        default=None,
        description="The temporary directory for running verification.",
    )
    """The temporary directory for running verification.
    """

    def _problem(self) -> TestCaseProvider | None:
        # circular dependency
        from competitive_verifier.oj import LocalProblem  # noqa: PLC0415

        return LocalProblem(self.input)

    def run_compile_command(
        self,
        params: VerificationParams | None = None,
        *,
        deadline: float = float("inf"),
    ) -> bool:
        if self.tempdir is not None:
            self.tempdir.mkdir(parents=True, exist_ok=True)

        return super().run_compile_command(params, deadline=deadline)


Verification = Annotated[
    ConstVerification
    | CommandVerification
    | ProblemVerification
    | LocalProblemVerification,
    Field(discriminator="type"),
]
