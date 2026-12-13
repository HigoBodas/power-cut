from scenedetect import open_video, SceneManager
from scenedetect.detectors import ContentDetector


def detect_scenes(clip_path: str, threshold: float = 27.0) -> list[tuple[float, float]]:
    video = open_video(clip_path)
    scene_manager = SceneManager()
    scene_manager.add_detector(ContentDetector(threshold=threshold))
    scene_manager.detect_scenes(video)
    scene_list = scene_manager.get_scene_list()

    if not scene_list:
        return [(0.0, video.duration.get_seconds())]

    return [(start.get_seconds(), end.get_seconds()) for start, end in scene_list]
