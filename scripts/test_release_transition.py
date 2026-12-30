"""Offline regression checks for the accepted release used by Pages."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build_pages_artifact import RELEASES_URL, checked_release_url, render_release_link
from fetch_release_assets import SOURCE_REPOSITORY
from validate_release_assets import LEGACY_RELEASE, ValidationError, validate_st_barbara


def metadata(tag="ja-localization-accepted-20261230", commit="a" * 40):
    return {
        "source_repository": SOURCE_REPOSITORY,
        "source_commit": commit,
        "accepted_tag": tag,
        "release_url": f"{RELEASES_URL}/tag/{tag}",
    }


def saint(year, body):
    return {
        "DTSTART": [f"{year}1204"],
        "SUMMARY": ["› 聖バルバラ"],
        "DESCRIPTION": [body + r"\n\n英語の解説"],
    }


class ReleaseTransitionTests(unittest.TestCase):
    def test_links_follow_the_build_in_both_directions(self):
        root = Path(__file__).resolve().parent.parent
        with TemporaryDirectory() as tmp:
            for m in (metadata(*LEGACY_RELEASE), metadata(), metadata(*LEGACY_RELEASE)):
                target = checked_release_url(m, m["accepted_tag"])
                for name in ("index.html", "calendar/index.html"):
                    dest = Path(tmp) / name
                    render_release_link(root / name, dest, target)
                    page = dest.read_text(encoding="utf-8")
                    self.assertEqual(page.count(f'<a href="{target}">'), 1)
                    self.assertEqual(page.count(RELEASES_URL), 1)

    def test_reject_inconsistent_metadata(self):
        m = metadata()
        for key, value in (("accepted_tag", LEGACY_RELEASE[0]),
                           ("release_url", RELEASES_URL),
                           ("source_repository", "other/repo")):
            with self.assertRaises(ValidationError):
                checked_release_url({**m, key: value}, m["accepted_tag"])

    def test_st_barbara_matches_the_release_and_weekday(self):
        normal = r"記念\n典礼色は赤です。"
        omitted = "今年は主日に当たるため、聖バルバラの記念はありません。"
        for m in (metadata(*LEGACY_RELEASE), metadata()):
            for year in range(2024, 2035):
                skip = year == 2033 and m["accepted_tag"] != LEGACY_RELEASE[0]
                good, bad = (omitted, normal) if skip else (normal, omitted)
                event = saint(year, good)
                validate_st_barbara([event], year, m)
                for events in ([], [event, event], [saint(year, bad)]):
                    with self.assertRaises(ValidationError):
                        validate_st_barbara(events, year, m)

    def test_legacy_exception_requires_both_tag_and_commit(self):
        for m in (metadata(LEGACY_RELEASE[0]), metadata(commit=LEGACY_RELEASE[1])):
            with self.assertRaises(ValidationError):
                validate_st_barbara([saint(2033, r"記念\n典礼色は赤です。")], 2033, m)


if __name__ == "__main__":
    unittest.main()
