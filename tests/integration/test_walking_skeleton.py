"""Integration test for the Walking Skeleton CLI execution."""

from pathlib import Path

import pytest

from esologs.cli import main

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures"
SAMPLE_FIXTURE_PATH = FIXTURES_DIR / "vcr_sample_events.json"


def test_walking_skeleton_cli_major_vulnerability_target_1(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """End-to-end execution of CLI on synthetic fixture for Target 1 and Major Vulnerability."""
    exit_code = main(
        [
            "--fixture",
            str(SAMPLE_FIXTURE_PATH),
            "--ability",
            "106050",
            "--target",
            "1",
        ]
    )

    assert exit_code == 0
    captured = capsys.readouterr()
    output = captured.out

    # Assert essential metrics are displayed accurately in the formatted output
    assert "106050" in output
    assert "Major Vulnerability" in output
    assert "60.00s" in output or "60000" in output
    assert "24.00s" in output or "24000" in output
    assert "40.00%" in output


def test_walking_skeleton_cli_all_targets(capsys: pytest.CaptureFixture[str]) -> None:
    """End-to-end execution without specifying --target calculates combined uptime across
    targets.
    """
    exit_code = main(
        [
            "--fixture",
            str(SAMPLE_FIXTURE_PATH),
            "--ability",
            "106050",
        ]
    )

    assert exit_code == 0
    captured = capsys.readouterr()
    output = captured.out

    # Active duration is 26.00s (26000 ms), uptime is 43.33%
    assert "106050" in output
    assert "26.00s" in output or "26000" in output
    assert "43.33%" in output


def test_walking_skeleton_cli_non_matching_ability(capsys: pytest.CaptureFixture[str]) -> None:
    """Running CLI with an ability not present in fixture yields 0.00% uptime without error."""
    exit_code = main(
        [
            "--fixture",
            str(SAMPLE_FIXTURE_PATH),
            "--ability",
            "999999",
        ]
    )

    assert exit_code == 0
    captured = capsys.readouterr()
    output = captured.out

    assert "999999" in output
    assert "0.00s" in output or "0 ms" in output
    assert "0.00%" in output


def test_walking_skeleton_cli_invalid_fixture_path(capsys: pytest.CaptureFixture[str]) -> None:
    """Running CLI with a non-existent fixture file reports error and returns non-zero code."""
    exit_code = main(
        [
            "--fixture",
            "non_existent_file.json",
            "--ability",
            "106050",
        ]
    )

    assert exit_code != 0
    captured = capsys.readouterr()
    assert "Error" in captured.err or "Error" in captured.out
