import shutil
from typing import Any

from .integration_data import IntegrationData


class RustWithoutConfigData(IntegrationData):
    def check_envinronment(self) -> bool:
        return bool(shutil.which("rustc"))

    @classmethod
    def input_name(cls) -> str:
        return "RustData"

    def expected_verify_json(self) -> dict[str, Any]:
        return {
            "files": {
                "src/math/aplusb.rs": {
                    "additonal_sources": [],
                    "dependencies": ["src/lib.rs", "src/math.rs", "src/math/aplusb.rs"],
                    "document_attributes": {"links": []},
                    "verification": [],
                },
                "src/math.rs": {
                    "additonal_sources": [],
                    "dependencies": ["src/lib.rs", "src/math.rs", "src/math/aplusb.rs"],
                    "document_attributes": {"links": []},
                    "verification": [],
                },
                "crates/helloworld/hello/src/lib.rs": {
                    "additonal_sources": [],
                    "dependencies": ["crates/helloworld/hello/src/lib.rs"],
                    "document_attributes": {"links": []},
                    "verification": [],
                },
                "crates/helloworld/world/src/lib.rs": {
                    "additonal_sources": [],
                    "dependencies": ["crates/helloworld/world/src/lib.rs"],
                    "document_attributes": {"links": []},
                    "verification": [],
                },
                "crates/io/input/src/lib.rs": {
                    "additonal_sources": [],
                    "dependencies": [
                        "crates/io/input/src/lib.rs",
                        "crates/io/scanner/src/lib.rs",
                    ],
                    "document_attributes": {"links": []},
                    "verification": [],
                },
                "crates/io/scanner/src/lib.rs": {
                    "additonal_sources": [],
                    "dependencies": ["crates/io/scanner/src/lib.rs"],
                    "document_attributes": {"links": []},
                    "verification": [],
                },
                "src/lib.rs": {
                    "additonal_sources": [],
                    "dependencies": [
                        "crates/helloworld/hello/src/lib.rs",
                        "crates/helloworld/world/src/lib.rs",
                        "crates/io/input/src/lib.rs",
                        "crates/io/scanner/src/lib.rs",
                        "src/lib.rs",
                        "src/math.rs",
                        "src/math/aplusb.rs",
                    ],
                    "document_attributes": {"links": []},
                    "verification": [],
                },
                "verification/src/bin/aizu-online-judge-itp1-1-a.rs": {
                    "additonal_sources": [],
                    "dependencies": [
                        "crates/helloworld/hello/src/lib.rs",
                        "crates/helloworld/world/src/lib.rs",
                        "crates/io/input/src/lib.rs",
                        "verification/src/bin/aizu-online-judge-itp1-1-a.rs",
                    ],
                    "document_attributes": {
                        "PROBLEM": "https://judge.u-aizu.ac.jp/onlinejudge/description.jsp?id=ITP1_1_A",
                        "links": [
                            "https://judge.u-aizu.ac.jp/onlinejudge/description.jsp?id=ITP1_1_A"
                        ],
                    },
                    "verification": [
                        {
                            "command": str(
                                self.targets_path
                                / "target/release/aizu-online-judge-itp1-1-a"
                            ),
                            "compile": {
                                "command": [
                                    "cargo",
                                    "build",
                                    "--release",
                                    "--bin",
                                    "aizu-online-judge-itp1-1-a",
                                ],
                                "cwd": str(self.targets_path / "verification/src/bin"),
                            },
                            "name": "Rust",
                            "problem": "https://judge.u-aizu.ac.jp/onlinejudge/description.jsp?id=ITP1_1_A",
                            "type": "problem",
                        }
                    ],
                },
                "examples/library-checker-aplusb.rs": {
                    "additonal_sources": [],
                    "dependencies": [
                        "crates/helloworld/hello/src/lib.rs",
                        "crates/helloworld/world/src/lib.rs",
                        "crates/io/input/src/lib.rs",
                        "crates/io/scanner/src/lib.rs",
                        "examples/library-checker-aplusb.rs",
                        "src/lib.rs",
                        "src/math.rs",
                        "src/math/aplusb.rs",
                    ],
                    "document_attributes": {
                        "PROBLEM": "https://judge.yosupo.jp/problem/aplusb",
                        "links": ["https://judge.yosupo.jp/problem/aplusb"],
                    },
                    "verification": [
                        {
                            "command": str(
                                self.targets_path
                                / "target/release/examples/library-checker-aplusb"
                            ),
                            "compile": {
                                "command": [
                                    "cargo",
                                    "build",
                                    "--release",
                                    "--example",
                                    "library-checker-aplusb",
                                ],
                                "cwd": str(self.targets_path / "examples"),
                            },
                            "name": "Rust",
                            "problem": "https://judge.yosupo.jp/problem/aplusb",
                            "type": "problem",
                        }
                    ],
                },
            },
        }

    def expected_verify_result(self) -> dict[str, Any]:
        return {
            "files": {
                "verification/src/bin/aizu-online-judge-itp1-1-a.rs": {
                    "content_hash": "1133230e2946eba25835cd40cd37b4fc",
                    "newest": True,
                    "verifications": [
                        {
                            "elapsed": 3414.0,
                            "heaviest": 369.0,
                            "last_execution_time": "2046-08-15T20:50:50.570000-05:00",
                            "slowest": 341.0,
                            "status": "success",
                            "testcases": [
                                {
                                    "elapsed": 7.94,
                                    "memory": 5.09,
                                    "name": "judge_data",
                                    "status": "AC",
                                }
                            ],
                            "verification_name": "Rust",
                        }
                    ],
                },
                "examples/library-checker-aplusb.rs": {
                    "content_hash": "087b951af131aff5c2fc52ddba27e3b6",
                    "testdata_hash": "8c717aa77a0e9b7d17bb034758714dc1",
                    "newest": True,
                    "verifications": [
                        {
                            "elapsed": 7179.0,
                            "heaviest": 434.0,
                            "last_execution_time": "1987-07-15T22:39:20.640000+02:00",
                            "slowest": 717.0,
                            "status": "success",
                            "testcases": [
                                {
                                    "elapsed": 2.14,
                                    "memory": 81.97,
                                    "name": "example_00",
                                    "status": "AC",
                                },
                                {
                                    "elapsed": 7.76,
                                    "memory": 94.34,
                                    "name": "example_01",
                                    "status": "AC",
                                },
                                {
                                    "elapsed": 2.36,
                                    "memory": 45.93,
                                    "name": "random_00",
                                    "status": "AC",
                                },
                                {
                                    "elapsed": 2.19,
                                    "memory": 81.58,
                                    "name": "random_01",
                                    "status": "AC",
                                },
                                {
                                    "elapsed": 6.21,
                                    "memory": 56.99,
                                    "name": "random_02",
                                    "status": "AC",
                                },
                                {
                                    "elapsed": 6.2,
                                    "memory": 96.52,
                                    "name": "random_03",
                                    "status": "AC",
                                },
                                {
                                    "elapsed": 6.23,
                                    "memory": 15.36,
                                    "name": "random_04",
                                    "status": "AC",
                                },
                                {
                                    "elapsed": 1.14,
                                    "memory": 74.31,
                                    "name": "random_05",
                                    "status": "AC",
                                },
                                {
                                    "elapsed": 6.7,
                                    "memory": 61.13,
                                    "name": "random_06",
                                    "status": "AC",
                                },
                                {
                                    "elapsed": 0.86,
                                    "memory": 18.03,
                                    "name": "random_07",
                                    "status": "AC",
                                },
                                {
                                    "elapsed": 1.25,
                                    "memory": 22.55,
                                    "name": "random_08",
                                    "status": "AC",
                                },
                                {
                                    "elapsed": 5.97,
                                    "memory": 22.11,
                                    "name": "random_09",
                                    "status": "AC",
                                },
                            ],
                            "verification_name": "Rust",
                        }
                    ],
                },
            },
            "total_seconds": 2547.12,
        }
