from datetime import datetime, timedelta, timezone
import pathlib

import pytest

from competitive_verifier.documents.config import ConfigYaml
from competitive_verifier.documents.front_matter import FrontMatter, Markdown
from competitive_verifier.documents.render import PageRenderJob, SourceCodeStat
from competitive_verifier.documents.render_data import StatusIcon
from competitive_verifier.models.file import VerificationFile, VerificationInput
from competitive_verifier.models.result import FileResult, VerificationResult, VerifyCommandResult

job = PageRenderJob(
    source_path=pathlib.Path("awk/aplusb.test.awk"),
    group_dir=pathlib.Path("awk"),
    markdown=Markdown(
        front_matter=FrontMatter(
            documentation_of="awk/aplusb.test.awk",
        ),
        content=b"# content",
    ),
    stat=SourceCodeStat(
        path=pathlib.Path("awk/aplusb.awk"),
        is_verification=True,
        verification_status=StatusIcon.TEST_WRONG_ANSWER,
        file_input=VerificationFile(
            dependencies={pathlib.Path("awk/aplusb.awk")},
            verification=[],
            document_attributes={"TITLE": "MyTest"},
            additonal_sources=[],
        ),
        timestamp=datetime.fromtimestamp(
            1500000000,
            tz=timezone(timedelta(days=-1, seconds=61200)),
        ),
        depends_on={pathlib.Path("awk/aplusb.awk")},
        required_by=set(),
        verified_with=set(),
        verification_results=[],
    ),
    verifications=VerificationInput(files={}),
    result=VerifyCommandResult(
        total_seconds=1.2,
        files={
            pathlib.Path("awk/aplusb.test.awk"): FileResult(
                newest=True,
                verifications=[
                    VerificationResult(testcases=[]),
                ],
            ),
        },
    ),
    config=ConfigYaml(),
    page_jobs={},
)


@pytest.mark.allow_mkdir
@pytest.mark.parametrize(("order", "expected"), [("env", 0), ("name", 1)])
def ttest_cases_order_env(
    monkeypatch: pytest.MonkeyPatch,
    testtemp: pathlib.Path,
    order: str,
    expected: int,
):
    monkeypatch.chdir(testtemp)
