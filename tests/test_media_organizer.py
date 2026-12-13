from hypecut.media_organizer import group_clips_by_metadata

def test_group_clips_by_metadata():
    clips = [
        {"Date Created": "2026-09-07 14:00:00", "Camera Type": "Sony FX3", "Clip Name": "C1"},
        {"Creation Date": "2026-09-07 15:00:00", "Reel Name": "Reel 2", "Clip Name": "C2"},
        {"Date": "2026-09-08 10:00:00", "Resolution": "3840x2160", "Clip Name": "C3"},
        {"Clip Name": "C4"}, # no date, no camera
    ]
    
    tree = group_clips_by_metadata(clips)
    
    assert "2026-09-07" in tree
    assert "2026-09-08" in tree
    assert "Sem data identificada" in tree
    
    assert "Câmera: Sony FX3" in tree["2026-09-07"]
    assert "Câmera: Reel 2" in tree["2026-09-07"]
    assert "Resolução: 3840x2160" in tree["2026-09-08"]
    assert "Sem info de câmera/resolução" in tree["Sem data identificada"]
    
    assert tree["2026-09-07"]["Câmera: Sony FX3"][0]["Clip Name"] == "C1"
    assert tree["2026-09-07"]["Câmera: Reel 2"][0]["Clip Name"] == "C2"
    assert tree["2026-09-08"]["Resolução: 3840x2160"][0]["Clip Name"] == "C3"
    assert tree["Sem data identificada"]["Sem info de câmera/resolução"][0]["Clip Name"] == "C4"
