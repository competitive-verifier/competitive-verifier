import datetime
import hashlib
import pathlib
import time
from abc import ABC, abstractmethod
from collections.abc import Iterable
from functools import cached_property
from logging import getLogger
from typing import Literal

from competitive_verifier import git, log
from competitive_verifier.download import download_files as run_download
from competitive_verifier.models import (
    FileResult,
    ResultStatus,
    VerifcationTimeoutError,
    Verification,
    VerificationFile,
    VerificationInput,
    VerificationResult,
    VerifyCommandResult,
)
from competitive_verifier.resource import try_ulimit_stack
from competitive_verifier.verify.split_state import SplitState

logger = getLogger(__name__)


def _now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc).astimezone()


def content_hash(files: Iterable[pathlib.Path]) -> str | None:
    """Digest of the paths and contents of ``files``, independent of their order.

    ``None`` if any file can't be read.
    """
    digest = hashlib.sha256()
    for file in sorted(files):
        try:
            content = file.read_bytes()
        except OSError:
            return None
        digest.update(file.as_posix().encode())
        digest.update(b"\0")
        digest.update(content)
        digest.update(b"\0")
    return digest.hexdigest()


ChangeDetection = Literal["timestamp", "hash"]


class InputContainer(ABC):
    verifications: VerificationInput
    verification_time: datetime.datetime
    prev_result: VerifyCommandResult | None
    change_detection: ChangeDetection
    split_state: SplitState | None
    download: bool

    def __init__(
        self,
        *,
        verifications: VerificationInput,
        verification_time: datetime.datetime,
        prev_result: VerifyCommandResult | None,
        split_state: SplitState | None,
        download: bool = True,
        change_detection: ChangeDetection = "timestamp",
    ) -> None:
        self.verifications = verifications
        self.verification_time = verification_time
        self.prev_result = prev_result
        self.change_detection = change_detection
        self.split_state = split_state
        self.download = download

    @abstractmethod
    def get_file_timestamp(self, path: pathlib.Path) -> datetime.datetime: ...

    def file_content_hash(self, path: pathlib.Path) -> str | None:
        """Digest of the file and its transitive dependencies.

        ``None`` if any dependency is missing.
        """
        if path not in self.verifications.files:
            return None
        return content_hash(self.verifications.transitive_depends_on[path])

    def file_testdata_hash(self, path: pathlib.Path) -> str | None:
        """Digest of the test data of the file's verifications.

        ``None`` if the test data of any verification can't be identified.
        """
        f = self.verifications.files.get(path)
        if f is None:
            return None
        digest = hashlib.sha256()
        for v in f.verification_list:
            testdata_hash = v.testdata_hash()
            if testdata_hash is None:
                return None
            digest.update(testdata_hash.encode())
            digest.update(b"\0")
        return digest.hexdigest()

    def file_need_verification(
        self,
        path: pathlib.Path,
        file_result: FileResult,
    ) -> bool:
        if not path.exists():
            return False
        if self.change_detection == "timestamp":
            reason = file_result.need_verification(
                base_time=min(self.verification_time, self.get_file_timestamp(path)),
                testdata_hash=self.file_testdata_hash(path),
            )
        elif self.change_detection == "hash":
            reason = file_result.need_verification(
                content_hash=self.file_content_hash(path),
                testdata_hash=self.file_testdata_hash(path),
            )
        else:
            raise AssertionError(f"Unknown change_detection: {self.change_detection}")
        if reason:
            logger.info("%s needs verification: %s", path, reason.value)
        else:
            logger.info("%s doesn't need verification: %s", path, reason.value)
        return bool(reason)

    @cached_property
    def verification_files(self) -> dict[pathlib.Path, VerificationFile]:
        """List of verification files."""
        return {
            p: f for p, f in self.verifications.files.items() if f.is_verification()
        }

    @cached_property
    def skippable_verification_files(self) -> dict[pathlib.Path, VerificationFile]:
        return {
            p: f
            for p, f in self.verification_files.items()
            if f.is_lightweight_verification()
        }

    @cached_property
    def remaining_verification_files(self) -> dict[pathlib.Path, VerificationFile]:
        """List of verification files that have not yet been verified."""
        verification_files = {
            p: f
            for p, f in self.verification_files.items()
            if p not in self.skippable_verification_files
        }

        if self.prev_result is None:
            return verification_files

        not_updated_files = {
            k
            for k, v in self.verifications.filterd_files(self.prev_result.files)
            if not self.file_need_verification(k, v)
        }
        return {
            p: f for p, f in verification_files.items() if p not in not_updated_files
        }

    @cached_property
    def current_verification_files(self) -> dict[pathlib.Path, VerificationFile]:
        """List of verification files that self should verify.

        if ``split_state`` is None the property is ``remaining_verification_files``;

        else ``split_state.split(remaining_verification_files)``.
        """
        if self.split_state is None or self.split_state.size <= 1:
            return self.remaining_verification_files

        lst = [(p, f) for p, f in self.remaining_verification_files.items()]
        lst.sort(key=lambda tup: tup[0])

        web: list[tuple[pathlib.Path, VerificationFile]] = []
        lib: list[tuple[pathlib.Path, VerificationFile]] = []
        if self.download:
            for p, f in lst:
                if f.is_http_request_verification():
                    web.append((p, f))
                else:
                    lib.append((p, f))
        else:
            lib = lst

        # Do not run AOJProblem and YukicoderProblem in parallel to avoid putting unnecessary load on their servers.
        return dict(self.split_state.split(lib, head=web))


class BaseVerifier(InputContainer):
    timeout: float
    default_tle: float | None
    default_mle: float | None
    split_state: SplitState | None

    _result: VerifyCommandResult | None

    def __init__(
        self,
        verifications: VerificationInput,
        *,
        timeout: float,
        default_tle: float | None,
        default_mle: float | None,
        prev_result: VerifyCommandResult | None,
        split_state: SplitState | None,
        download: bool = True,
        verification_time: datetime.datetime | None = None,
        change_detection: ChangeDetection = "timestamp",
    ) -> None:
        super().__init__(
            verifications=verifications,
            verification_time=verification_time or _now(),
            prev_result=prev_result,
            split_state=split_state,
            download=download,
            change_detection=change_detection,
        )
        self._input = verifications
        self.timeout = timeout
        self.default_tle = default_tle
        self.default_mle = default_mle
        self._result = None

    @property
    def is_first(self) -> bool:
        if not self.split_state:
            return True
        return self.split_state.index == 0

    def _enumerate_verifications(
        self,
        p: pathlib.Path,
        f: VerificationFile,
        *,
        deadline: float,
    ) -> list[VerificationResult]:
        logger.debug("%r", f)
        verifications = list[VerificationResult]()
        try:
            if time.perf_counter() > deadline:
                raise VerifcationTimeoutError  # noqa: TRY301
            if self.download:
                run_download(f, check=True, group_log=False)
            else:
                for v in f.verification_list:
                    if not v.is_testdata_cached():
                        raise RuntimeError(  # noqa: TRY301
                            f"The test data of {v} is not downloaded."
                            " Run `competitive-verifier download`."
                        )
        except VerifcationTimeoutError:
            verifications.append(
                self.create_command_result(ResultStatus.SKIPPED, time.perf_counter())
            )
            logger.warning("Skip[Timeout]: %s", p)
            return verifications
        except BaseException:
            verifications.append(
                self.create_command_result(ResultStatus.FAILURE, time.perf_counter())
            )
            logger.exception(
                "Failed to download: %s",
                f.verification,
                extra={"github": log.GitHubMessageParams()},
            )
            return verifications

        for ve in f.verification_list:
            logger.debug("command=%r", ve)
            prev_time = time.perf_counter()
            try:
                if prev_time > deadline:
                    raise VerifcationTimeoutError  # noqa: TRY301

                rs, error_message = self.run_verification(ve, deadline=deadline)
                if error_message:
                    logger.error(
                        "%s: %s, verification=%s",
                        error_message,
                        p,
                        ve.model_dump_json(exclude_unset=True),
                        extra={"github": log.GitHubMessageParams(file=p)},
                    )
                verifications.append(
                    self.create_command_result(rs, prev_time, name=ve.name)
                )
            except VerifcationTimeoutError:
                logger.warning("Skip[Timeout]: %s, %r", p, ve)
                verifications.append(
                    self.create_command_result(
                        ResultStatus.SKIPPED,
                        prev_time,
                        name=ve.name,
                    )
                )
            except BaseException:
                logger.exception(
                    "Failed to verify: %s, %r",
                    p,
                    ve,
                    extra={"github": log.GitHubMessageParams()},
                )
                verifications.append(
                    self.create_command_result(
                        ResultStatus.FAILURE,
                        prev_time,
                        name=ve.name,
                    )
                )
        return verifications

    def verify(self) -> VerifyCommandResult:
        start_time = time.perf_counter()
        deadline = start_time + self.timeout

        if self.download:
            self.sync_testdata()

        with log.group("current_verification_files"):
            current_verification_files = self.current_verification_files
            logger.info(
                "current_verification_files: %s",
                " ".join(p.as_posix() for p in current_verification_files),
            )
        try_ulimit_stack()

        file_results: dict[pathlib.Path, FileResult] = (
            {
                k: v.model_copy(update={"newest": False})
                for k, v in self.verifications.filterd_files(self.prev_result.files)
                if k.exists()
            }
            if self.prev_result
            else {}
        )

        for p, f in current_verification_files.items():
            with log.group(f"Verify: {p.as_posix()}"):
                file_results[p] = FileResult(
                    verifications=self._enumerate_verifications(
                        p,
                        f,
                        deadline=deadline,
                    ),
                    content_hash=self.file_content_hash(p),
                    testdata_hash=self.file_testdata_hash(p),
                )

        sippable_file_results = self.skippable_results()
        self._result = VerifyCommandResult(
            total_seconds=time.perf_counter() - start_time,
            files=file_results | sippable_file_results,
        )
        return self._result

    def run_verification(
        self,
        verification: Verification,
        *,
        deadline: float = float("inf"),
    ) -> tuple[ResultStatus | VerificationResult, str | None]:
        """Run verification.

        Returns:
            tuple[ResultStatus, Optional[str]]: (Result, error_message)
        """
        if not verification.run_compile_command(deadline=deadline):
            return ResultStatus.FAILURE, "Failed to compile"

        if time.perf_counter() > deadline:
            raise VerifcationTimeoutError

        rs = verification.run(self, deadline=deadline)

        if rs.status != ResultStatus.SUCCESS:
            return rs, "Failed to test"
        return rs, None

    def sync_testdata(self) -> None:
        """Sync the test data sources so ``file_testdata_hash`` reflects upstream."""
        for f in self.verification_files.values():
            for v in f.verification_list:
                v.sync_testdata()

    def skippable_results(self) -> dict[pathlib.Path, FileResult]:
        """Run skippable verification."""
        results = dict[pathlib.Path, FileResult]()
        if self.is_first:
            for p, f in self.skippable_verification_files.items():
                logger.info("Start skippable: %s", p)
                verifications = list[VerificationResult]()
                prev_time = time.perf_counter()

                for v in f.verification_list:
                    rs = self.run_verification(v)[0]
                    verifications.append(
                        self.create_command_result(rs, prev_time, name=v.name)
                    )
                results[p] = FileResult(
                    verifications=verifications,
                    content_hash=self.file_content_hash(p),
                    testdata_hash=self.file_testdata_hash(p),
                    newest=True,
                )
        return results

    def create_command_result(
        self,
        status_or_result: ResultStatus | VerificationResult,
        prev_time: float,
        *,
        name: str | None = None,
    ) -> VerificationResult:
        if isinstance(status_or_result, VerificationResult):
            return status_or_result

        elapsed = time.perf_counter() - prev_time
        return VerificationResult(
            verification_name=name,
            status=status_or_result,
            elapsed=elapsed,
            last_execution_time=self.verification_time,
        )


class Verifier(BaseVerifier):
    use_git_timestamp: bool

    def __init__(
        self,
        verifications: VerificationInput,
        *,
        timeout: float,
        default_tle: float | None,
        default_mle: float | None,
        prev_result: VerifyCommandResult | None,
        split_state: SplitState | None,
        download: bool = True,
        verification_time: datetime.datetime | None = None,
        change_detection: ChangeDetection = "timestamp",
        use_git_timestamp: bool,
    ) -> None:
        super().__init__(
            verifications=verifications,
            verification_time=verification_time or _now(),
            prev_result=prev_result,
            split_state=split_state,
            change_detection=change_detection,
            download=download,
            timeout=timeout,
            default_tle=default_tle,
            default_mle=default_mle,
        )
        self.use_git_timestamp = use_git_timestamp

    def get_file_timestamp(self, path: pathlib.Path) -> datetime.datetime:
        dependicies = self.verifications.transitive_depends_on[path]

        if self.use_git_timestamp:
            return git.get_commit_time(dependicies)

        timestamp = max(x.stat().st_mtime for x in dependicies)
        system_local_timezone = _now().tzinfo

        # microsecond=0 is required because it's erased in git commit
        return datetime.datetime.fromtimestamp(
            timestamp, tz=system_local_timezone
        ).replace(microsecond=0)
