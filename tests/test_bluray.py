# Copyright (C) 2026 Michael Stone
# SPDX-License-Identifier: GPL-2.0-or-later
import contextlib
import io
import json
from pathlib import Path
import runpy
import shutil
from struct import pack
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

BLURAY = Path(__file__).resolve().parents[1] / "scripts" / "bluray-archive"
module = runpy.run_path(str(BLURAY))
extract = module["extract"]
verify = module["verify"]
completeness = module["completeness"]
source_details = module["source_details"]
globals_ = extract.__globals__


def synthetic_mpls(clip_id):
    # One 10-second play item, one video stream, and a chapter at the start.
    def block(data, width=4):
        return len(data).to_bytes(width, "big") + data

    stream_table = block(b"\x00\x00\x01" + bytes(11) + b"\x03\x01\x10\x11\x02\x1b\x61", 2)
    item = clip_id.encode("ascii") + b"M2TS" + pack(">HBII", 1, 0, 0, 450000) + bytes(12)
    application = block(bytes(14))
    playlist = block(pack(">HHH", 0, 1, 0) + block(item + stream_table, 2))
    marks = block(pack(">HBBHIHI", 1, 0, 1, 0, 0, 0xffff, 0))
    return (b"MPLS0200" + pack(">II", 40 + len(application), 40 + len(application) + len(playlist))
            + bytes(24) + application + playlist + marks)


class BluRayTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / "disc.iso"
        self.source.write_bytes(b"disc")
        self.identity = source_details(self.source)[1]
        self.out = self.root / "archive"
        self.out.mkdir()
        self.playlist = {"id": 1, "duration": 10, "angles": 1, "chapters": [0, 5],
                         "clips": [{"id": "00001", "still_mode": 0,
                                    "interactive_graphics": 0, "secondary_audio": 0,
                                    "secondary_video": 0, "streams": [
                                        {"type": "video", "pid": 4113, "coding": 2}]}]}
        self.media = {"format": {"duration": "10.01"},
                      "chapters": [{"start_time": "0"}, {"start_time": "5"}],
                      "streams": [{"codec_type": "video", "codec_name": "mpeg2video"}]}

    def ffmpeg(self, command, **kwargs):
        Path(command[-1]).write_bytes(b"complete")
        return subprocess.CompletedProcess(command, 0)

    def verify(self, playlists):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            status = verify(self.source, self.out, self.identity, playlists, {})
        path = Path(output.getvalue().strip().removeprefix("Verification result: "))
        return status, json.loads(path.read_text())

    def test_complete_resume_missing_unexpected_and_modified(self):
        with patch.dict(globals_, {"probe": lambda path: self.media, "check_packet_timestamps": lambda path: None}), \
             patch.object(subprocess, "run", side_effect=self.ffmpeg) as ffmpeg:
            self.assertEqual(extract(self.source, self.out, self.identity, {1: self.playlist}), 0)
            self.assertEqual(extract(self.source, self.out, self.identity, {1: self.playlist}), 0)
            self.assertEqual(ffmpeg.call_count, 1)
            self.assertEqual(self.verify({1: self.playlist})[0], 0)
            path = self.out / "titles/playlist_00001.mkv"
            path.write_bytes(b"changed")
            status, report = self.verify({1: self.playlist, 2: dict(self.playlist, id=2)})
            self.assertEqual(status, 1)
            self.assertEqual(report["summary"]["failed"], 2)
            path.unlink()
            (self.out / "titles/playlist_99999.mkv").write_bytes(b"extra")
            _, report = self.verify({1: self.playlist})
            self.assertEqual(report["summary"]["failed"], 2)

    def test_fingerprint_progress_reports_iso_and_bdmv_bytes(self):
        class Reporter:
            def __init__(self):
                self.events = []
            def fingerprint(self, processed, total, path, final=False):
                self.events.append((processed, total, str(path), final))

        reporter = Reporter()
        _, identity = source_details(self.source, reporter)
        self.assertEqual(identity["sha256"], source_details(self.source)[1]["sha256"])
        self.assertEqual(reporter.events[-1], (4, 4, "disc.iso", True))

        bdmv = self.root / "directory" / "BDMV"
        (bdmv / "STREAM").mkdir(parents=True)
        (bdmv / "index.bdmv").write_bytes(b"abc")
        (bdmv / "STREAM" / "00000.m2ts").write_bytes(b"defgh")
        reporter = Reporter()
        _, identity = source_details(bdmv.parent, reporter)
        self.assertEqual(sum(len(item["sha256"]) for item in identity["files"]), 128)
        self.assertEqual(reporter.events[-1], (8, 8, "BDMV/index.bdmv", True))

    def test_noninteractive_ffmpeg_status_is_logged(self):
        stream = io.StringIO()
        with contextlib.redirect_stderr(stream), \
             patch.dict(globals_, {"Progress": lambda: module["Progress"](stream, interactive=False),
                                   "probe": lambda path: self.media,
                                   "check_packet_timestamps": lambda path: None}), \
             patch.object(subprocess, "run", side_effect=self.ffmpeg):
            self.assertEqual(extract(self.source, self.out, self.identity, {1: self.playlist}), 0)
        text = (self.out / "logs/playlist_00001.log").read_text()
        self.assertIn("=== FFmpeg command ===", text)
        self.assertIn("FFmpeg started", stream.getvalue())
        self.assertIn("FFmpeg completed", stream.getvalue())

    def test_interactive_ffmpeg_failure_does_not_report_completion(self):
        command = [sys.executable, "-c",
                   "import os, sys; fd = sys.argv[sys.argv.index('-progress') + 1]; "
                   "os.write(int(fd.split(':')[1]), b'progress=end\\n'); sys.exit(1)",
                   "-nostdin"]
        with io.TextIOWrapper(io.BytesIO(), encoding="utf-8") as stream, \
             contextlib.redirect_stderr(stream), \
             patch.dict(globals_, {"Progress": lambda: module["Progress"](stream, interactive=True)}):
            result = module["run_ffmpeg"](command, self.out / "failure.log", "playlist", 10)
            self.assertEqual(result.returncode, 1)
            text = stream.buffer.getvalue().decode()
            self.assertIn("FFmpeg failed (1)", text)
            self.assertNotIn("✓", text)

    def test_prefixed_playlist_extraction_verifies_and_resumes(self):
        with patch.dict(globals_, {"probe": lambda path: self.media, "check_packet_timestamps": lambda path: None}), \
             patch.object(subprocess, "run", side_effect=self.ffmpeg) as ffmpeg:
            self.assertEqual(extract(self.source, self.out, self.identity, {1: self.playlist}, "home_alone"), 0)
            self.assertEqual(extract(self.source, self.out, self.identity, {1: self.playlist}, "home_alone"), 0)
            self.assertEqual(ffmpeg.call_count, 1)
            self.assertEqual(verify(self.source, self.out, self.identity, {1: self.playlist}, {}, "home_alone"), 0)
        self.assertTrue((self.out / "titles/home_alone_playlist_00001.mkv.receipt.json").exists())

    def test_incomplete_media_and_wrong_source_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Duration mismatch"):
            completeness(self.playlist, dict(self.media, format={"duration": "1"}))
        with self.assertRaisesRegex(ValueError, "Chapter mismatch"):
            completeness(self.playlist, dict(self.media, chapters=[]))
        with self.assertRaisesRegex(ValueError, "Stream .*mismatch"):
            completeness(self.playlist, dict(self.media, streams=[]))
        with patch.dict(globals_, {"probe": lambda path: self.media, "check_packet_timestamps": lambda path: None}), \
             patch.object(subprocess, "run", side_effect=self.ffmpeg):
            extract(self.source, self.out, self.identity, {1: self.playlist})
            self.source.write_bytes(b"other")
            status = verify(self.source, self.out, source_details(self.source)[1], {1: self.playlist}, {})
            self.assertEqual(status, 1)

    def test_failed_playlist_does_not_stop_next_playlist(self):
        calls = []
        def ffmpeg(command, **kwargs):
            calls.append(command)
            if command[command.index("-playlist") + 1] == "1":
                return subprocess.CompletedProcess(command, 1)
            return self.ffmpeg(command, **kwargs)
        with patch.dict(globals_, {"probe": lambda path: self.media, "check_packet_timestamps": lambda path: None}), \
             patch.object(subprocess, "run", side_effect=ffmpeg):
            failures = extract(self.source, self.out, self.identity,
                               {1: self.playlist, 2: dict(self.playlist, id=2)})
        self.assertEqual(failures, 1)
        self.assertEqual(len(calls), 2)
        self.assertFalse((self.out / "titles/playlist_00001.mkv").exists())
        self.assertTrue((self.out / "titles/playlist_00002.mkv").exists())
        self.assertIn("FFmpeg failed", (self.out / "logs/playlist_00001.log").read_text())
        with patch.dict(globals_, {"probe": lambda path: self.media, "check_packet_timestamps": lambda path: None}):
            _, report = self.verify({1: self.playlist})
        failed = next(entry for entry in report["files"] if entry["playlist"] == 1)
        self.assertIn("FFmpeg failed", failed["extraction_error"])

    def test_playlist_review_distinguishes_repeat_match_and_overlap(self):
        clip = dict(self.playlist["clips"][0], start=0, **{"in": 0, "out": 10})
        playlists = {
            1: dict(self.playlist, clips=[clip]),
            2: dict(self.playlist, chapters=[0], clips=[clip]),
            3: dict(self.playlist, duration=30, clips=[dict(clip, start=t) for t in (0, 10, 20)]),
            4: dict(self.playlist, clips=[dict(clip, **{"in": 5, "out": 15})]),
            5: dict(self.playlist, clips=[dict(clip, **{"in": 10, "out": 20})]),
        }
        notes = {n: " ".join(messages) for n, messages in module["playlist_review"](playlists).items()}
        self.assertIn("Possible duplicate of 00001", notes[2])
        self.assertIn("different chapter marks (1 vs 2)", notes[2])
        self.assertIn("repeated 3 times", notes[3])
        self.assertIn("Short playlist", notes[4])
        self.assertIn("Overlapping clip ranges with 00001, 00002, 00003, 00005", notes[4])
        self.assertNotIn("Possible duplicate", notes[4])
        self.assertIn("Overlapping clip ranges with 00004;", notes[5])

    def test_diagnose_uses_effective_backups_and_does_not_fingerprint(self):
        cc = shutil.which("cc")
        if not cc or not all(Path("/usr/include", header).is_file() for header in
                             ("libbluray/bluray.h", "udfread/udfread.h")):
            self.skipTest("C compiler, libbluray, and libudfread headers required")
        helper = self.root / "bluray-info"
        subprocess.run([cc, str(BLURAY.parent.parent / "src/bluray_info.c"),
                        "-o", str(helper), "-lbluray", "-ludfread"], check=True)
        bdmv = self.root / "BDMV"
        primary = bdmv / "PLAYLIST"
        backup = bdmv / "BACKUP/PLAYLIST"
        primary.mkdir(parents=True)
        backup.mkdir(parents=True)
        for number in ("00001", "00002"):
            (primary / f"{number}.mpls").write_bytes(b"identical unreadable primary")
            (backup / f"{number}.mpls").write_bytes(synthetic_mpls(number))
        with patch.dict(globals_, {"info_tool": lambda: str(helper),
                                   "source_details": lambda *_: self.fail("Unexpected fingerprint")}), \
             patch.object(sys, "argv", ["bluray-diagnose", str(bdmv)]), \
             contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(module["main"]("diagnose"), 0)
            self.assertIn("00001  0:00:10", output.getvalue())
            self.assertIn("00002  0:00:10", output.getvalue())
            self.assertNotIn("Possible duplicate", output.getvalue())
            playlists, _ = module["inventory"](self.root)
            self.assertEqual([playlists[n]["clips"][0]["id"] for n in (1, 2)], ["00001", "00002"])

    def test_playlist_selection_limits_extraction_and_rechecks(self):
        playlists = {n: dict(self.playlist, id=n) for n in (1, 2, 3, 4)}
        titles = self.out / "titles"
        titles.mkdir()
        unselected = titles / "playlist_00001.mkv"
        unselected.write_bytes(b"existing unselected title")
        receipt = unselected.with_name(unselected.name + ".receipt.json")
        receipt.write_bytes(b"existing unselected receipt")
        with patch.dict(globals_, {"inventory": lambda _: (playlists, {}),
                                   "probe": lambda path: self.media,
                                   "check_packet_timestamps": lambda path: None}), \
             patch.object(subprocess, "run", side_effect=self.ffmpeg) as ffmpeg:
            args = ["bluray-extract", "--playlist", "00002", "--playlist", "3",
                    str(self.source), str(self.out)]
            with patch.object(sys, "argv", args):
                self.assertEqual(module["main"]("extract"), 0)
            calls = [call.args[0] for call in ffmpeg.call_args_list]
            self.assertEqual([c[c.index("-playlist") + 1] for c in calls], ["2", "3"])
            report = json.loads((self.out / "manifest.json").read_text())
            self.assertEqual(report["selection"], {"selected": [2, 3], "unselected": [1, 4]})
            self.assertEqual(report["summary"], {"files": 2, "verified": 2, "failed": 0})
            (titles / "playlist_00002.mkv").unlink()
            (titles / "playlist_99999.mkv").touch()
            with patch.object(sys, "argv", ["bluray-verify", *args[1:]]):
                self.assertEqual(module["main"]("verify"), 1)
            later = next(self.out.glob("verified-*.json"))
            entries = {Path(e["file"]).name: e for e in json.loads(later.read_text())["files"]}
            self.assertEqual(entries["playlist_00002.mkv"]["error"], "Expected playlist output is missing")
            self.assertIn("Unexpected file", entries["playlist_99999.mkv"]["error"])
            self.assertEqual(ffmpeg.call_count, 2)
        self.assertEqual(unselected.read_bytes(), b"existing unselected title")
        self.assertEqual(receipt.read_bytes(), b"existing unselected receipt")

    def test_unknown_playlist_leaves_output_absent(self):
        out = self.root / "new-output"
        args = ["bluray-title-extract", "--playlist", "00800", str(self.source), str(out)]
        with patch.object(sys, "argv", args), contextlib.redirect_stderr(io.StringIO()) as error, \
             patch.dict(globals_, {"inventory": lambda _: ({1: self.playlist}, {})}):
            self.assertEqual(module["main"]("title-extract"), 1)
        self.assertIn("absent from the source: 00800", error.getvalue())
        self.assertFalse(out.exists())

    def test_authored_language_and_stream_pids_are_preserved(self):
        audio = {"type": "audio", "pid": 4352, "coding": 129, "language": "eng"}
        clip = dict(self.playlist["clips"][0], streams=self.playlist["clips"][0]["streams"] + [audio])
        playlist = dict(self.playlist, clips=[clip])
        audio_media = dict(self.media, streams=self.media["streams"] + [
            {"codec_type": "audio", "codec_name": "ac3", "tags": {"language": "eng"}}])
        with patch.dict(globals_, {"probe": lambda path: audio_media, "check_packet_timestamps": lambda path: None}), \
             patch.object(subprocess, "run", side_effect=self.ffmpeg) as ffmpeg:
            self.assertEqual(extract(self.source, self.out, self.identity, {1: playlist}), 0)
        command = ffmpeg.call_args.args[0]
        self.assertIn("0:i:0x1100", command)
        self.assertIn("language=eng", command)
        audio_media["streams"][-1]["tags"]["language"] = "fra"
        with self.assertRaisesRegex(ValueError, "Stream mismatch"):
            completeness(playlist, audio_media)

    def test_duplicate_audio_timestamp_fails_packet_check(self):
        class FakeProbe:
            def __init__(self):
                self.stdout = io.StringIO("1,334.016000\n1,334.016000\n")
            def terminate(self):
                pass
            def wait(self):
                return 0
        with patch.object(subprocess, "Popen", return_value=FakeProbe()):
            with self.assertRaisesRegex(ValueError, "Non-increasing DTS"):
                module["check_packet_timestamps"](self.source)

    def test_mpeg2_presentation_recovery_is_rechecked_on_resume_and_verify(self):
        video = self.playlist["clips"][0]
        audio = {"type": "audio", "pid": 4352, "coding": 129}
        playlist = dict(self.playlist, duration=101, chapters=[0, 100], clips=[
            dict(video, start=0, **{"in": 4000, "out": 4100}, streams=video["streams"] + [audio]),
            dict(video, id="00002", start=100, **{"in": 600, "out": 601}),
        ])
        media = {"format": {"duration": "101"}, "chapters": [{"start_time": "0"}, {"start_time": "100"}],
                 "streams": [{"codec_type": "video", "codec_name": "mpeg2video"},
                             {"codec_type": "audio", "codec_name": "ac3"}]}
        correction = {"method": "mpeg2_presentation", "packets_checked": {"video": 4, "audio": 2},
                      "timestamp_fields_checked": {"video": ["pts_time"], "audio": ["pts_time"]}}

        def recover(source, playlist, streams, correction_base, command, temp, log, name):
            temp.write_bytes(b"checked media")
            return completeness(playlist, media), correction

        for failed_probe in (True, False):
            with self.subTest(failed_probe=failed_probe):
                self.out = self.root / f"archive-{failed_probe}"

                def ffmpeg(command, log, *args, append=False):
                    with log.open("a" if append else "w") as f:
                        f.write("=== FFmpeg command ===\n")
                        if failed_probe:
                            f.write("dimensions not set\n")
                    return subprocess.CompletedProcess(command, 234 if failed_probe else 0)

                inspect = unittest.mock.Mock(side_effect=None if failed_probe else [
                    module["TimestampDiscontinuity"]("Initial remux DTS discontinuity"), None, None, None,
                ])
                compare = unittest.mock.Mock(side_effect=ValueError("video packet 1 differs from the source"))
                fallback = unittest.mock.Mock(side_effect=recover)
                with patch.dict(globals_, {"probe": lambda path: media, "run_ffmpeg": ffmpeg,
                                           "probe_video_clock_reset": lambda *args: None,
                                           "compare_boundary_packets": compare,
                                           "recover_mpeg2_presentation": fallback,
                                           "check_packet_timestamps": inspect}):
                    self.assertEqual(extract(self.source, self.out, self.identity, {1: playlist}), 0)
                    self.assertEqual(extract(self.source, self.out, self.identity, {1: playlist}), 0)
                    status, report = self.verify({1: playlist})
                self.assertEqual(status, 0)
                self.assertEqual(fallback.call_count, 1)
                self.assertEqual(compare.call_count, 0 if failed_probe else 1)
                self.assertEqual(inspect.call_count, 2 if failed_probe else 4)
                self.assertEqual(inspect.call_args.args[1], correction["packets_checked"])
                self.assertEqual(report["files"][0]["timestamp_correction"], correction)

    def test_mpeg2_wrap_requires_packet_boundary_and_full_clip_coverage(self):
        playlist = {"duration": 101, "clips": [
            {"in": 4000, "out": 4100}, {"in": 600, "out": 601, "start": 100},
        ]}
        correction = {"jump_seconds": 2 ** 33 / 90000 - 3500, "threshold_seconds": 45000,
                      "source_start_seconds": 4000}

        def packet(index, dts, pts, pos, wrapped=False):
            cycle = 2 ** 33 if wrapped else 0
            return (f"stream_index={index}|dts={round(dts * 90000) + cycle}|"
                    f"pts={round(pts * 90000) + cycle}|pos={pos}\n")

        rows = [packet(0, 3999.96, 4000, 192), packet(1, 4000.001, 4000.001, 384),
                packet(1, 4099.97, 4099.97, 768), packet(0, 4099.96, 4099.96, 960),
                packet(0, 599.96, 600, 1152, True), packet(0, 600.96, 600.96, 1344, True)]
        detect = module["mpeg2_wrap_evidence"]
        evidence = detect(rows, playlist, {0: "video", 1: "audio"}, correction)
        self.assertEqual(evidence["first_wrap_packet"], 3)
        self.assertEqual(evidence["source_packet_position"], 1152)
        self.assertEqual(evidence["mapped_dts_gap_ticks"], 0)
        self.assertAlmostEqual(evidence["mux_start_shift_seconds"], 0.04)
        with self.assertRaisesRegex(ValueError, "Incomplete coverage"):
            detect(rows[:-1], playlist, {0: "video", 1: "audio"}, correction)

    def test_stored_mpeg2_pts_recheck_keeps_b_frames_and_rejects_missing_times(self):
        class FakeProbe:
            def __init__(self, text):
                self.stdout = io.StringIO(text)

            def terminate(self):
                pass

            def wait(self):
                return 0

        read = "0,0.100\n0,0.033\n1,0.032\n0,0.067\n1,0.064\n"
        counts = {"video": 3, "audio": 2}
        check = module["check_packet_timestamps"]
        with patch.object(subprocess, "Popen", return_value=FakeProbe(read)) as probe:
            check(self.source, counts)
            self.assertIn("+noparse+nofillin", probe.call_args.args[0])
        with patch.object(subprocess, "Popen", return_value=FakeProbe(read.replace("0.033", "N/A"))):
            with self.assertRaisesRegex(ValueError, "Missing stored presentation timestamp"):
                check(self.source, counts)
        with patch.object(subprocess, "Popen", return_value=FakeProbe(read.replace("1,0.064\n", ""))):
            with self.assertRaisesRegex(ValueError, "packet counts differ"):
                check(self.source, counts)

    def test_boundary_retry_requires_matching_source_packets(self):
        video = {"type": "video", "pid": 4113, "coding": 2}
        audio = {"type": "audio", "pid": 4352, "coding": 129, "language": "eng"}
        first = {"id": "00000", "start": 0, "in": 4196.4, "out": 4530.500422222,
                 "still_mode": 0, "interactive_graphics": 0, "secondary_audio": 0,
                 "secondary_video": 0, "streams": [video, audio]}
        second = {"id": "00011", "start": 334.100422222, "in": 600, "out": 601.001,
                  "still_mode": 0, "interactive_graphics": 0, "secondary_audio": 0,
                  "secondary_video": 0, "streams": [video]}
        playlist = {"id": 1, "duration": 335.101422222, "angles": 1,
                    "chapters": [0, 334.100422222], "clips": [first, second]}
        media = {"format": {"duration": "335.101"},
                 "chapters": [{"start_time": "0"}, {"start_time": "334.100"}],
                 "streams": [{"codec_type": "video", "codec_name": "mpeg2video"},
                             {"codec_type": "audio", "codec_name": "ac3",
                              "tags": {"language": "eng"}}]}
        discontinuity = module["TimestampDiscontinuity"]("Non-increasing DTS")

        def needs_larger_probe(command, **kwargs):
            if "-probesize" not in command:
                kwargs["stdout"].write("dimensions not set\n")
                return subprocess.CompletedProcess(command, 234)
            return self.ffmpeg(command, **kwargs)

        compare = unittest.mock.Mock(return_value={"video": 4, "audio": 5})
        with patch.dict(globals_, {"probe": lambda path: media}), \
             patch.dict(globals_, {"probe_video_clock_reset": lambda *args: None}), \
             patch.dict(globals_, {"check_packet_timestamps": unittest.mock.Mock(
                 side_effect=[discontinuity, None])}), \
             patch.dict(globals_, {"compare_boundary_packets": compare}), \
             patch.object(subprocess, "run", side_effect=needs_larger_probe) as ffmpeg:
            self.assertEqual(extract(self.source, self.out, self.identity, {1: playlist}), 0)
        self.assertEqual(ffmpeg.call_count, 3)
        retry = ffmpeg.call_args.args[0]
        self.assertIn("-copyts", retry)
        self.assertIn("-bsf:v", retry)
        position = retry.index("-probesize")
        probe_options = ["-probesize", "256M", "-analyzeduration", "150M"]
        self.assertEqual(retry[position:position + 4], probe_options)
        self.assertEqual(compare.call_args.args[-1], probe_options)
        receipt = json.loads((self.out / "titles/playlist_00001.mkv.receipt.json").read_text())
        self.assertEqual(receipt["timestamp_correction"]["packets_checked"], {"video": 4, "audio": 5})
        self.assertIn("video wrap adjustment", (self.out / "logs/playlist_00001.log").read_text())

        self.source.write_bytes(b"other disc")
        other_identity = source_details(self.source)[1]
        reset = {"source_start_seconds": 4196.4, "first_reset_packet": 80,
                 "source_packet_position": 76800, "video_offset_seconds": 3930.500422222,
                 "mux_start_shift_seconds": 0.033}
        with patch.dict(globals_, {"probe": lambda path: media}), \
             patch.dict(globals_, {"probe_video_clock_reset": lambda *args: reset}), \
             patch.dict(globals_, {"check_packet_timestamps": unittest.mock.Mock(
                 side_effect=[discontinuity, None])}), \
             patch.dict(globals_, {"compare_boundary_packets": unittest.mock.Mock(
                 side_effect=ValueError("audio packet differs from source"))}), \
             patch.object(subprocess, "run", side_effect=self.ffmpeg) as ffmpeg:
            self.assertEqual(extract(self.source, self.out, other_identity, {1: playlist}), 1)
        command = ffmpeg.call_args.args[0]
        self.assertIn("-copyinkf", command)
        self.assertIn("gte(POS\\,76800)", command[command.index("-bsf:v") + 1])
        self.assertEqual(json.loads(
            (self.out / "titles/playlist_00001.mkv.receipt.json").read_text())["source"], self.identity)

    def test_boundary_correction_rejects_other_stream_layouts(self):
        streams = module["expected_streams"](self.playlist)
        self.assertIsNone(module["boundary_correction"](self.playlist, streams))

    def test_video_clock_reset_requires_a_located_boundary_and_complete_tail(self):
        playlist = {"clips": [{"in": 620, "out": 10400},
                              {"in": 600, "out": 601, "start": 9780}]}
        packets = [
            "dts_time=619.958|pts_time=620.000|pos=192\n",
            "dts_time=10399.917|pts_time=10399.958|pos=1000000\n",
            "dts_time=599.958|pts_time=600.000|pos=1000192\n",
            "dts_time=600.900|pts_time=600.958|pos=1000384\n",
        ]
        detect = module["find_video_clock_reset"]
        correction = detect(packets, playlist)
        self.assertEqual(correction["first_reset_packet"], 3)
        self.assertEqual(correction["source_packet_position"], 1000192)
        self.assertEqual(correction["source_start_seconds"], 620)
        self.assertEqual(correction["video_offset_seconds"], 9800)
        self.assertAlmostEqual(correction["mux_start_shift_seconds"], 0.042)
        expression = module["correction_filter"](correction)
        self.assertEqual(expression.count("gte(POS\\,1000192)"), 2)
        self.assertIn("DTS+9800.000000000/TB", expression)
        with self.assertRaisesRegex(ValueError, "did not reach the end"):
            detect(packets[:3], playlist)
        with self.assertRaisesRegex(ValueError, "no source packet position"):
            detect([*packets[:2], packets[2].replace("1000192", "N/A"), packets[3]], playlist)
        with self.assertRaisesRegex(ValueError, "authored clip boundary"):
            detect([packets[0], packets[1].replace("10399.917", "9000"), *packets[2:]], playlist)

    def test_boundary_packet_comparison_checks_hashes_and_mapped_timestamps(self):
        class FakeProbe:
            def __init__(self, lines):
                self.stdout = io.StringIO(lines)

            def poll(self):
                return 0

            def wait(self):
                return 0

        source_video = (
            "pts_time=4196.400000|dts_time=4196.366633|duration_time=0.033367|data_hash=first\n"
            "pts_time=96043.717689|dts_time=96043.684322|duration_time=0.033367|data_hash=second\n"
        )
        output_video = (
            "pts_time=0.000|dts_time=-0.033|duration_time=0.033|data_hash=first\n"
            "pts_time=334.100|dts_time=334.067|duration_time=0.033|data_hash=second\n"
        )
        source_audio = "pts_time=4196.400|dts_time=4196.400|duration_time=0.032|data_hash=audio\n"
        output_audio = "pts_time=0.000|dts_time=0.000|duration_time=0.032|data_hash=audio\n"
        streams = {("video", 4113): {}, ("audio", 4352): {}}
        correction = {"source_start_seconds": 4196.4, "threshold_seconds": 46091,
                      "jump_seconds": 91513.2172666667}
        probes = [FakeProbe(lines) for lines in (source_video, output_video, source_audio, output_audio)]
        with patch.object(subprocess, "Popen", side_effect=probes):
            counts = module["compare_boundary_packets"](self.source, 1, self.out, streams, correction)
        self.assertEqual(counts, {"video": 2, "audio": 1})

        changed = output_video.replace("data_hash=second", "data_hash=changed")
        with patch.object(subprocess, "Popen", side_effect=[FakeProbe(source_video), FakeProbe(changed)]):
            with self.assertRaisesRegex(ValueError, "video packet 2 differs"):
                module["compare_boundary_packets"](self.source, 1, self.out, streams, correction)

        changed = output_video.replace("pts_time=334.100", "pts_time=334.050")
        with patch.object(subprocess, "Popen", side_effect=[FakeProbe(source_video), FakeProbe(changed)]):
            with self.assertRaisesRegex(ValueError, "video packet 2 pts_time differs"):
                module["compare_boundary_packets"](self.source, 1, self.out, streams, correction)

        with patch.object(subprocess, "Popen", side_effect=[FakeProbe(source_video), FakeProbe("")]):
            with self.assertRaisesRegex(ValueError, "packet count differs"):
                module["compare_boundary_packets"](self.source, 1, self.out, streams, correction)

        reset_source = (
            "pts_time=620|dts_time=619.958|duration_time=0.042|data_hash=first|pos=192\n"
            "pts_time=600|dts_time=599.958|duration_time=0.042|data_hash=second|pos=384\n"
        )
        reset_output = (
            "pts_time=0.042|dts_time=0|duration_time=0.042|data_hash=first\n"
            "pts_time=9780.042|dts_time=9780|duration_time=0.042|data_hash=second\n"
        )
        reset_audio = "pts_time=620|dts_time=620|duration_time=0.032|data_hash=audio\n"
        shifted_audio = "pts_time=0.042|dts_time=0.042|duration_time=0.032|data_hash=audio\n"
        reset = {"first_reset_packet": 2, "source_packet_position": 384,
                 "source_start_seconds": 620, "video_offset_seconds": 9800, "mux_start_shift_seconds": 0.042}
        probes = [FakeProbe(lines) for lines in (reset_source, reset_output, reset_audio, shifted_audio)]
        with patch.object(subprocess, "Popen", side_effect=probes):
            counts = module["compare_boundary_packets"](self.source, 1, self.out, streams, reset)
        self.assertEqual(counts, {"video": 2, "audio": 1})
        moved = reset_source.replace("pos=384", "pos=576")
        with patch.object(subprocess, "Popen", side_effect=[FakeProbe(moved), FakeProbe(reset_output)]):
            with self.assertRaisesRegex(ValueError, "changed source position"):
                module["compare_boundary_packets"](self.source, 1, self.out, streams, reset)

        vc1_streams = dict(streams)
        vc1_streams["video", 4113] = {"codec": "vc1"}
        missing_pts = reset_output.replace("pts_time=9780.042", "pts_time=N/A")
        probes = [FakeProbe(lines) for lines in (reset_source, missing_pts, reset_audio, shifted_audio)]
        with patch.object(subprocess, "Popen", side_effect=probes):
            self.assertEqual(module["compare_boundary_packets"](
                self.source, 1, self.out, vc1_streams, reset), counts)
        wrong_dts = missing_pts.replace("dts_time=9780", "dts_time=9779.920")
        with patch.object(subprocess, "Popen", side_effect=[FakeProbe(reset_source), FakeProbe(wrong_dts)]):
            with self.assertRaisesRegex(ValueError, "video packet 2 dts_time differs"):
                module["compare_boundary_packets"](self.source, 1, self.out, vc1_streams, reset)

    def test_incomplete_receipt_keeps_error_visible(self):
        with patch.dict(globals_, {"probe": lambda path: self.media, "check_packet_timestamps": lambda path: None}), \
             patch.object(subprocess, "run", side_effect=self.ffmpeg):
            extract(self.source, self.out, self.identity, {1: self.playlist})
        with patch.dict(globals_, {"probe": lambda path: self.media,
                                  "check_packet_timestamps": lambda path: (_ for _ in ()).throw(ValueError("timestamp discrepancy"))}):
            status, report = self.verify({1: self.playlist})
        self.assertEqual(status, 1)
        self.assertEqual(report["files"][0]["error"], "timestamp discrepancy")
        status, report = self.verify({1: self.playlist})
        self.assertEqual(status, 1)
        self.assertEqual(report["files"][0]["error"], "timestamp discrepancy")

    def test_unsupported_playlist_is_reported(self):
        still = dict(self.playlist["clips"][0], still_mode=2)
        with self.assertRaisesRegex(ValueError, "still"):
            completeness(dict(self.playlist, clips=[still]), self.media)


if __name__ == "__main__":
    unittest.main()
