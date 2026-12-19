import pytest

from hypecut.scoring.base import SourceClip
from hypecut import resolve_connector as rc


class FakeMediaPoolItem:
    def __init__(self, file_path, name, fps=30):
        self._props = {"File Path": file_path, "Clip Name": name, "FPS": fps}

    def GetClipProperty(self):
        return self._props


class FakeFolder:
    def __init__(self, name):
        self._name = name
        self.subfolders = []
        self.clips = []

    def GetName(self):
        return self._name

    def GetSubFolderList(self):
        return self.subfolders

    def GetClipList(self):
        return self.clips


class FakeTimeline:
    def __init__(self, name):
        self._name = name
        self.tracks = {1: []}
        self.duplicated_as = None
        self.markers = []

    def GetName(self):
        return self._name

    def SetName(self, name):
        self._name = name

    def GetTrackCount(self, track_type):
        return len(self.tracks)

    def AddMarker(self, frame_id, color, name, note, duration, custom_data=None):
        self.markers.append({"frame": frame_id, "color": color, "name": name, "note": note, "duration": duration})
        return True

    def GetItemListInTrack(self, track_type, index):
        return self.tracks.get(index, [])

    def DeleteClips(self, items):
        self.tracks[1] = [i for i in self.tracks[1] if i not in items]

    def DuplicateTimeline(self, new_name):
        self.duplicated_as = FakeTimeline(new_name)
        return self.duplicated_as


class FakeTimelineItem:
    def __init__(self, media_pool_item):
        self._media_pool_item = media_pool_item

    def GetMediaPoolItem(self):
        return self._media_pool_item


class FakeMediaPool:
    def __init__(self, root_folder):
        self._root = root_folder
        self.appended = []
        self.deleted_timelines = []
        self.imported_paths = []

    def GetRootFolder(self):
        return self._root

    def AddSubFolder(self, parent, name):
        folder = FakeFolder(name)
        parent.subfolders.append(folder)
        return folder

    def AppendToTimeline(self, clips):
        self.appended.extend(clips)
        return True

    def ImportMedia(self, paths):
        self.imported_paths.extend(paths)
        return [FakeMediaPoolItem(path, path) for path in paths]

    def DeleteTimelines(self, timelines):
        self.deleted_timelines.extend(timelines)
        return True


class FakeProject:
    def __init__(self):
        self.root_folder = FakeFolder("Master")
        self.media_pool = FakeMediaPool(self.root_folder)
        self.current_timeline = FakeTimeline("Timeline Original")

    def GetMediaPool(self):
        return self.media_pool

    def GetCurrentTimeline(self):
        return self.current_timeline

    def SetCurrentTimeline(self, timeline):
        self.current_timeline = timeline


def test_list_bin_names_returns_subfolder_names():
    project = FakeProject()
    project.root_folder.subfolders.append(FakeFolder("B-Rolls 2"))

    assert rc.list_bin_names(project) == ["B-Rolls 2"]


def test_list_clips_in_bin_returns_source_clips():
    project = FakeProject()
    bin_folder = FakeFolder("B-Rolls 2")
    bin_folder.clips.append(FakeMediaPoolItem("/media/DJI_0001.MP4", "DJI_0001.MP4"))
    project.root_folder.subfolders.append(bin_folder)

    clips = rc.list_clips_in_bin(project, "B-Rolls 2")

    assert len(clips) == 1
    assert isinstance(clips[0], SourceClip)
    assert clips[0].file_path == "/media/DJI_0001.MP4"


def test_list_clips_in_bin_raises_for_missing_bin():
    project = FakeProject()
    with pytest.raises(rc.ResolveConnectionError):
        rc.list_clips_in_bin(project, "Não Existe")


def test_list_clips_in_timeline_reads_media_pool_items_from_tracks():
    timeline = FakeTimeline("t")
    item_a = FakeTimelineItem(FakeMediaPoolItem("/a.mp4", "a.mp4"))
    item_b = FakeTimelineItem(FakeMediaPoolItem("/b.mp4", "b.mp4"))
    timeline.tracks[1] = [item_a, item_b]

    clips = rc.list_clips_in_timeline(timeline)

    assert [c.file_path for c in clips] == ["/a.mp4", "/b.mp4"]


def test_list_clips_in_timeline_deduplicates_repeated_clips():
    timeline = FakeTimeline("t")
    shared = FakeMediaPoolItem("/a.mp4", "a.mp4")
    timeline.tracks[1] = [FakeTimelineItem(shared), FakeTimelineItem(shared)]

    clips = rc.list_clips_in_timeline(timeline)

    assert len(clips) == 1


def test_ensure_preview_bin_creates_bin_once():
    project = FakeProject()

    first = rc.ensure_preview_bin(project)
    second = rc.ensure_preview_bin(project)

    assert first is second
    assert len(project.root_folder.subfolders) == 1


def test_duplicate_current_timeline_returns_new_timeline_with_given_name():
    project = FakeProject()
    duplicate = rc.duplicate_current_timeline(project, "HypeCut · Opção 1 (94pts)")

    assert duplicate.GetName() == "HypeCut · Opção 1 (94pts)"


def test_clear_timeline_removes_all_items_from_video_tracks():
    timeline = FakeTimeline("t")
    timeline.tracks[1] = ["item1", "item2"]

    rc.clear_timeline(timeline)

    assert timeline.tracks[1] == []


def test_append_segments_sets_current_timeline_and_calls_append_to_timeline():
    project = FakeProject()
    timeline = FakeTimeline("candidate")
    clip = SourceClip(media_pool_item=FakeMediaPoolItem("/a.mp4", "a.mp4", fps=24), file_path="/a.mp4", name="a.mp4")
    from hypecut.scoring.base import ScoredSegment

    segment = ScoredSegment(source_clip=clip, start_sec=1.0, end_sec=1.5, score=90.0, is_drone=False)

    rc.append_segments(project, timeline, [segment])

    assert project.current_timeline is timeline
    assert project.media_pool.appended[0]["startFrame"] == 24
    assert project.media_pool.appended[0]["endFrame"] == 36


def test_mark_structure_points_converts_seconds_to_frames_and_adds_all_markers():
    timeline = FakeTimeline("t")
    points = [
        (0.0, "Blue", "Build-up", "nota 1"),
        (2.0, "Red", "Clímax", "nota 2"),
    ]

    added = rc.mark_structure_points(timeline, fps=30.0, points=points)

    assert added == 2
    assert timeline.markers[0] == {"frame": 0, "color": "Blue", "name": "Build-up", "note": "nota 1", "duration": 1}
    assert timeline.markers[1]["frame"] == 60
    assert timeline.markers[1]["color"] == "Red"


def test_append_audio_clip_best_effort_imports_and_appends_with_audio_media_type():
    project = FakeProject()
    timeline = FakeTimeline("candidate")

    audio_item = rc.append_audio_clip_best_effort(project, timeline, "/ducked.wav", track_index=2)

    assert project.current_timeline is timeline
    assert project.media_pool.imported_paths == ["/ducked.wav"]
    assert audio_item.GetClipProperty()["File Path"] == "/ducked.wav"
    appended = project.media_pool.appended[0]
    assert appended["mediaPoolItem"] is audio_item
    assert appended["mediaType"] == 2
    assert appended["trackIndex"] == 2


def test_append_audio_clip_best_effort_raises_connection_error_when_import_fails():
    project = FakeProject()
    timeline = FakeTimeline("candidate")

    def _boom(paths):
        raise RuntimeError("Resolve recusou o arquivo")

    project.media_pool.ImportMedia = _boom

    with pytest.raises(rc.ResolveConnectionError):
        rc.append_audio_clip_best_effort(project, timeline, "/ducked.wav")


def test_rename_timeline_updates_name():
    timeline = FakeTimeline("old")
    rc.rename_timeline(timeline, "new")
    assert timeline.GetName() == "new"


def test_delete_timeline_calls_delete_timelines():
    project = FakeProject()
    timeline = FakeTimeline("to-delete")

    rc.delete_timeline(project, timeline)

    assert timeline in project.media_pool.deleted_timelines


def test_apply_transitions_best_effort_skips_items_without_the_method():
    timeline = FakeTimeline("t")
    timeline.tracks[1] = [object()]

    applied = rc.apply_transitions_best_effort(timeline)

    assert applied == 0


def test_safe_timeline_name_troca_barra():
    # O Resolve recusa "/" em nome de timeline (DuplicateTimeline devolve None).
    from hypecut.resolve_connector import safe_timeline_name
    assert safe_timeline_name("HypeCut · Opção 3 — Close/Rosto (25pts)") == "HypeCut · Opção 3 — Close-Rosto (25pts)"
    assert safe_timeline_name("a\\b") == "a-b"
    assert safe_timeline_name("Sem barra") == "Sem barra"


def test_duplicate_timeline_usa_nome_seguro():
    from hypecut.resolve_connector import duplicate_timeline

    class FakeTl:
        def DuplicateTimeline(self, name):
            self.pedido = name
            return None if "/" in name else object()

    tl = FakeTl()
    assert duplicate_timeline(tl, "Opção 3 — Close/Rosto") is not None
    assert tl.pedido == "Opção 3 — Close-Rosto"
